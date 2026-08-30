"""Measurement-only diagnosis of Q-learning convergence and exploration."""

import os
import random
import sys
from copy import deepcopy
from statistics import mean, pvariance

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

import core.rl as rl_module
from core.rl import QLearningAgent
from core.simulation import ScenarioGenerator, run_episode

CHECKPOINTS = (0, 50, 100, 200, 300, 400)
SEEDS = tuple(range(7, 17))
EVALUATION_EPISODES = 200


class MeasuredAgent(QLearningAgent):
    """Record calls around the unchanged parent action-selection method."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.actions = []
        self.exploratory = 0
        self.greedy = 0

    def select_action(self, state, num_available_actions):
        original_random = rl_module.random.random
        draws = []

        def record_random():
            value = original_random()
            draws.append(value)
            return value

        rl_module.random.random = record_random
        try:
            action = super().select_action(state, num_available_actions)
        finally:
            rl_module.random.random = original_random
        self.actions.append(action)
        if draws and draws[0] < self.epsilon:
            self.exploratory += 1
        else:
            self.greedy += 1
        return action


def _q_snapshot(agent):
    return {state: tuple(values) for state, values in agent.q_table.items()}


def _q_metrics(previous, current):
    changes = []
    changed_values = 0
    for state in set(previous) | set(current):
        before = previous.get(state, (0.0, 0.0, 0.0))
        after = current.get(state, (0.0, 0.0, 0.0))
        for old, new in zip(before, after):
            delta = abs(new - old)
            changes.append(delta)
            changed_values += int(delta > 1e-12)
    return {
        "average_absolute_change": round(mean(changes), 6) if changes else 0.0,
        "changed_q_values": changed_values,
        "average_q_value": round(mean(value for values in current.values() for value in values), 6) if current else 0.0,
        "minimum_q_value": round(min(value for values in current.values() for value in values), 6) if current else 0.0,
        "maximum_q_value": round(max(value for values in current.values() for value in values), 6) if current else 0.0,
        "entries": len(current),
    }


def _greedy_policy(snapshot):
    return {state: max(range(len(values)), key=values.__getitem__) for state, values in snapshot.items()}


def _visitation_metrics(visits, multi_visits, decisions):
    counts = list(visits.values())
    return {
        "unique_states": len(counts),
        "states_visited_once": sum(count == 1 for count in counts),
        "states_visited_2_to_5": sum(2 <= count <= 5 for count in counts),
        "states_visited_more_than_5": sum(count > 5 for count in counts),
        "unseen_decision_rate": round(sum(count == 1 for count in counts) / decisions, 4) if decisions else 0.0,
        "revisited_decision_rate": round(sum(max(0, count - 1) for count in counts) / decisions, 4) if decisions else 0.0,
        "average_visits_per_state": round(mean(counts), 4) if counts else 0.0,
        "multi_action_unique_states": len(multi_visits),
        "multi_action_state_visits": sum(multi_visits.values()),
        "top_10_states": sorted(visits.items(), key=lambda item: item[1], reverse=True)[:10],
        "top_10_decision_share": round(sum(sorted(counts, reverse=True)[:10]) / decisions, 4) if decisions else 0.0,
    }


def _evaluation(agent, scenarios):
    evaluator = deepcopy(agent)
    evaluator.epsilon = 0.0
    rewards = []
    actions = []
    for source in scenarios:
        scenario = deepcopy(source)
        trace = {}
        result = run_episode(
            scenario.offer, scenario.ngos, scenario.vehicles, scenario.hub,
            rl_agent=evaluator, use_rl=True, learn=False, trace=trace,
        )
        rewards.append(result.reward)
        if trace.get("rl_action") is not None:
            actions.append(trace["rl_action"])
    return {
        "average_reward": round(mean(rewards), 4),
        "reward_variance": round(pvariance(rewards), 6),
        "greedy_action_distribution": {
            action: round(actions.count(action) / len(actions), 4) if actions else 0.0
            for action in range(3)
        },
        "greedy_action_count": len(actions),
    }


def analyze_convergence(seeds=SEEDS, checkpoints=CHECKPOINTS,
                        evaluation_episodes=EVALUATION_EPISODES):
    per_seed = {}
    for seed in seeds:
        random.seed(seed)
        generator = ScenarioGenerator(seed=seed)
        training = [generator.generate(i) for i in range(max(checkpoints))]
        evaluation_generator = ScenarioGenerator(seed=seed + 10000)
        evaluation = [evaluation_generator.generate(i) for i in range(evaluation_episodes)]
        agent = MeasuredAgent(alpha=0.15, gamma=0.9, epsilon=0.3, epsilon_decay=0.99)
        visits = {}
        multi_visits = {}
        snapshots = {0: _q_snapshot(agent)}
        checkpoint_metrics = {0: {
            "epsilon": agent.epsilon,
            "training_decisions": 0,
            "exploratory_actions": 0,
            "greedy_actions": 0,
            "exploration_rate": 0.0,
            "greedy_rate": 0.0,
            "action_distribution": {0: 0.0, 1: 0.0, 2: 0.0},
            "state_visits": {},
            "multi_action_state_visits": {},
            "visitation": _visitation_metrics({}, {}, 0),
            "q": _q_metrics({}, snapshots[0]),
            "evaluation": _evaluation(agent, evaluation),
        }}
        previous = 0
        for checkpoint in checkpoints[1:]:
            for episode_id in range(previous, checkpoint):
                scenario = training[episode_id]
                trace = {}
                before_actions = len(agent.actions)
                run_episode(
                    scenario.offer, scenario.ngos, scenario.vehicles, scenario.hub,
                    rl_agent=agent, use_rl=True, learn=True, trace=trace,
                )
                if len(agent.actions) > before_actions:
                    state = trace.get("update_state")
                    if state is not None:
                        visits[state] = visits.get(state, 0) + 1
                        if trace.get("rl_candidates", 0) >= 2:
                            multi_visits[state] = multi_visits.get(state, 0) + 1
                agent.decay_epsilon()
            previous = checkpoint
            snapshot = _q_snapshot(agent)
            snapshots[checkpoint] = snapshot
            q = _q_metrics(snapshots[checkpoints[checkpoints.index(checkpoint) - 1]], snapshot)
            checkpoint_metrics[checkpoint] = {
                "epsilon": agent.epsilon,
                "training_decisions": len(agent.actions),
                "exploratory_actions": agent.exploratory,
                "greedy_actions": agent.greedy,
                "exploration_rate": round(agent.exploratory / len(agent.actions), 4) if agent.actions else 0.0,
                "greedy_rate": round(agent.greedy / len(agent.actions), 4) if agent.actions else 0.0,
                "action_distribution": {
                    action: round(agent.actions.count(action) / len(agent.actions), 4) if agent.actions else 0.0
                    for action in range(3)
                },
                "state_visits": dict(visits),
                "multi_action_state_visits": dict(multi_visits),
                "visitation": _visitation_metrics(visits, multi_visits, len(agent.actions)),
                "q": q,
                "evaluation": _evaluation(agent, evaluation),
            }
        policies = {checkpoint: _greedy_policy(snapshots[checkpoint]) for checkpoint in checkpoints}
        for checkpoint in checkpoints[1:]:
            prior_checkpoint = max(value for value in checkpoints if value < checkpoint)
            prior = policies[prior_checkpoint]
            current = policies[checkpoint]
            shared = set(prior) & set(current)
            changes = sum(prior[state] != current[state] for state in shared)
            checkpoint_metrics[checkpoint]["policy_change_rate"] = round(changes / len(shared), 4) if shared else None
        per_seed[seed] = checkpoint_metrics
    return per_seed


def summarize(report):
    checkpoints = sorted(next(iter(report.values()))) if report else []
    for checkpoint in checkpoints:
        runs = [seed_report[checkpoint] for seed_report in report.values()]
        q = [run["q"] for run in runs]
        evals = [run["evaluation"] for run in runs]
        action_summary = {
            action: round(mean(run["action_distribution"][action] for run in runs), 4)
            for action in range(3)
        }
        print(
            f"{checkpoint:>3} episodes | epsilon={mean(run['epsilon'] for run in runs):.4f} | "
            f"explore={mean(run.get('exploration_rate', 0.0) for run in runs):.4f} | "
            f"greedy={mean(run.get('greedy_rate', 0.0) for run in runs):.4f} | "
            f"states/Q={mean(item['entries'] for item in q):.1f} | "
            f"q_avg={mean(item['average_q_value'] for item in q):.4f} | "
            f"q_min={mean(item['minimum_q_value'] for item in q):.4f} | "
            f"q_max={mean(item['maximum_q_value'] for item in q):.4f} | "
            f"q_delta={mean(item['average_absolute_change'] for item in q):.6f} | "
            f"q_changed={mean(item['changed_q_values'] for item in q):.1f} | "
            f"revisit={mean(run['visitation']['revisited_decision_rate'] for run in runs):.4f} | "
            f"visit_buckets=({mean(run['visitation']['states_visited_once'] for run in runs):.1f},"
            f"{mean(run['visitation']['states_visited_2_to_5'] for run in runs):.1f},"
            f"{mean(run['visitation']['states_visited_more_than_5'] for run in runs):.1f}) | "
            f"multi_states={mean(run['visitation']['multi_action_unique_states'] for run in runs):.1f} | "
            f"top10={mean(run['visitation']['top_10_decision_share'] for run in runs):.4f} | "
            f"actions={action_summary} | "
            f"eval_reward={mean(item['average_reward'] for item in evals):.4f} | "
            f"eval_var={mean(item['reward_variance'] for item in evals):.6f} | "
            f"eval_actions={mean(item['greedy_action_count'] for item in evals):.1f} | "
            f"policy_change={mean(run.get('policy_change_rate', 0.0) or 0.0 for run in runs):.4f}"
        )


if __name__ == "__main__":
    summarize(analyze_convergence())
