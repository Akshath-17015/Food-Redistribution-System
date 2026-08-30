"""Measurement-only longer-training experiment."""

import os
import sys
from statistics import mean, pstdev

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from scripts.baseline_comparison import run_learning_experiment
from scripts.rl_convergence_diagnosis import analyze_convergence

LONG_CHECKPOINTS = (0, 100, 200, 400, 800, 1200, 2000, 4000)
SEEDS = tuple(range(7, 17))
EVALUATION_EPISODES = 200


def run_long_experiment(seeds=SEEDS, checkpoints=LONG_CHECKPOINTS,
                        evaluation_episodes=EVALUATION_EPISODES):
    convergence = analyze_convergence(
        seeds=seeds, checkpoints=checkpoints,
        evaluation_episodes=evaluation_episodes,
    )
    baseline_rl = run_learning_experiment(
        seeds=seeds, intervals=checkpoints,
        evaluation_episodes=evaluation_episodes,
    )
    return {"convergence": convergence, "baseline_rl": baseline_rl}


def _mean_metric(runs, getter):
    values = [getter(run) for run in runs]
    return mean(values), pstdev(values)


def print_long_experiment(report):
    convergence = report["convergence"]
    baseline_rl = report["baseline_rl"]
    for checkpoint in sorted(convergence[next(iter(convergence))]):
        convergence_runs = [seed_report[checkpoint] for seed_report in convergence.values()]
        comparison_runs = [seed_report[checkpoint] for seed_report in baseline_rl.values()]
        eval_mean, eval_sd = _mean_metric(
            convergence_runs, lambda run: run["evaluation"]["average_reward"]
        )
        baseline_mean, baseline_sd = _mean_metric(
            comparison_runs, lambda run: run["baseline"].average_reward
        )
        rl_mean, rl_sd = _mean_metric(
            comparison_runs, lambda run: run["rl"].average_reward
        )
        rl_success, _ = _mean_metric(
            comparison_runs, lambda run: run["rl"].delivery_success_rate
        )
        rl_saved, _ = _mean_metric(
            comparison_runs, lambda run: run["rl"].food_saved
        )
        rl_wasted, _ = _mean_metric(
            comparison_runs, lambda run: run["rl"].food_wasted
        )
        rl_demand, _ = _mean_metric(
            comparison_runs, lambda run: run["rl"].demand_fulfillment
        )
        q_entries, _ = _mean_metric(
            convergence_runs, lambda run: run["q"]["entries"]
        )
        epsilon, _ = _mean_metric(convergence_runs, lambda run: run["epsilon"])
        exploration, _ = _mean_metric(
            convergence_runs, lambda run: run.get("exploration_rate", 0.0)
        )
        revisit, _ = _mean_metric(
            convergence_runs, lambda run: run["visitation"]["revisited_decision_rate"]
        )
        once, _ = _mean_metric(
            convergence_runs, lambda run: run["visitation"]["states_visited_once"]
        )
        two_to_five, _ = _mean_metric(
            convergence_runs, lambda run: run["visitation"]["states_visited_2_to_5"]
        )
        more_than_five, _ = _mean_metric(
            convergence_runs, lambda run: run["visitation"]["states_visited_more_than_5"]
        )
        policy_change, _ = _mean_metric(
            convergence_runs, lambda run: run.get("policy_change_rate", 0.0) or 0.0
        )
        print(
            f"{checkpoint:>4} | epsilon={epsilon:.4f} | explore={exploration:.4f} | "
            f"states_once/2-5/>5={once:.1f}/{two_to_five:.1f}/{more_than_five:.1f} | "
            f"revisit={revisit:.4f} | Q={q_entries:.1f} | "
            f"policy_change={policy_change:.4f} | eval={eval_mean:.4f}+/-{eval_sd:.4f} | "
            f"baseline={baseline_mean:.4f}+/-{baseline_sd:.4f} | "
            f"RL={rl_mean:.4f}+/-{rl_sd:.4f} | success={rl_success:.4f} | "
            f"saved/wasted={rl_saved:.1f}/{rl_wasted:.1f} | demand={rl_demand:.4f}"
        )


if __name__ == "__main__":
    print_long_experiment(run_long_experiment())
