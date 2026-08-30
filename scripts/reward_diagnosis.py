"""Measurement-only diagnosis of the existing reward signal."""

import os
import random
import sys
from copy import deepcopy
from statistics import mean, median, pstdev

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from core.expiry import remaining_shelf_life_hours, urgency_score
from core.logistics import simulate_delivery
from core.outcomes import determine_outcome
from core.rewards import (
    BASE_REWARD,
    DISTANCE_PENALTY_WEIGHT,
    WASTE_AVOIDED_BONUS,
    compute_reward,
    compute_reward_components,
)
from core.rl import QLearningAgent
from core.simulation import ScenarioGenerator, euclidean_km, run_episode

SEEDS = tuple(range(7, 17))
TRAINING_EPISODES = 400
EVALUATION_EPISODES = 200
MATERIAL_REWARD_DIFFERENCE = 0.2


def reward_components(label, ratio, distance, max_distance, at_risk, demand_fulfillment):
    raw = compute_reward_components(
        label, ratio, distance, max_distance, at_risk, demand_fulfillment,
    )
    return {
        "outcome": round(raw["outcome_component"], 4),
        "fulfillment": round(raw["fulfillment_component"], 4),
        "distance_penalty": round(raw["distance_penalty"], 4),
        "waste_bonus": round(raw["waste_bonus"], 4),
        "unclamped_total": round(raw["unclamped_total"], 4),
    }


def evaluate_candidate(source, detail):
    remaining = remaining_shelf_life_hours(source.offer.created_at, source.offer.expiry_hours)
    ngo = next(ngo for ngo in source.ngos if ngo.id == detail["ngo_id"])
    logistics = simulate_delivery(
        deepcopy(source.vehicles), source.offer.restaurant_location, ngo.location,
        detail["quantity"], source.offer.deadline_hours, remaining, euclidean_km,
    )
    actual_hours = logistics.total_hours if logistics.total_hours is not None else source.offer.deadline_hours * 2
    delivered = detail["quantity"] if logistics.outcome == "delivered" else 0.0
    outcome = determine_outcome(
        "expired" if logistics.outcome == "expired" else ("failed" if logistics.outcome == "failed" else None),
        source.offer.quantity, delivered, source.offer.deadline_hours, actual_hours,
    )
    components = reward_components(
        outcome.label, outcome.quantity_ratio, detail["distance"], ngo.max_distance_km,
        urgency_score(remaining) > 0.6,
        min(delivered, ngo.demand) / ngo.demand if ngo.demand > 0 else 0.0,
    )
    total = compute_reward(
        outcome.label, outcome.quantity_ratio, detail["distance"], ngo.max_distance_km,
        was_at_risk_of_waste=urgency_score(remaining) > 0.6,
        demand_fulfillment=min(delivered, ngo.demand) / ngo.demand if ngo.demand > 0 else 0.0,
    )
    return total, components, outcome.label


def analyze_rewards(seeds=SEEDS, training_episodes=TRAINING_EPISODES,
                    evaluation_episodes=EVALUATION_EPISODES):
    by_action = {action: {"rewards": [], "components": {"outcome": [], "fulfillment": [], "distance_penalty": [], "waste_bonus": []},
                          "success": 0, "episodes": 0, "saved": 0.0, "wasted": 0.0,
                          "outcomes": {}} for action in range(3)}
    decision_count = 0
    materially_different = 0
    counterfactual_differences = []
    all_component_values = {"outcome": [], "fulfillment": [], "distance_penalty": [], "waste_bonus": []}

    for seed in seeds:
        random.seed(seed)
        training_generator = ScenarioGenerator(seed=seed)
        evaluation_generator = ScenarioGenerator(seed=seed + 10000)
        agent = QLearningAgent(alpha=0.15, gamma=0.9, epsilon=0.3, epsilon_decay=0.99)
        for episode_id in range(training_episodes):
            scenario = training_generator.generate(episode_id)
            run_episode(scenario.offer, scenario.ngos, scenario.vehicles, scenario.hub,
                        rl_agent=agent, use_rl=True, learn=True)
            agent.decay_epsilon()
        for episode_id in range(evaluation_episodes):
            source = evaluation_generator.generate(episode_id)
            scenario = deepcopy(source)
            trace = {}
            result = run_episode(
                scenario.offer, scenario.ngos, scenario.vehicles, scenario.hub,
                rl_agent=(lambda evaluator: (setattr(evaluator, "epsilon", 0.0) or evaluator))(deepcopy(agent)),
                use_rl=True, learn=False, trace=trace,
            )
            details = trace.get("negotiated_details", [])
            if len(details) < 2 or trace.get("rl_action") is None:
                continue
            decision_count += 1
            alternatives = [evaluate_candidate(source, detail) for detail in details]
            rewards = [item[0] for item in alternatives]
            if max(rewards) - min(rewards) >= MATERIAL_REWARD_DIFFERENCE:
                materially_different += 1
            counterfactual_differences.append(max(rewards) - min(rewards))
            selected = trace["rl_action"]
            stats = by_action[selected]
            stats["episodes"] += 1
            stats["rewards"].append(result.reward)
            stats["success"] += int(result.delivered_quantity > 0 and not result.routed_to_hub)
            stats["saved"] += result.delivered_quantity
            stats["wasted"] += max(0.0, scenario.offer.quantity - result.delivered_quantity)
            stats["outcomes"][result.outcome_label] = stats["outcomes"].get(result.outcome_label, 0) + 1
            selected_total, components, _ = alternatives[selected]
            for name in stats["components"]:
                stats["components"][name].append(components[name])
                all_component_values[name].append(components[name])

    def summary(values):
        return {
            "count": len(values),
            "mean": round(mean(values), 4) if values else None,
            "median": round(median(values), 4) if values else None,
            "min": round(min(values), 4) if values else None,
            "max": round(max(values), 4) if values else None,
            "stddev": round(pstdev(values), 4) if len(values) > 1 else 0.0,
        }

    action_summary = {}
    for action, stats in by_action.items():
        action_summary[action] = {
            "episodes": stats["episodes"],
            "reward": summary(stats["rewards"]),
            "success_rate": round(stats["success"] / stats["episodes"], 4) if stats["episodes"] else None,
            "food_saved": round(stats["saved"], 2),
            "food_wasted": round(stats["wasted"], 2),
            "outcomes": stats["outcomes"],
            "components": {name: summary(values) for name, values in stats["components"].items()},
        }

    return {
        "episodes": len(seeds) * evaluation_episodes,
        "decisions_with_multiple_candidates": decision_count,
        "material_difference_threshold": MATERIAL_REWARD_DIFFERENCE,
        "materially_different_decisions": materially_different,
        "material_difference_rate": round(materially_different / decision_count, 4) if decision_count else None,
        "counterfactual_reward_difference": summary(counterfactual_differences),
        "action": action_summary,
        "overall_components": {name: summary(values) for name, values in all_component_values.items()},
    }


def print_diagnosis(report):
    print(f"episodes={report['episodes']} multi_candidate_decisions={report['decisions_with_multiple_candidates']}")
    print(f"material_threshold={report['material_difference_threshold']} rate={report['material_difference_rate']}")
    print(f"counterfactual_difference={report['counterfactual_reward_difference']}")
    print(f"action={report['action']}")
    print(f"overall_components={report['overall_components']}")


if __name__ == "__main__":
    print_diagnosis(analyze_rewards())
