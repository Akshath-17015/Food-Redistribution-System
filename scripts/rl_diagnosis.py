"""Measurement-only diagnosis for the negotiation-plus-RL simulation."""

import random
import os
import sys
from copy import deepcopy
from statistics import mean, pstdev

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from core.expiry import remaining_shelf_life_hours, urgency_score
from core.logistics import simulate_delivery
from core.outcomes import determine_outcome
from core.rewards import compute_reward
from core.rl import QLearningAgent
from core.simulation import ScenarioGenerator, run_episode, euclidean_km

TRAINING_INTERVALS = (0, 100, 200, 300, 400)
SEEDS = tuple(range(7, 17))
EVALUATION_EPISODES = 200


def _empty_action_metric():
    return {"episodes": 0, "reward": [], "saved": 0.0, "wasted": 0.0,
            "successful": 0, "expired": 0, "demand_fulfilled": 0.0}


def _counterfactual_rewards(source, trace):
    remaining = remaining_shelf_life_hours(source.offer.created_at, source.offer.expiry_hours)
    rewards = []
    for detail in trace.get("negotiated_details", []):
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


def measure_rl_batch(scenarios, agent):
    evaluation_agent = deepcopy(agent)
    evaluation_agent.epsilon = 0.0
    trained_state_count = len(agent.q_table)
    negotiation_candidate_counts = {0: 0, 1: 0, 2: 0, 3: 0}
    candidate_counts = {0: 0, 1: 0, 2: 0, 3: 0}
    funnel_totals = {"before_filter": 0, "after_filter": 0, "ranked": 0, "negotiation": 0}
    action_counts = {0: 0, 1: 0, 2: 0}
    by_action = {0: _empty_action_metric(), 1: _empty_action_metric(), 2: _empty_action_metric()}
    accepted_total = 0
    multi_accepted = 0
    single_accepted = 0
    no_accepted = 0
    rejection_reasons = {}
    filter_reasons = {}
    zero_rejection_reasons = {}
    one_rejection_reasons = {}
    zero_case_reasons = {}
    one_case_reasons = {}
    selected_best = 0
    selectable_episodes = 0
    all_rewards = []
    saved = wasted = successful = expired = demand_fulfilled = total_demand = 0.0

    for source in scenarios:
        scenario = deepcopy(source)
        initial = deepcopy(scenario)
        total_demand += sum(max(0.0, ngo.demand) for ngo in initial.ngos)
        trace = {}
        result = run_episode(
            scenario.offer, scenario.ngos, scenario.vehicles, scenario.hub,
            rl_agent=evaluation_agent, use_rl=True, learn=False, trace=trace,
        )
        rl_candidates = trace.get("rl_candidates", 0)
        entering = trace.get("negotiation_candidates", 0)
        funnel_totals["before_filter"] += trace.get("candidates_before_filter", 0)
        funnel_totals["after_filter"] += trace.get("candidates_after_filter", 0)
        funnel_totals["ranked"] += trace.get("candidates_ranked", 0)
        funnel_totals["negotiation"] += entering
        negotiation_candidate_counts[min(3, max(0, entering))] += 1
        candidate_counts[min(3, max(0, rl_candidates))] += 1
        accepted = trace.get("negotiated_candidates", 0)
        accepted_total += accepted
        if accepted == 0:
            no_accepted += 1
        elif accepted == 1:
            single_accepted += 1
        else:
            multi_accepted += 1
        reasons = [
            item["reason"] for item in trace.get("negotiation_results", [])
            if not item["accepted"]
        ]
        for reason in trace.get("filter_rejections", []):
            filter_reasons[reason] = filter_reasons.get(reason, 0) + 1
        for reason in reasons:
            rejection_reasons[reason] = rejection_reasons.get(reason, 0) + 1
        if accepted == 0:
            if reasons:
                for reason in reasons:
                    zero_rejection_reasons[reason] = zero_rejection_reasons.get(reason, 0) + 1
            elif trace.get("candidates_after_filter", 0) == 0:
                reason = "no candidates after filtering"
                zero_rejection_reasons[reason] = zero_rejection_reasons.get(reason, 0) + 1
            if trace.get("candidates_after_filter", 0) == 0:
                reason = "filtering removed all candidates"
                zero_case_reasons[reason] = zero_case_reasons.get(reason, 0) + 1
            else:
                for reason in reasons:
                    zero_case_reasons[reason] = zero_case_reasons.get(reason, 0) + 1
        elif accepted == 1:
            for reason in reasons:
                one_rejection_reasons[reason] = one_rejection_reasons.get(reason, 0) + 1
                one_case_reasons[reason] = one_case_reasons.get(reason, 0) + 1

        saved_amount = result.delivered_quantity if not result.routed_to_hub else initial.offer.quantity
        saved += saved_amount
        wasted += max(0.0, initial.offer.quantity - saved_amount)
        successful += float(result.delivered_quantity > 0 and not result.routed_to_hub)
        expired += float(result.outcome_label == "expired")
        all_rewards.append(result.reward)
        if result.chosen_ngo_id is not None:
            chosen = next(ngo for ngo in initial.ngos if ngo.id == result.chosen_ngo_id)
            demand_fulfilled += min(result.delivered_quantity, chosen.demand)

        action = trace.get("rl_action")
        if isinstance(action, int) and action in action_counts:
            action_counts[action] += 1
            metric = by_action[action]
            metric["episodes"] += 1
            metric["reward"].append(result.reward)
            metric["saved"] += saved_amount
            metric["wasted"] += max(0.0, initial.offer.quantity - saved_amount)
            metric["successful"] += int(result.delivered_quantity > 0 and not result.routed_to_hub)
            metric["expired"] += int(result.outcome_label == "expired")
            if result.chosen_ngo_id is not None:
                chosen = next(ngo for ngo in initial.ngos if ngo.id == result.chosen_ngo_id)
                metric["demand_fulfilled"] += min(result.delivered_quantity, chosen.demand)
            selectable_episodes += 1
            hypothetical = _counterfactual_rewards(initial, trace)
            if hypothetical and result.reward >= max(hypothetical) - 1e-9:
                selected_best += 1

    def finalize(metric):
        count = metric["episodes"]
        return {
            "episodes": count,
            "average_reward": round(mean(metric["reward"]), 4) if count else None,
            "delivery_success_rate": round(metric["successful"] / count, 4) if count else None,
            "food_saved": round(metric["saved"], 2),
            "food_wasted": round(metric["wasted"], 2),
            "demand_fulfillment": round(metric["demand_fulfilled"] / total_demand, 4) if total_demand else 0.0,
            "expiry_rate": round(metric["expired"] / count, 4) if count else None,
        }

    return {
        "episodes": len(scenarios),
        "average_reward": round(mean(all_rewards), 4),
        "food_saved": round(saved, 2),
        "food_wasted": round(wasted, 2),
        "delivery_success_rate": round(successful / len(scenarios), 4),
        "expiry_rate": round(expired / len(scenarios), 4),
        "demand_fulfillment": round(demand_fulfilled / total_demand, 4) if total_demand else 0.0,
        "candidate_counts": candidate_counts,
        "negotiation_candidate_counts": negotiation_candidate_counts,
        "candidate_funnel": {
            field: round(value / len(scenarios), 4)
            for field, value in funnel_totals.items()
        },
        "accepted_average": round(accepted_total / len(scenarios), 4),
        "accepted_multiple_rate": round(multi_accepted / len(scenarios), 4),
        "accepted_single_rate": round(single_accepted / len(scenarios), 4),
        "accepted_none_rate": round(no_accepted / len(scenarios), 4),
        "rejection_reasons": rejection_reasons,
        "filter_reasons": filter_reasons,
        "zero_rejection_reasons": zero_rejection_reasons,
        "one_rejection_reasons": one_rejection_reasons,
        "zero_case_reasons": zero_case_reasons,
        "one_case_reasons": one_case_reasons,
        "action_counts": action_counts,
        "action_rates": {action: round(count / len(scenarios), 4) for action, count in action_counts.items()},
        "by_action": {action: finalize(metric) for action, metric in by_action.items()},
        "selectable_rate": round(selectable_episodes / len(scenarios), 4),
        "selected_best_rate": round(selected_best / selectable_episodes, 4) if selectable_episodes else None,
        "unique_states": trained_state_count,
        "q_table_entries": trained_state_count,
    }


def run_diagnosis(seeds=SEEDS, intervals=TRAINING_INTERVALS, evaluation_episodes=EVALUATION_EPISODES):
    report = {}
    for seed in seeds:
        random.seed(seed)
        training_generator = ScenarioGenerator(seed=seed)
        evaluation_generator = ScenarioGenerator(seed=seed + 10000)
        training = [training_generator.generate(i) for i in range(max(intervals))]
        evaluation = [evaluation_generator.generate(i) for i in range(evaluation_episodes)]
        agent = QLearningAgent(alpha=0.15, gamma=0.9, epsilon=0.3, epsilon_decay=0.99)
        checkpoints = {}
        previous = 0
        for interval in intervals:
            for scenario in training[previous:interval]:
                run_episode(scenario.offer, scenario.ngos, scenario.vehicles, scenario.hub,
                            rl_agent=agent, use_rl=True, learn=True)
                agent.decay_epsilon()
            previous = interval
            checkpoints[interval] = measure_rl_batch(evaluation, agent)
        report[seed] = checkpoints
    return report


def print_diagnosis(report):
    for interval in sorted(next(iter(report.values()))):
        runs = [checkpoints[interval] for checkpoints in report.values()]
        def avg(field):
            return round(mean(run[field] for run in runs), 4)

        action_rates = {
            action: round(mean(run["action_rates"][action] for run in runs), 4)
            for action in range(3)
        }
        candidate_rates = {
            count: round(mean(run["candidate_counts"][count] / run["episodes"] for run in runs), 4)
            for count in range(4)
        }
        entering_rates = {
            count: round(mean(run["negotiation_candidate_counts"][count] / run["episodes"] for run in runs), 4)
            for count in range(4)
        }
        funnel = {
            field: round(mean(run["candidate_funnel"][field] for run in runs), 4)
            for field in ("before_filter", "after_filter", "ranked", "negotiation")
        }
        def merged_reasons(field):
            merged = {}
            for run in runs:
                for reason, count in run[field].items():
                    merged[reason] = merged.get(reason, 0) + count
            return merged
        action_metrics = {
            action: {
                "reward": round(mean(metric["average_reward"] for metric in (run["by_action"][action] for run in runs) if metric["average_reward"] is not None), 4),
                "success": round(mean(metric["delivery_success_rate"] for metric in (run["by_action"][action] for run in runs) if metric["delivery_success_rate"] is not None), 4),
                "saved": round(mean(metric["food_saved"] for metric in (run["by_action"][action] for run in runs)), 2),
                "wasted": round(mean(metric["food_wasted"] for metric in (run["by_action"][action] for run in runs)), 2),
                "demand": round(mean(metric["demand_fulfillment"] for metric in (run["by_action"][action] for run in runs)), 4),
                "expiry": round(mean(metric["expiry_rate"] for metric in (run["by_action"][action] for run in runs) if metric["expiry_rate"] is not None), 4),
            }
            for action in range(3)
        }
        print(
            f"{interval:>3} training | reward={avg('average_reward'):.4f} | "
            f"states/Q={avg('unique_states'):.1f} | choices(2+)={avg('selectable_rate'):.4f} | "
            f"funnel={funnel} | actions={action_rates} | entering={entering_rates} | RL_candidates={candidate_rates} | "
            f"accepted_avg={avg('accepted_average'):.4f} | "
            f"accepted(0/1/2+)={avg('accepted_none_rate'):.4f}/"
            f"{avg('accepted_single_rate'):.4f}/{avg('accepted_multiple_rate'):.4f} | "
            f"filter_rejections={merged_reasons('filter_reasons')} | "
            f"negotiation_rejections={merged_reasons('rejection_reasons')} | "
            f"zero_cases={merged_reasons('zero_case_reasons')} | "
            f"one_other={merged_reasons('one_case_reasons')} | "
            f"best={avg('selected_best_rate') if avg('selected_best_rate') is not None else 'N/A'} | "
            f"action_metrics={action_metrics}"
        )


if __name__ == "__main__":
    print_diagnosis(run_diagnosis())
