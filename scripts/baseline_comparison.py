"""
Baseline comparison (Step 26): runs the same randomized stream of offers
through the simulation twice -- once with pure negotiation (no RL), once
with RL-assisted selection -- and compares outcomes. Run directly:

    python3 scripts/baseline_comparison.py

Pure Python, no external dependencies, no network required.
"""

import sys
import os
import random
from copy import deepcopy
from dataclasses import dataclass
from statistics import mean, pstdev
from typing import Optional

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from core.simulation import ScenarioGenerator, run_episode
from core.rl import QLearningAgent

N_EPISODES = 400
EXPERIMENT_INTERVALS = (0, 100, 200, 300, 400)
EXPERIMENT_SEEDS = (7, 17, 27)
EVALUATION_EPISODES = 100


@dataclass
class BatchMetrics:
    average_reward: float
    food_saved: float
    food_wasted: float
    delivery_success_rate: float
    expired_delivery_rate: float
    demand_fulfillment: float
    negotiation_success_rate: float | None
    average_delivery_time: float | None
    unique_states: int = 0
    q_table_entries: int = 0


def _scenario_batch(seed, count):
    generator = ScenarioGenerator(seed=seed)
    return [generator.generate(i) for i in range(count)]


def measure_batch(scenarios, policy="confidence", use_rl=None, rl_agent=None, learn=True):
    if use_rl is True:
        policy = "rl"
    elif use_rl is False and policy == "confidence":
        policy = "confidence"
    is_rl = (policy == "rl")
    evaluation_agent = deepcopy(rl_agent) if is_rl and rl_agent is not None and not learn else rl_agent
    if is_rl and evaluation_agent is not None and not learn:
        evaluation_agent.epsilon = 0.0
    initial_state_count = len(rl_agent.q_table) if is_rl and rl_agent is not None else 0
    results = []
    total_demand = 0.0
    fulfilled_demand = 0.0
    for source in scenarios:
        scenario = deepcopy(source)
        total_demand += sum(max(0.0, ngo.demand) for ngo in scenario.ngos)
        result = run_episode(
            scenario.offer, scenario.ngos, scenario.vehicles, scenario.hub,
            rl_agent=evaluation_agent, policy=policy, learn=learn,
        )
        results.append(result)
        if result.chosen_ngo_id is not None:
            chosen = next(ngo for ngo in scenario.ngos if ngo.id == result.chosen_ngo_id)
            fulfilled_demand += min(result.delivered_quantity, chosen.demand)

    saved = sum(
        result.delivered_quantity if not result.routed_to_hub else source.offer.quantity
        for source, result in zip(scenarios, results)
    )
    total_food = sum(source.offer.quantity for source in scenarios)
    delivery_times = [r.delivery_time_hours for r in results if r.delivery_time_hours is not None]
    successful_deliveries = sum(1 for r in results if r.delivered_quantity > 0 and not r.routed_to_hub)
    expired = sum(1 for r in results if r.outcome_label == "expired")
    negotiations = sum(1 for r in results if r.negotiation_success)
    return BatchMetrics(
        average_reward=round(mean(r.reward for r in results), 4),
        food_saved=round(saved, 2),
        food_wasted=round(max(0.0, total_food - saved), 2),
        delivery_success_rate=round(successful_deliveries / len(results), 4),
        expired_delivery_rate=round(expired / len(results), 4),
        demand_fulfillment=round(fulfilled_demand / total_demand, 4) if total_demand else 0.0,
        negotiation_success_rate=(round(negotiations / len(results), 4) if not is_rl else None),
        average_delivery_time=round(mean(delivery_times), 4) if delivery_times else None,
        unique_states=(initial_state_count if is_rl and not learn else len(rl_agent.q_table)) if rl_agent is not None else 0,
        q_table_entries=(initial_state_count if is_rl and not learn else len(rl_agent.q_table)) if rl_agent is not None else 0,
    )


def run_learning_experiment(
    seeds=EXPERIMENT_SEEDS,
    intervals=EXPERIMENT_INTERVALS,
    evaluation_episodes=EVALUATION_EPISODES,
):
    """Measure checkpoints on identical held-out scenarios for each seed."""
    experiment = {}
    for seed in seeds:
        random.seed(seed)
        training = _scenario_batch(seed, max(intervals))
        evaluation = _scenario_batch(seed + 10000, evaluation_episodes)
        agent = QLearningAgent(alpha=0.15, gamma=0.9, epsilon=0.3, epsilon_decay=0.99)
        checkpoints = {}
        previous_interval = 0
        for interval in intervals:
            for scenario in training[previous_interval:interval]:
                run_episode(
                    scenario.offer, scenario.ngos, scenario.vehicles, scenario.hub,
                    rl_agent=agent, policy="rl", learn=True,
                )
                agent.decay_epsilon()
            previous_interval = interval
            baseline = measure_batch(evaluation, policy="confidence", learn=False)
            rl_metrics = measure_batch(evaluation, policy="rl", rl_agent=agent, learn=False)
            checkpoints[interval] = {"baseline": baseline, "rl": rl_metrics}
        experiment[seed] = checkpoints
    return experiment


def print_learning_experiment(experiment):
    intervals = sorted(next(iter(experiment.values()))) if experiment else []
    def summary(metrics, field):
        values = [getattr(runs[interval][metrics], field) for runs in experiment.values()]
        return f"{mean(values):.4f} +/- {pstdev(values):.4f}"

    for interval in intervals:
        print(
            f"{interval:>3} episodes | baseline reward {summary('baseline', 'average_reward')} | "
            f"RL reward {summary('rl', 'average_reward')} | "
            f"RL saved {summary('rl', 'food_saved')} | wasted {summary('rl', 'food_wasted')} | "
            f"success {summary('rl', 'delivery_success_rate')} | "
            f"expired {summary('rl', 'expired_delivery_rate')} | "
            f"demand {summary('rl', 'demand_fulfillment')} | "
            f"states/Q {summary('rl', 'unique_states')}"
        )


def run_batch(policy: str = "confidence", use_rl: Optional[bool] = None, rl_agent=None, seed=7):
    if use_rl is True:
        policy = "rl"
    elif use_rl is False and policy == "confidence":
        policy = "confidence"
    generator = ScenarioGenerator(seed=seed)
    results = []
    for i in range(N_EPISODES):
        scenario = generator.generate(i)
        for ngo in scenario.ngos:
            ngo.current_load = max(0.0, ngo.current_load - ngo.max_capacity * 0.08)
        scenario.hub.current_stock = max(0.0, scenario.hub.current_stock - scenario.hub.capacity * 0.1)

        r = run_episode(
            scenario.offer, scenario.ngos, scenario.vehicles, scenario.hub,
            rl_agent=rl_agent, policy=policy,
        )
        results.append(r)
        if policy == "rl" and rl_agent:
            rl_agent.decay_epsilon()
    return results


def summarize(name, results):
    rewards = [r.reward for r in results]
    wasted = sum(1 for r in results if r.wasted)
    hubbed = sum(1 for r in results if r.routed_to_hub)
    delivered = len(results) - wasted - hubbed
    print(f"\n--- {name} ---")
    print(f"  episodes: {len(results)}")
    print(f"  avg reward: {mean(rewards):.4f}")
    print(f"  delivered directly: {delivered} ({delivered/len(results)*100:.1f}%)")
    print(f"  routed to hub: {hubbed} ({hubbed/len(results)*100:.1f}%)")
    print(f"  wasted: {wasted} ({wasted/len(results)*100:.1f}%)")


if __name__ == "__main__":
    print(f"Running baseline comparison: {N_EPISODES} episodes each, same offer stream (seed=7).")

    confidence_results = run_batch(policy="confidence")
    summarize("Primary Policy: Confidence-ranked + negotiation", confidence_results)

    rl_agent = QLearningAgent(alpha=0.15, gamma=0.9, epsilon=0.3, epsilon_decay=0.99)
    rl_results = run_batch(policy="rl", rl_agent=rl_agent)
    summarize("Experimental Policy: RL-assisted selection + negotiation", rl_results)

    print(f"\nRL agent: {rl_agent.table_size()} distinct states learned, final epsilon={rl_agent.epsilon:.3f}")
    print("\nNote: this is a synthetic offer stream for comparison purposes, not real")
    print("production data -- treat the percentages as illustrative, not a benchmark claim.")

