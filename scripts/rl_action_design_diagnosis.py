"""Measurement-only diagnosis of positional RL actions."""

import os
import random
import sys
from collections import Counter
from copy import deepcopy
from statistics import mean, median

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from core.rl import QLearningAgent
from core.simulation import ScenarioGenerator, run_episode
from scripts.reward_diagnosis import evaluate_candidate

SEEDS = tuple(range(7, 17))
TRAINING_EPISODES = 400
EVALUATION_EPISODES = 200


def diagnose_actions(seeds=SEEDS, training_episodes=TRAINING_EPISODES,
                     evaluation_episodes=EVALUATION_EPISODES):
    action = {
        position: {"available": 0, "selected": 0, "rewards": [], "success": 0,
                   "best_counterfactual": 0, "selected_best_counterfactual": 0,
                   "identities": []}
        for position in range(3)
    }
    position_best = {position: 0 for position in range(3)}
    identity_by_position = {position: [] for position in range(3)}
    total_decisions = 0
    rank_matches = 0
    rank_inversions = 0
    baseline_top_best = 0
    baseline_top_not_best = 0
    reward_gaps = []
    records = []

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

        evaluator = deepcopy(agent)
        evaluator.epsilon = 0.0
        for episode_id in range(evaluation_episodes):
            source = evaluation_generator.generate(episode_id)
            scenario = deepcopy(source)
            trace = {}
            result = run_episode(
                scenario.offer, scenario.ngos, scenario.vehicles, scenario.hub,
                rl_agent=evaluator, use_rl=True, learn=False, trace=trace,
            )
            details = trace.get("negotiated_details", [])
            if len(details) < 2 or trace.get("rl_action") is None:
                continue
            total_decisions += 1
            selected = trace["rl_action"]
            alternatives = [evaluate_candidate(source, detail) for detail in details]
            rewards = [item[0] for item in alternatives]
            best_reward = max(rewards)
            best_positions = {index for index, reward in enumerate(rewards) if reward == best_reward}
            confidence_order = tuple(sorted(range(len(details)), key=lambda index: details[index]["confidence"], reverse=True))
            reward_order = tuple(sorted(range(len(details)), key=lambda index: rewards[index], reverse=True))
            rank_matches += int(confidence_order == reward_order)
            rank_inversions += int(
                len(details) > 1
                and details[1]["confidence"] < details[0]["confidence"]
                and rewards[1] > rewards[0]
            )
            for position in best_positions:
                position_best[position] += 1
            baseline_top_best += int(0 in best_positions)
            baseline_top_not_best += int(0 not in best_positions)
            reward_gaps.append(best_reward - rewards[0])
            records.append({
                "state": trace.get("selection_state"),
                "candidates": details,
                "selected_action": selected,
                "selected_ngo_id": details[selected]["ngo_id"],
                "selected_reward": result.reward,
                "candidate_rewards": rewards,
                "best_positions": sorted(best_positions),
                "confidence_order": confidence_order,
                "reward_order": reward_order,
                "outcome": result.outcome_label,
            })
            for position, detail in enumerate(details):
                stats = action[position]
                stats["available"] += 1
                stats["identities"].append(detail["ngo_id"])
                stats["best_counterfactual"] += int(position in best_positions)
                identity_by_position[position].append(detail["ngo_id"])
                if selected == position:
                    stats["selected"] += 1
                    stats["rewards"].append(result.reward)
                    stats["success"] += int(result.delivered_quantity > 0 and not result.routed_to_hub)
                    stats["selected_best_counterfactual"] += int(position in best_positions)

    def position_summary(stats):
        return {
            "available": stats["available"],
            "selected": stats["selected"],
            "highest_quality_rate": round(stats["best_counterfactual"] / stats["available"], 4) if stats["available"] else None,
            "best_counterfactual_selected_rate": round(stats["selected_best_counterfactual"] / stats["selected"], 4) if stats["selected"] else None,
            "average_reward": round(mean(stats["rewards"]), 4) if stats["rewards"] else None,
            "success_rate": round(stats["success"] / stats["selected"], 4) if stats["selected"] else None,
            "identity_distribution": dict(Counter(stats["identities"])),
        }

    return {
        "episodes": len(seeds) * evaluation_episodes,
        "multi_candidate_decisions": total_decisions,
        "action": {position: position_summary(stats) for position, stats in action.items()},
        "position_best_counts": position_best,
        "confidence_rank_equals_reward_rank_rate": round(rank_matches / total_decisions, 4) if total_decisions else None,
        "rank_inversion_rate": round(rank_inversions / total_decisions, 4) if total_decisions else None,
        "baseline_top_best_rate": round(baseline_top_best / total_decisions, 4) if total_decisions else None,
        "baseline_top_not_best_rate": round(baseline_top_not_best / total_decisions, 4) if total_decisions else None,
        "baseline_reward_gap": {
            "mean": round(mean(reward_gaps), 4) if reward_gaps else None,
            "median": round(median(reward_gaps), 4) if reward_gaps else None,
            "maximum": round(max(reward_gaps), 4) if reward_gaps else None,
        },
        "records": records,
        "action_semantics": {
            0: "best negotiated candidate by confidence order",
            1: "second negotiated candidate by confidence order",
            2: "third negotiated candidate by confidence order",
        },
    }


def print_diagnosis(report):
    print(f"episodes={report['episodes']} multi_candidate_decisions={report['multi_candidate_decisions']}")
    print(f"action_semantics={report['action_semantics']}")
    print(f"action={report['action']}")
    print(f"position_best_counts={report['position_best_counts']}")
    print(f"confidence_vs_reward_rank={report['confidence_rank_equals_reward_rank_rate']}")
    print(f"rank_inversion_rate={report['rank_inversion_rate']}")
    print(f"baseline_top_best={report['baseline_top_best_rate']} baseline_top_not_best={report['baseline_top_not_best_rate']}")
    print(f"baseline_reward_gap={report['baseline_reward_gap']}")


if __name__ == "__main__":
    print_diagnosis(diagnose_actions())
