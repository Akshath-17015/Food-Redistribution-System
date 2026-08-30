"""Measurement-only analysis of RL state, candidate features, and actions."""

import os
import random
import sys
from copy import deepcopy
from statistics import mean

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from core.expiry import remaining_shelf_life_hours, urgency_score
from core.logistics import simulate_delivery
from core.outcomes import determine_outcome
from core.rewards import compute_reward
from core.rl import QLearningAgent
from core.simulation import ScenarioGenerator, euclidean_km, run_episode

TRAINING_EPISODES = 400
EVALUATION_EPISODES = 200
SEEDS = tuple(range(7, 17))


def _counterfactual_rewards(source, details):
    remaining = remaining_shelf_life_hours(source.offer.created_at, source.offer.expiry_hours)
    rewards = []
    for detail in details:
        ngo = next(ngo for ngo in source.ngos if ngo.id == detail["ngo_id"])
        logistics = simulate_delivery(
            deepcopy(source.vehicles), source.offer.restaurant_location, ngo.location,
            detail["quantity"], source.offer.deadline_hours, remaining, euclidean_km,
        )
        actual_hours = logistics.total_hours if logistics.total_hours is not None else source.offer.deadline_hours * 2
        outcome = determine_outcome(
            "expired" if logistics.outcome == "expired" else ("failed" if logistics.outcome == "failed" else None),
            source.offer.quantity, detail["quantity"] if logistics.outcome == "delivered" else 0.0,
            source.offer.deadline_hours, actual_hours,
        )
        rewards.append(compute_reward(
            outcome.label, outcome.quantity_ratio, detail["distance"], ngo.max_distance_km,
            was_at_risk_of_waste=urgency_score(remaining) > 0.6,
        ))
    return rewards


def analyze_state_action(seeds=SEEDS, training_episodes=TRAINING_EPISODES,
                         evaluation_episodes=EVALUATION_EPISODES):
    action = {
        position: {"available": 0, "selected": 0, "rewards": [], "success": 0,
                   "saved": 0.0, "wasted": 0.0, "distances": [], "trust": [],
                   "logistics": []}
        for position in range(3)
    }
    choice_counts = {count: 0 for count in range(4)}
    negotiation_counts = {count: 0 for count in range(4)}
    state_groups = {}
    state_count = 0
    multi_episode_count = 0
    optimal_selected = 0
    total_episodes = 0
    trained_state_counts = []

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
        trained_state_counts.append(len(agent.q_table))
        for episode_id in range(evaluation_episodes):
            source = evaluation_generator.generate(episode_id)
            scenario = deepcopy(source)
            evaluation_agent = deepcopy(agent)
            evaluation_agent.epsilon = 0.0
            trace = {}
            result = run_episode(
                scenario.offer, scenario.ngos, scenario.vehicles, scenario.hub,
                rl_agent=evaluation_agent, use_rl=True, learn=False, trace=trace,
            )
            total_episodes += 1
            entering = min(3, trace.get("negotiation_candidates", 0))
            available = min(3, trace.get("rl_candidates", 0))
            negotiation_counts[entering] += 1
            choice_counts[available] += 1
            details = trace.get("negotiated_details", [])
            if available < 2:
                continue
            multi_episode_count += 1
            state = tuple(trace.get("selection_state", ()))
            state_count += 1
            signature = tuple(
                (detail["negotiation_rank"], round(detail["trust"], 4), round(detail["distance"], 2),
                 round(detail["quantity_compatibility"], 4), round(detail["remaining_capacity"], 2),
                 round(detail["workload"], 2), detail["demand_match"], detail["logistics"])
                for detail in details
            )
            counterfactual = _counterfactual_rewards(source, details)
            best = max(counterfactual)
            best_actions = tuple(i for i, value in enumerate(counterfactual) if value == best)
            group = state_groups.setdefault(state, {})
            group[signature] = best_actions
            selected = trace.get("rl_action")
            for position, detail in enumerate(details):
                stats = action[position]
                stats["available"] += 1
                stats["distances"].append(detail["distance"])
                stats["trust"].append(detail["trust"])
                stats["logistics"].append(detail["logistics"])
                if selected != position:
                    continue
                stats["selected"] += 1
                stats["rewards"].append(result.reward)
                stats["success"] += int(result.delivered_quantity > 0 and not result.routed_to_hub)
                stats["saved"] += result.delivered_quantity
                stats["wasted"] += max(0.0, scenario.offer.quantity - result.delivered_quantity)
            if selected in best_actions:
                optimal_selected += 1

    collisions = [
        state for state, configurations in state_groups.items()
        if len(configurations) > 1 and len({actions for actions in configurations.values()}) > 1
    ]

    def action_summary(stats):
        selected = stats["selected"]
        available = stats["available"]
        return {
            "available": available,
            "selected": selected,
            "average_reward": round(mean(stats["rewards"]), 4) if selected else None,
            "success_rate": round(stats["success"] / selected, 4) if selected else None,
            "food_saved": round(stats["saved"], 2),
            "food_wasted": round(stats["wasted"], 2),
            "average_distance": round(mean(stats["distances"]), 4) if available else None,
            "average_trust": round(mean(stats["trust"]), 4) if available else None,
            "logistics_feasibility": {
                value: round(stats["logistics"].count(value) / available, 4)
                for value in ("none", "limited", "available")
            } if available else {},
        }

    return {
        "episodes": total_episodes,
        "negotiation_candidates": negotiation_counts,
        "rl_candidates": choice_counts,
        "meaningful_choice_rate": round(multi_episode_count / total_episodes, 4),
        "action": {position: action_summary(stats) for position, stats in action.items()},
        "same_state_different_configuration_count": len(collisions),
        "same_state_different_configuration_episodes": sum(
            len(configurations) for state, configurations in state_groups.items()
            if len(configurations) > 1
        ),
        "selected_counterfactual_best_rate": round(optimal_selected / multi_episode_count, 4) if multi_episode_count else None,
        "states_with_choices": len(state_groups),
        "unique_states": round(mean(trained_state_counts), 4),
        "q_table_entries": round(mean(trained_state_counts), 4),
        "state_fields": 16,
        "action_semantics": {
            0: "best negotiated candidate",
            1: "second negotiated candidate",
            2: "third negotiated candidate",
        },
    }


def print_diagnosis(report):
    print(f"episodes={report['episodes']} meaningful_choice_rate={report['meaningful_choice_rate']} states/Q={report['unique_states']}")
    print(f"negotiation_candidates={report['negotiation_candidates']}")
    print(f"rl_candidates={report['rl_candidates']}")
    print(f"action={report['action']}")
    print(f"same_state_different_configuration={report['same_state_different_configuration_count']}")
    print(f"selected_counterfactual_best_rate={report['selected_counterfactual_best_rate']}")


if __name__ == "__main__":
    print_diagnosis(analyze_state_action())
