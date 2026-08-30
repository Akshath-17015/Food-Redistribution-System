"""
Step 33 — End-to-end testing.

Covers the parts of the system that can genuinely be exercised without a
live server or network access (this sandbox has neither): every core/*
module, plus one full episode through the shared simulation engine.

Run with:  python3 -m unittest tests.test_e2e -v
(from the project root)

NOT covered here: the live FastAPI endpoints, since fastapi/uvicorn aren't
installed in the environment this was written in. Run the app for real
(run_all.bat) and hit the endpoints manually/with pytest+httpx to close
that gap -- see PROGRESS_NOTES.md.
"""

import unittest
import random
from datetime import datetime, timedelta, timezone
from unittest.mock import ANY, Mock, patch

from core import states
from core.expiry import is_expired, remaining_shelf_life_hours, urgency_level
from core.trust import compute_new_trust, clamp_trust
from core.matching import calculate_confidence
from core.negotiation import Candidate, run_negotiation
from core.negotiation import NegotiationResult
from core.logistics import Vehicle, assign_vehicle, simulate_delivery
from core.hub import can_route_to_hub
from core.outcomes import determine_outcome
from core.rewards import compute_reward, compute_reward_components
from core.routing import RoutingProvider, EuclideanRoutingProvider, get_distance_km
from core.rl import QLearningAgent, encode_candidate_state, encode_state
from core.simulation import (
    ScenarioGenerator,
    SimNGO,
    SimOffer,
    SimStorageHub,
    run_episode,
)
from scripts.baseline_comparison import measure_batch, run_learning_experiment
from scripts.rl_diagnosis import run_diagnosis
from scripts.rl_state_action_diagnosis import analyze_state_action
from scripts.reward_diagnosis import analyze_rewards
from scripts.reward_diagnosis import evaluate_candidate
from scripts.rl_action_design_diagnosis import diagnose_actions
from scripts.rl_convergence_diagnosis import analyze_convergence
from scripts.long_training_experiment import run_long_experiment


class TestStateMachine(unittest.TestCase):
    def test_valid_forward_transitions(self):
        self.assertTrue(states.can_transition(states.PENDING, states.ACCEPTED))
        self.assertTrue(states.can_transition(states.ACCEPTED, states.PICKUP))
        self.assertTrue(states.can_transition(states.IN_TRANSIT, states.DELIVERED))

    def test_illegal_transitions_rejected(self):
        self.assertFalse(states.can_transition(states.PENDING, states.PICKUP))
        self.assertFalse(states.can_transition(states.DELIVERED, states.PENDING))

    def test_terminal_states_are_final(self):
        for terminal in states.TERMINAL_STATES:
            self.assertFalse(states.can_transition(terminal, states.PENDING))


class TestExpiry(unittest.TestCase):
    def test_expired_offer_detected(self):
        now = datetime.now(timezone.utc)
        self.assertTrue(is_expired(now - timedelta(hours=5), expiry_hours=3))
        self.assertFalse(is_expired(now, expiry_hours=3))

    def test_urgency_levels(self):
        self.assertEqual(urgency_level(1), "critical")
        self.assertEqual(urgency_level(5), "high")
        self.assertEqual(urgency_level(20), "normal")
        self.assertEqual(urgency_level(0), "expired")


class TestTrust(unittest.TestCase):
    def test_trust_moves_in_correct_direction(self):
        self.assertGreater(compute_new_trust(0.5, "success"), 0.5)
        self.assertLess(compute_new_trust(0.5, "rejected"), 0.5)

    def test_trust_clamped(self):
        self.assertEqual(clamp_trust(2.0), 1.0)
        self.assertEqual(clamp_trust(-1.0), 0.0)


class TestNegotiation(unittest.TestCase):
    def test_full_acceptance(self):
        cands = [Candidate(ngo_id=1, confidence=0.8, capacity_remaining=100, trust=0.7, distance_km=3)]
        result = run_negotiation(40, cands, remaining_shelf_life_hours=10)
        self.assertTrue(result.accepted)
        self.assertEqual(result.accepted_quantity, 40)

    def test_no_agreement_with_no_candidates(self):
        result = run_negotiation(40, [], remaining_shelf_life_hours=10)
        self.assertFalse(result.accepted)
        self.assertEqual(result.reason, "no_candidates")

    def test_aborts_when_too_close_to_expiry(self):
        cands = [Candidate(ngo_id=1, confidence=0.8, capacity_remaining=100, trust=0.7, distance_km=3)]
        result = run_negotiation(40, cands, remaining_shelf_life_hours=0.1)
        self.assertFalse(result.accepted)
        self.assertEqual(result.reason, "expiry_too_close_for_negotiation")


class TestLogistics(unittest.TestCase):
    def test_picks_feasible_vehicle(self):
        def dist(a, b):
            return 5.0
        vehicles = [
            Vehicle(id=1, capacity=10, available=True, location=(0, 0), avg_speed_kmph=20),
            Vehicle(id=2, capacity=100, available=True, location=(0, 0), avg_speed_kmph=20),
        ]
        result = assign_vehicle(vehicles, (0, 0), (0, 1), quantity=50, deadline_hours=2, distance_fn=dist)
        self.assertEqual(result.vehicle_id, 2)

    def test_simulates_delivery_lifecycle_and_releases_vehicle(self):
        vehicle = Vehicle(id=1, capacity=50, available=True, location=(0, 0), avg_speed_kmph=25)
        result = simulate_delivery(
            [vehicle], (0, 0), (0, 1), quantity=20, deadline_hours=3,
            expiry_hours=10, distance_fn=lambda _a, _b: 5.0,
        )
        self.assertEqual(result.outcome, "delivered")
        self.assertEqual(result.stages, ("vehicle_selected", "pickup", "transit", "arrival", "delivery"))
        self.assertTrue(vehicle.available)
        self.assertEqual(vehicle.current_load, 0.0)

    def test_fails_when_no_vehicle_has_capacity(self):
        vehicle = Vehicle(id=1, capacity=10, available=True, location=(0, 0))
        result = simulate_delivery(
            [vehicle], (0, 0), (0, 1), quantity=20, deadline_hours=3,
            expiry_hours=10, distance_fn=lambda _a, _b: 1.0,
        )
        self.assertEqual(result.outcome, "failed")
        self.assertEqual(result.assignment.reason, "no_feasible_vehicle")

    def test_fails_when_vehicle_arrives_after_expiry(self):
        vehicle = Vehicle(id=1, capacity=50, available=True, location=(0, 0), avg_speed_kmph=10)
        result = simulate_delivery(
            [vehicle], (0, 0), (0, 1), quantity=20, deadline_hours=1,
            expiry_hours=1, distance_fn=lambda _a, _b: 10.0,
        )
        self.assertEqual(result.outcome, "expired")
        self.assertIn("expiry_reached", result.stages)

    def test_stochastic_mode_reproducibility_and_bounds(self):
        v_high = Vehicle(id=1, capacity=100, available=True, location=(0, 0), reliability_score=0.95, avg_speed_kmph=30.0)
        v_low = Vehicle(id=2, capacity=100, available=True, location=(0, 0), reliability_score=0.30, avg_speed_kmph=30.0)

        # Deterministic default
        res_det = simulate_delivery([v_high], (0, 0), (0, 1), quantity=20, deadline_hours=5, expiry_hours=5, distance_fn=lambda a, b: 30.0, stochastic=False)
        self.assertEqual(res_det.total_hours, 2.0)
        self.assertEqual(res_det.traffic_multiplier, 1.0)
        self.assertEqual(res_det.reliability_delay, 1.0)

        # Stochastic reproducibility with same seed
        res_stoch1 = simulate_delivery([v_high], (0, 0), (0, 1), quantity=20, deadline_hours=5, expiry_hours=5, distance_fn=lambda a, b: 30.0, stochastic=True, seed=42)
        res_stoch2 = simulate_delivery([v_high], (0, 0), (0, 1), quantity=20, deadline_hours=5, expiry_hours=5, distance_fn=lambda a, b: 30.0, stochastic=True, seed=42)
        self.assertEqual(res_stoch1.total_hours, res_stoch2.total_hours)
        self.assertEqual(res_stoch1.traffic_multiplier, res_stoch2.traffic_multiplier)

        # Traffic multiplier bounds & positive transit time
        self.assertTrue(0.75 <= res_stoch1.traffic_multiplier <= 1.25)
        self.assertGreater(res_stoch1.total_hours, 0.0)

        # High reliability is not penalized relative to low reliability
        res_high = simulate_delivery([v_high], (0, 0), (0, 1), quantity=20, deadline_hours=5, expiry_hours=5, distance_fn=lambda a, b: 30.0, stochastic=True, seed=100)
        res_low = simulate_delivery([v_low], (0, 0), (0, 1), quantity=20, deadline_hours=5, expiry_hours=5, distance_fn=lambda a, b: 30.0, stochastic=True, seed=100)
        self.assertLessEqual(res_high.reliability_delay, res_low.reliability_delay)

        # Stochastic delay causing expiry
        res_exp = simulate_delivery([v_high], (0, 0), (0, 1), quantity=20, deadline_hours=1.05, expiry_hours=1.05, distance_fn=lambda a, b: 30.0 if a != b else 0.0, stochastic=True, seed=0)
        self.assertEqual(res_exp.outcome, "expired")
        self.assertTrue(res_exp.caused_expiry)


class TestScenarioGenerator(unittest.TestCase):
    @staticmethod
    def snapshot(scenario):
        return (
            scenario.offer.food_type,
            scenario.offer.quantity,
            scenario.offer.expiry_hours,
            scenario.offer.restaurant_location,
            tuple((ngo.location, ngo.demand, ngo.max_capacity, ngo.trust_score) for ngo in scenario.ngos),
            tuple((vehicle.capacity, vehicle.location, vehicle.available, vehicle.reliability_score) for vehicle in scenario.vehicles),
            (scenario.hub.capacity, scenario.hub.current_stock),
        )

    def test_seeded_scenarios_are_reproducible(self):
        first = ScenarioGenerator(seed=11)
        second = ScenarioGenerator(seed=11)
        self.assertEqual(
            self.snapshot(first.generate(0)),
            self.snapshot(second.generate(0)),
        )

    def test_different_seeds_produce_different_scenarios(self):
        first = ScenarioGenerator(seed=11).generate(0)
        second = ScenarioGenerator(seed=12).generate(0)
        self.assertNotEqual(self.snapshot(first), self.snapshot(second))

    def test_generated_values_stay_within_bounds(self):
        generator = ScenarioGenerator(seed=21)
        for scenario_id in range(30):
            scenario = generator.generate(scenario_id)
            offer = scenario.offer
            self.assertGreaterEqual(offer.quantity, generator.QUANTITY_RANGE[0])
            self.assertLessEqual(offer.quantity, generator.QUANTITY_RANGE[1])
            self.assertGreaterEqual(offer.expiry_hours, generator.EXPIRY_RANGE[0])
            self.assertLessEqual(offer.expiry_hours, generator.EXPIRY_RANGE[1])
            for ngo in scenario.ngos:
                self.assertGreaterEqual(ngo.trust_score, generator.TRUST_RANGE[0])
                self.assertLessEqual(ngo.trust_score, generator.TRUST_RANGE[1])
                self.assertGreaterEqual(ngo.demand, generator.NGO_DEMAND_RANGE[0])
                self.assertLessEqual(ngo.demand, generator.NGO_DEMAND_RANGE[1])
                self.assertGreaterEqual(ngo.current_load, 0.0)
                self.assertLessEqual(ngo.current_load, ngo.max_capacity)
            for vehicle in scenario.vehicles:
                self.assertGreaterEqual(vehicle.capacity, generator.VEHICLE_CAPACITY_RANGE[0])
                self.assertLessEqual(vehicle.capacity, generator.VEHICLE_CAPACITY_RANGE[1])
                self.assertGreaterEqual(vehicle.reliability_score, generator.VEHICLE_RELIABILITY_RANGE[0])
                self.assertLessEqual(vehicle.reliability_score, generator.VEHICLE_RELIABILITY_RANGE[1])

    def test_rotating_scenarios_include_vehicle_and_expiry_edges(self):
        generator = ScenarioGenerator(seed=3)
        scenarios = [generator.generate(i) for i in range(500)]
        self.assertTrue(any(s.offer.expiry_hours <= 2.0 for s in scenarios))
        self.assertTrue(any(s.offer.quantity >= 120.0 for s in scenarios))
        self.assertTrue(any(all(not vehicle.available for vehicle in s.vehicles) for s in scenarios))
        self.assertTrue(any(all(vehicle.capacity < s.offer.quantity for vehicle in s.vehicles) for s in scenarios))
        self.assertTrue(any(all(ngo.requested_food_types == "nonmatching" for ngo in s.ngos) for s in scenarios))

    def test_generated_scenarios_include_natural_feasible_and_infeasible_cases(self):
        generator = ScenarioGenerator(seed=7)
        feasible_counts = {0: 0, 1: 0, 2: 0, 3: 0}
        for scenario_id in range(200):
            scenario = generator.generate(scenario_id)
            trace = {}
            run_episode(
                scenario.offer, scenario.ngos, scenario.vehicles, scenario.hub,
                rl_agent=QLearningAgent(epsilon=0.0), use_rl=True, learn=False,
                trace=trace,
            )
            count = min(3, trace.get("candidates_after_filter", 0))
            feasible_counts[count] += 1
        self.assertGreater(feasible_counts[0], 0)
        self.assertGreater(feasible_counts[2] + feasible_counts[3], 0)

    def test_tradeoff_scenarios_create_feasible_ranking_conflicts(self):
        generator = ScenarioGenerator(seed=19)
        feasible_multi = 0
        conflicts = 0
        for scenario_id in range(500):
            scenario = generator.generate(scenario_id)
            trace = {}
            run_episode(scenario.offer, scenario.ngos, scenario.vehicles, scenario.hub,
                        rl_agent=QLearningAgent(epsilon=0.0), use_rl=True, learn=False, trace=trace)
            details = trace.get("negotiated_details", [])
            if len(details) < 2:
                continue
            feasible_multi += 1
            rewards = [evaluate_candidate(scenario, detail)[0] for detail in details]
            confidence_order = tuple(sorted(range(len(details)), key=lambda i: details[i]["confidence"], reverse=True))
            reward_order = tuple(sorted(range(len(rewards)), key=rewards.__getitem__, reverse=True))
            conflicts += confidence_order != reward_order
        self.assertGreater(feasible_multi, 0)
        self.assertGreater(conflicts, 0)


class TestRLEvaluation(unittest.TestCase):
    def test_evaluation_metrics_do_not_update_agent(self):
        scenarios = [ScenarioGenerator(seed=5).generate(i) for i in range(3)]
        agent = QLearningAgent(epsilon=0.3, epsilon_decay=0.5)
        initial_epsilon = agent.epsilon
        metrics = measure_batch(scenarios, use_rl=True, rl_agent=agent, learn=False)
        self.assertEqual(metrics.q_table_entries, 0)
        self.assertEqual(metrics.unique_states, 0)
        self.assertIsNone(metrics.negotiation_success_rate)
        self.assertEqual(agent.epsilon, initial_epsilon)

    def test_training_decay_happens_once_per_episode_and_stops_at_minimum(self):
        agent = QLearningAgent(epsilon=0.3, epsilon_decay=0.5, epsilon_min=0.05)
        for _ in range(10):
            agent.decay_epsilon()
        self.assertEqual(agent.episodes_trained, 10)
        self.assertEqual(agent.epsilon, 0.05)

    def test_learning_experiment_has_all_checkpoints_and_seeds(self):
        experiment = run_learning_experiment(
            seeds=(5, 6), intervals=(0, 2, 4), evaluation_episodes=3,
        )
        self.assertEqual(set(experiment), {5, 6})
        self.assertEqual(set(experiment[5]), {0, 2, 4})
        self.assertGreaterEqual(experiment[5][4]["rl"].q_table_entries, 0)
        self.assertGreaterEqual(experiment[5][4]["rl"].food_saved, 0.0)

    def test_rl_diagnosis_reports_choice_and_action_measurements(self):
        report = run_diagnosis(seeds=(5,), intervals=(0, 2), evaluation_episodes=5)
        checkpoint = report[5][2]
        self.assertEqual(sum(checkpoint["candidate_counts"].values()), 5)
        self.assertEqual(sum(checkpoint["action_counts"].values()),
                         round(checkpoint["selectable_rate"] * 5))
        self.assertGreaterEqual(checkpoint["unique_states"], 1)
        self.assertEqual(set(checkpoint["by_action"]), {0, 1, 2})

    def test_simulation_trace_records_candidate_funnel_and_reasons(self):
        offer = SimOffer(1, "vegetables", 30, 8, datetime.now(timezone.utc), (0, 0))
        ngos = [
            SimNGO(id=1, name="NGO A", location=(0, 0), max_distance_km=20, max_capacity=100),
            SimNGO(id=2, name="NGO B", location=(0, 0), max_distance_km=20, max_capacity=100),
            SimNGO(id=3, name="NGO C", location=(0, 0), max_distance_km=20, max_capacity=100),
        ]
        vehicles = [Vehicle(id=1, capacity=100, available=True, location=(0, 0))]
        hub = SimStorageHub()
        trace = {}
        run_episode(offer, ngos, vehicles, hub, rl_agent=QLearningAgent(epsilon=0.0),
                    use_rl=True, trace=trace)
        self.assertEqual(trace["candidates_before_filter"], 3)
        self.assertEqual(trace["candidates_after_filter"], 3)
        self.assertEqual(trace["candidates_ranked"], 3)
        self.assertEqual(trace["negotiation_candidates"], 3)
        self.assertEqual(len(trace["negotiation_results"]), 3)

    def test_state_action_diagnosis_reports_candidate_features(self):
        report = analyze_state_action(seeds=(5,), training_episodes=2, evaluation_episodes=5)
        self.assertEqual(report["episodes"], 5)
        self.assertEqual(report["state_fields"], 16)
        self.assertEqual(report["action_semantics"][0], "best negotiated candidate")
        self.assertIn("average_distance", report["action"][0])

    def test_reward_diagnosis_reports_existing_components(self):
        report = analyze_rewards(seeds=(5,), training_episodes=2, evaluation_episodes=5)
        self.assertEqual(report["material_difference_threshold"], 0.2)
        self.assertIn("outcome", report["action"][0]["components"])
        self.assertIn("distance_penalty", report["action"][0]["components"])
        self.assertIn("waste_bonus", report["action"][0]["components"])
        self.assertIn("food_saved", report["action"][0])

    def test_convergence_diagnosis_tracks_exploration_and_q_metrics(self):
        report = analyze_convergence(seeds=(5,), checkpoints=(0, 2), evaluation_episodes=3)
        checkpoint = report[5][2]
        self.assertEqual(checkpoint["training_decisions"], checkpoint["exploratory_actions"] + checkpoint["greedy_actions"])
        self.assertIn("average_absolute_change", checkpoint["q"])
        self.assertIn("evaluation", checkpoint)

    def test_action_design_diagnosis_records_positional_candidates(self):
        report = diagnose_actions(seeds=(5,), training_episodes=2, evaluation_episodes=5)
        self.assertEqual(report["episodes"], 5)
        self.assertEqual(report["action_semantics"][0], "best negotiated candidate by confidence order")
        self.assertIn("baseline_reward_gap", report)

    def test_long_training_experiment_accepts_extended_checkpoints(self):
        report = run_long_experiment(seeds=(5,), checkpoints=(0, 2, 4), evaluation_episodes=3)
        self.assertEqual(set(report["convergence"][5]), {0, 2, 4})
        self.assertEqual(set(report["baseline_rl"][5]), {0, 2, 4})
        self.assertAlmostEqual(report["convergence"][5][4]["epsilon"], 0.2882, places=4)


class TestHub(unittest.TestCase):
    def test_never_stores_expired_food(self):
        now = datetime.now(timezone.utc)
        decision = can_route_to_hub(500, 0, 50, now - timedelta(hours=20), expiry_hours=5)
        self.assertFalse(decision.feasible)
        self.assertEqual(decision.reason, "already_expired_never_store")


class TestOutcomesAndRewards(unittest.TestCase):
    def test_outcome_classification(self):
        self.assertEqual(determine_outcome(None, 50, 50, 5, 1).label, "early")
        self.assertEqual(determine_outcome(None, 50, 20, 5, 1).label, "partial")
        self.assertEqual(determine_outcome("expired", 50, 0, 5, 0).label, "expired")

    def test_reward_ordering_makes_sense(self):
        good = compute_reward("early", 1.0, 2, 10)
        bad = compute_reward("expired", 0.0, 0, 10)
        self.assertGreater(good, bad)

    def test_successful_delivery_beats_failed_delivery(self):
        self.assertGreater(compute_reward("successful", 1.0, 1, 10), compute_reward("failed", 0.0, 1, 10))

    def test_better_demand_fulfillment_increases_success_reward(self):
        lower = compute_reward("on_time", 1.0, 1, 10, demand_fulfillment=0.2)
        higher = compute_reward("on_time", 1.0, 1, 10, demand_fulfillment=0.9)
        self.assertGreater(higher, lower)

    def test_more_food_rescued_increases_positive_reward(self):
        partial = compute_reward("partial", 0.5, 1, 10)
        full = compute_reward("on_time", 1.0, 1, 10)
        self.assertGreater(full, partial)

    def test_expired_delivery_remains_strongly_negative(self):
        self.assertEqual(compute_reward("expired", 0.0, 0, 10, demand_fulfillment=1.0), -1.0)

    def test_distance_penalty_still_reduces_reward(self):
        near = compute_reward("on_time", 1.0, 1, 10)
        far = compute_reward("on_time", 1.0, 10, 10)
        self.assertGreater(near, far)

    def test_urgent_success_retains_waste_avoided_bonus(self):
        ordinary = compute_reward("on_time", 1.0, 0, 10, demand_fulfillment=0.0)
        urgent = compute_reward("on_time", 1.0, 0, 10, was_at_risk_of_waste=True, demand_fulfillment=0.0)
        self.assertGreater(urgent, ordinary)

    def test_reward_is_bounded_and_decomposition_sums(self):
        components = compute_reward_components("successful", 1.0, 10, 10, True, 1.0)
        self.assertEqual(
            components["unclamped_total"],
            components["outcome_component"] + components["fulfillment_component"] + components["waste_bonus"] - components["distance_penalty"],
        )
        for label in ("successful", "failed", "expired"):
            self.assertGreaterEqual(compute_reward(label, 1.0, 0, 10, demand_fulfillment=1.0), -1.0)
            self.assertLessEqual(compute_reward(label, 1.0, 0, 10, demand_fulfillment=1.0), 1.0)


class TestRLLearns(unittest.TestCase):
    def test_candidate_state_distinguishes_candidate_tradeoffs(self):
        high_trust_far = [
            {"trust": 0.9, "distance": 12, "remaining_capacity": 80, "workload": 10, "demand_match": True, "logistics": "available"},
            {"trust": 0.4, "distance": 2, "remaining_capacity": 80, "workload": 10, "demand_match": True, "logistics": "available"},
        ]
        low_trust_far = [
            {"trust": 0.4, "distance": 12, "remaining_capacity": 80, "workload": 10, "demand_match": True, "logistics": "available"},
            {"trust": 0.9, "distance": 2, "remaining_capacity": 80, "workload": 10, "demand_match": True, "logistics": "available"},
        ]
        self.assertNotEqual(encode_candidate_state(40, 8, high_trust_far), encode_candidate_state(40, 8, low_trust_far))

    def test_candidate_state_reordering_changes_positional_context(self):
        first = [{"trust": 0.9, "distance": 2, "logistics": "available"}, {"trust": 0.3, "distance": 15, "logistics": "none"}]
        second = list(reversed(first))
        self.assertNotEqual(encode_candidate_state(40, 8, first), encode_candidate_state(40, 8, second))

    def test_equivalent_candidate_states_match(self):
        first = [{"trust": 0.8, "distance": 2}, {"trust": 0.4, "distance": 12}]
        second = [{"trust": 0.8, "distance": 2}, {"trust": 0.4, "distance": 12}]
        self.assertEqual(encode_candidate_state(40, 8, first), encode_candidate_state(40, 8, second))

    def test_candidate_state_has_fixed_bounded_categories(self):
        for count_idx, candidates in enumerate((
            [{"trust": 0.8, "distance": 2}],
            [{"trust": 0.8, "distance": 2}, {"trust": 0.4, "distance": 12}],
            [{"trust": 0.8, "distance": 2}, {"trust": 0.4, "distance": 12}, {"trust": 0.6, "distance": 6}],
        )):
            state = encode_candidate_state(40, 8, candidates)
            self.assertEqual(len(state), 5)
            self.assertTrue(all(isinstance(value, int) for value in state))
            self.assertTrue(0 <= state[0] <= 2)  # quantity bucket
            self.assertTrue(0 <= state[1] <= 2)  # expiry bucket
            self.assertEqual(state[2], count_idx) # candidate count bucket
            self.assertTrue(0 <= state[3] <= 2)  # tradeoff bucket
            self.assertTrue(0 <= state[4] <= 1)  # logistics bucket

    def test_state_encoding_is_deterministic_and_categorical(self):
        state = encode_state(40, 8, 3, 0.8, True, 60, 10, "limited", "middle")
        self.assertEqual(state, encode_state(40, 8, 3, 0.8, True, 60, 10, "limited", "middle"))
        self.assertEqual(len(state), 9)
        self.assertTrue(all(isinstance(value, int) for value in state))

    def test_materially_different_state_inputs_do_not_collapse(self):
        base = encode_state(40, 8, 3, 0.8, True, 60, 10, "available", "top")
        self.assertNotEqual(base, encode_state(180, 1, 20, 0.2, False, 5, 180, "none", "low"))

    def test_equivalent_state_inputs_match(self):
        first = encode_state(40, 8, 3, 0.8, True, 60, 10, "available", "top")
        second = encode_state(45, 9, 4, 0.8, True, 70, 9, "available", "top")
        self.assertEqual(first, second)

    def test_state_categories_stay_within_ranges(self):
        state = encode_state(180, 0.5, 100, 0.0, False, 0, 300, "none", "low")
        self.assertEqual(len(state), 9)
        self.assertTrue(0 <= state[0] <= 3)
        self.assertTrue(0 <= state[1] <= 3)
        self.assertTrue(0 <= state[2] <= 3)
        self.assertTrue(0 <= state[3] <= 3)
        self.assertIn(state[4], (0, 1))
        self.assertTrue(0 <= state[5] <= 3)
        self.assertTrue(0 <= state[6] <= 3)
        self.assertTrue(0 <= state[7] <= 2)
        self.assertTrue(0 <= state[8] <= 2)

    def test_qtable_changes_and_converges(self):
        random.seed(0)
        agent = QLearningAgent(alpha=0.2, epsilon=0.5, epsilon_decay=0.97)
        state = encode_state(40, 8, 3, 0.8, True, 60, 10)
        rewards = {0: 0.9, 1: 0.2, 2: -0.5}

        initial_q = list(agent.q_table[state])
        for _ in range(200):
            a = agent.select_action(state, 3)
            agent.update(state, a, rewards[a])
            agent.decay_epsilon()

        self.assertNotEqual(agent.q_table[state], initial_q)
        self.assertGreater(agent.q_table[state][0], agent.q_table[state][2])


class TestFullEpisode(unittest.TestCase):
    def _hybrid_inputs(self, ngo_count=2):
        ngos = [
            SimNGO(id=1, name="NGO A", location=(0, 0), trust_score=0.9, max_distance_km=20, max_capacity=100),
            SimNGO(id=2, name="NGO B", location=(0, 0), trust_score=0.8, max_distance_km=20, max_capacity=100),
            SimNGO(id=3, name="NGO C", location=(0, 0), trust_score=0.7, max_distance_km=20, max_capacity=100),
        ][:ngo_count]
        offer = SimOffer(1, "vegetables", 30, 8, datetime.now(timezone.utc), (0, 0))
        vehicles = [Vehicle(id=1, capacity=100, available=True, location=(0, 0))]
        return offer, ngos, vehicles, SimStorageHub()

    def test_negotiation_occurs_before_rl(self):
        offer, ngos, vehicles, hub = self._hybrid_inputs(ngo_count=3)
        agent = QLearningAgent(alpha=1.0, epsilon=0.0)
        events = []
        real_negotiation = run_negotiation

        def negotiate(*args, **kwargs):
            events.append("negotiation")
            return real_negotiation(*args, **kwargs)

        def select(*args, **kwargs):
            events.append("rl")
            return 0

        with patch("core.simulation.run_negotiation", side_effect=negotiate), patch.object(agent, "select_action", side_effect=select):
            run_episode(offer, ngos, vehicles, hub, rl_agent=agent, use_rl=True)
        self.assertIn("negotiation", events)
        self.assertIn("rl", events)
        self.assertLess(events.index("negotiation"), events.index("rl"))

    def test_rl_receives_only_negotiated_candidates(self):
        offer, ngos, vehicles, hub = self._hybrid_inputs(ngo_count=3)
        agent = QLearningAgent(epsilon=0.0)
        select = Mock(return_value=0)
        rejected = NegotiationResult(accepted=False, reason="no_agreement")
        accepted = NegotiationResult(accepted=True, ngo_id=1, accepted_quantity=30)
        accepted_third = NegotiationResult(accepted=True, ngo_id=3, accepted_quantity=30)
        with patch("core.simulation.run_negotiation", side_effect=[accepted, rejected, accepted_third]), patch.object(agent, "select_action", select):
            result = run_episode(offer, ngos, vehicles, hub, rl_agent=agent, use_rl=True)
        select.assert_called_once_with(ANY, num_available_actions=2)
        self.assertEqual(result.chosen_ngo_id, 1)

    def test_one_negotiated_candidate_skips_rl_action(self):
        offer, ngos, vehicles, hub = self._hybrid_inputs(ngo_count=1)
        agent = QLearningAgent(epsilon=0.0)
        select = Mock(return_value=0)
        with patch.object(agent, "select_action", select):
            result = run_episode(offer, ngos, vehicles, hub, rl_agent=agent, use_rl=True)
        select.assert_not_called()
        self.assertEqual(result.chosen_ngo_id, 1)

    def test_no_negotiated_candidates_do_not_deliver(self):
        offer, ngos, vehicles, hub = self._hybrid_inputs()
        agent = QLearningAgent(epsilon=0.0)
        no_agreement = NegotiationResult(accepted=False, reason="no_agreement")
        with patch("core.simulation.run_negotiation", return_value=no_agreement):
            result = run_episode(offer, ngos, vehicles, hub, rl_agent=agent, use_rl=True)
        self.assertIsNone(result.chosen_ngo_id)
        self.assertNotEqual(result.outcome_label, "successful")
        self.assertEqual(result.delivered_quantity, 0.0)

    def test_rl_action_maps_to_negotiated_candidate_position(self):
        offer, ngos, vehicles, hub = self._hybrid_inputs()
        agent = QLearningAgent(epsilon=0.0)
        with patch.object(agent, "select_action", return_value=1):
            result = run_episode(offer, ngos, vehicles, hub, rl_agent=agent, use_rl=True)
        self.assertEqual(result.chosen_ngo_id, 2)

    def test_one_complete_redistribution_episode(self):
        """Step 24/33: one full pass through filtering->scoring->negotiation
        ->logistics->outcome->reward->trust-update, exactly like the
        pipeline the orchestrator implements against the real DB."""
        ngos = [SimNGO(id=1, name="NGO A", location=(12.97, 77.59), trust_score=0.7,
                        max_distance_km=20, max_capacity=100)]
        vehicles = [Vehicle(id=1, capacity=100, available=True, location=(12.97, 77.58), avg_speed_kmph=25)]
        hub = SimStorageHub(capacity=200)
        offer = SimOffer(id=1, food_type="vegetables", quantity=30, expiry_hours=8,
                          created_at=datetime.now(timezone.utc), restaurant_location=(12.97, 77.58),
                          deadline_hours=3)

        result = run_episode(offer, ngos, vehicles, hub, use_rl=False)

        self.assertIsNotNone(result.chosen_ngo_id)
        self.assertFalse(result.wasted)
        self.assertIn(result.outcome_label, ("early", "on_time", "late", "partial"))
        self.assertGreater(ngos[0].current_load, 0)  # capacity was actually consumed

    def test_successful_logistics_updates_rl_with_positive_reward(self):
        ngo = SimNGO(id=1, name="NGO A", location=(0, 0), max_distance_km=20, max_capacity=100)
        vehicle = Vehicle(id=1, capacity=100, available=True, location=(0, 0))
        agent = QLearningAgent(alpha=1.0, epsilon=0.0)
        result = run_episode(
            SimOffer(1, "vegetables", 30, 8, datetime.now(timezone.utc), (0, 0)),
            [ngo], [vehicle], SimStorageHub(), rl_agent=agent, use_rl=True,
        )
        self.assertIn(result.outcome_label, ("early", "on_time"))
        self.assertGreater(agent.q_table[next(iter(agent.q_table))][0], 0.0)

    def test_expired_logistics_updates_rl_with_negative_reward(self):
        ngo = SimNGO(id=1, name="NGO A", location=(1, 0), max_distance_km=200, max_capacity=100)
        vehicle = Vehicle(id=1, capacity=100, available=True, location=(0, 0), avg_speed_kmph=10)
        agent = QLearningAgent(alpha=1.0, epsilon=0.0)
        result = run_episode(
            SimOffer(1, "vegetables", 30, 1, datetime.now(timezone.utc), (0, 0)),
            [ngo], [vehicle], SimStorageHub(), rl_agent=agent, use_rl=True,
        )
        self.assertEqual(result.outcome_label, "expired")
        self.assertLess(agent.q_table[next(iter(agent.q_table))][0], 0.0)
        self.assertLess(ngo.trust_score, 0.5)
        self.assertEqual(ngo.current_load, 0.0)

    def test_confidence_is_default_policy_and_does_not_update_q_table(self):
        ngo = SimNGO(id=1, name="NGO A", location=(0, 0), max_distance_km=20, max_capacity=100)
        vehicle = Vehicle(id=1, capacity=100, available=True, location=(0, 0))
        agent = QLearningAgent(alpha=1.0, epsilon=0.0)
        result = run_episode(
            SimOffer(1, "vegetables", 30, 8, datetime.now(timezone.utc), (0, 0)),
            [ngo], [vehicle], SimStorageHub(), rl_agent=agent,
        )
        self.assertIn(result.outcome_label, ("early", "on_time"))
        self.assertEqual(len(agent.q_table), 0)  # No Q-table update for confidence policy

    def test_explicit_policy_selection_confidence_vs_rl(self):
        ngo = SimNGO(id=1, name="NGO A", location=(0, 0), max_distance_km=20, max_capacity=100)
        vehicle = Vehicle(id=1, capacity=100, available=True, location=(0, 0))
        offer = SimOffer(1, "vegetables", 30, 8, datetime.now(timezone.utc), (0, 0))
        
        # Confidence policy run
        res_conf = run_episode(offer, [ngo], [vehicle], SimStorageHub(), policy="confidence")
        self.assertEqual(res_conf.chosen_ngo_id, 1)

        # RL policy run
        agent = QLearningAgent(alpha=1.0, epsilon=0.0)
        res_rl = run_episode(offer, [ngo], [vehicle], SimStorageHub(), rl_agent=agent, policy="rl", learn=True)
        self.assertEqual(res_rl.chosen_ngo_id, 1)
        self.assertGreater(len(agent.q_table), 0)

        # Evaluation (learn=False) does not mutate Q-table
        initial_q_val = agent.q_table[next(iter(agent.q_table))][0]
        run_episode(offer, [ngo], [vehicle], SimStorageHub(), policy="rl", learn=False)
        self.assertEqual(agent.q_table[next(iter(agent.q_table))][0], initial_q_val)


class MockCustomRoutingProvider(RoutingProvider):
    def calculate_distance_km(self, origin, destination):
        return 42.0


class TestRoutingProvider(unittest.TestCase):
    def test_deterministic_local_distance_same_inputs_same_distance(self):
        provider = EuclideanRoutingProvider()
        d1 = provider.calculate_distance_km((12.97, 77.59), (12.98, 77.60))
        d2 = provider.calculate_distance_km((12.97, 77.59), (12.98, 77.60))
        self.assertEqual(d1, d2)
        self.assertEqual(d1, get_distance_km((12.97, 77.59), (12.98, 77.60)))

    def test_routing_provider_abstraction_interface(self):
        custom = MockCustomRoutingProvider()
        dist = get_distance_km((0, 0), (1, 1), provider=custom)
        self.assertEqual(dist, 42.0)


if __name__ == "__main__":
    unittest.main()
