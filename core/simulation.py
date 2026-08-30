"""
Shared simulation environment (Step 25).

This REPLACES the old core/simulation.py, which duplicated its own trust
and matching logic and was never imported by anything (confirmed during
Step 1). This version is pure Python (no SQLAlchemy/DB dependency, so it's
runnable and testable without a live server) and reuses the exact same
decision modules the real backend uses:

    core.filtering-equivalent feasibility check (reimplemented here without
    DB models, but the SAME rules: food type, capacity, distance)
    -> core.matching.calculate_confidence
    -> core.negotiation.run_negotiation
    -> (optional) core.rl.QLearningAgent for final selection among top-3
    -> core.logistics.assign_vehicle
    -> core.outcomes.determine_outcome
    -> core.trust.apply_trust_event (adapted for plain objects, not ORM)
    -> core.rewards.compute_reward
    -> core.rl update

Used by scripts/baseline_comparison.py (Step 26) and tests/test_e2e.py
(Step 33). NOT wired into the live FastAPI app -- the app has its own real
database. This is the standalone environment for training/evaluating the
RL agent and for repeatable, dependency-free testing of the whole pipeline.
"""

import random
import math
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import List, Optional

from core.filtering import food_type_compatible, has_remaining_capacity, is_within_distance
from core.matching import calculate_confidence
from core.expiry import remaining_shelf_life_hours, urgency_score, is_expired
from core.negotiation import Candidate as NegCandidate, run_negotiation
from core.logistics import Vehicle, assign_vehicle, simulate_delivery
from core.hub import can_route_to_hub, receive_into_hub
from core.outcomes import determine_outcome, OUTCOME_TO_TRUST_EVENT
from core.rewards import compute_reward
from core.rl import QLearningAgent, encode_candidate_state, encode_state
from core.trust import compute_new_trust
from core.routing import RoutingProvider, EuclideanRoutingProvider, get_distance_km, DEFAULT_ROUTING_PROVIDER


def euclidean_km(a, b) -> float:
    return get_distance_km(a, b)


@dataclass
class SimNGO:
    id: int
    name: str
    location: tuple
    trust_score: float = 0.5
    max_distance_km: float = 15.0
    max_capacity: float = 200.0
    current_load: float = 0.0
    requested_food_types: str = "all"
    demand: float = 0.0

    def remaining_capacity(self):
        return max(0.0, self.max_capacity - self.current_load)


@dataclass
class SimOffer:
    id: int
    food_type: str
    quantity: float
    expiry_hours: float
    created_at: object  # datetime
    restaurant_location: tuple
    deadline_hours: float = 4.0


@dataclass
class SimStorageHub:
    capacity: float = 500.0
    current_stock: float = 0.0


@dataclass
class SimulationScenario:
    offer: SimOffer
    ngos: List[SimNGO]
    vehicles: List[Vehicle]
    hub: SimStorageHub
    mode: str = "unknown"


class ScenarioGenerator:
    """Create bounded, reproducible simulation environments.

    Scenario modes rotate through ordinary, near-expiry, oversized, and
    vehicle-constrained cases so training sees both successful and failed
    logistics without changing the decision pipeline.
    """

    FOOD_TYPES = ("vegetables", "cooked meals", "bakery", "dairy", "fruits")
    CENTER = (12.97, 77.59)
    LOCATION_OFFSET = 0.08
    QUANTITY_RANGE = (5.0, 180.0)
    EXPIRY_RANGE = (0.5, 24.0)
    TRUST_RANGE = (0.25, 0.95)
    NGO_CAPACITY_RANGE = (40.0, 220.0)
    NGO_DEMAND_RANGE = (10.0, 180.0)
    NGO_DISTANCE_RANGE = (8.0, 30.0)
    VEHICLE_CAPACITY_RANGE = (1.0, 220.0)
    VEHICLE_SPEED_RANGE = (18.0, 45.0)
    VEHICLE_RELIABILITY_RANGE = (0.55, 0.98)
    NORMAL_MODES = ("ordinary", "multi_ngo")
    TRADEOFF_MODES = ("trust_distance", "capacity_distance", "demand_trust", "urgency_distance", "multi_objective")
    EDGE_MODES = ("near_expiry", "oversized", "low_capacity", "unavailable", "no_feasible_ngo")

    def __init__(self, seed: Optional[int] = None):
        self.rng = random.Random(seed)

    def _location(self, origin=None, offset=None):
        base = origin or self.CENTER
        radius = self.LOCATION_OFFSET if offset is None else offset
        return (
            round(base[0] + self.rng.uniform(-radius, radius), 5),
            round(base[1] + self.rng.uniform(-radius, radius), 5),
        )

    def _location_at_km(self, origin, distance_km):
        return (round(origin[0] + distance_km / 111.0, 5), round(origin[1], 5))

    def generate(self, offer_id: int) -> SimulationScenario:
        mode_roll = self.rng.random()
        if mode_roll < 0.55:
            mode = self.rng.choice(self.NORMAL_MODES)
        elif mode_roll < 0.90:
            mode = self.rng.choice(self.TRADEOFF_MODES)
        else:
            mode = self.rng.choice(self.EDGE_MODES)
        restaurant_location = self._location()
        quantity = self.rng.uniform(*self.QUANTITY_RANGE)
        expiry_hours = self.rng.uniform(2.0, self.EXPIRY_RANGE[1])
        food_type = self.rng.choice(self.FOOD_TYPES)
        if mode == "near_expiry":
            expiry_hours = self.rng.uniform(0.5, 2.0)
        elif mode == "oversized":
            quantity = self.rng.uniform(120.0, self.QUANTITY_RANGE[1])
        elif mode == "urgency_distance":
            expiry_hours = 1.2

        ngos = []
        for ngo_id in range(1, 4):
            if mode == "no_feasible_ngo":
                location = self._location(restaurant_location, self.LOCATION_OFFSET)
            elif mode == "trust_distance":
                distance_km = (5.0, 1.0, 3.0)[ngo_id - 1]
                location = self._location_at_km(restaurant_location, distance_km)
            elif mode == "capacity_distance":
                distance_km = (5.0, 1.0, 3.0)[ngo_id - 1]
                location = self._location_at_km(restaurant_location, distance_km)
            elif mode == "demand_trust":
                location = self._location_at_km(restaurant_location, (2.0, 3.0, 4.0)[ngo_id - 1])
            elif mode == "urgency_distance":
                location = self._location_at_km(restaurant_location, (20.0, 1.0, 5.0)[ngo_id - 1])
            elif mode == "multi_objective":
                location = self._location_at_km(restaurant_location, (5.0, 1.0, 3.0)[ngo_id - 1])
            elif ngo_id == 1:
                location = self._location(restaurant_location, 0.015)
            elif self.rng.random() < 0.75:
                location = self._location(restaurant_location, 0.04)
            else:
                location = self._location()

            capacity_target = quantity * self.rng.uniform(0.9, 2.0)
            if mode == "capacity_distance":
                capacity_target = (quantity * 2.0, quantity * 1.1, quantity * 1.5)[ngo_id - 1]
            max_capacity = max(self.NGO_CAPACITY_RANGE[0], min(self.NGO_CAPACITY_RANGE[1], capacity_target))
            if mode == "no_feasible_ngo":
                requested_food_types = "nonmatching"
            elif mode in self.TRADEOFF_MODES:
                requested_food_types = food_type
            elif ngo_id == 1 or self.rng.random() < 0.55:
                requested_food_types = "all"
            elif self.rng.random() < 0.7:
                requested_food_types = food_type
            else:
                other_types = [item for item in self.FOOD_TYPES if item != food_type]
                requested_food_types = self.rng.choice(other_types)
            trust_score = self.rng.uniform(*self.TRUST_RANGE)
            distance_limit = round(self.rng.uniform(*self.NGO_DISTANCE_RANGE), 2)
            if mode in ("trust_distance", "capacity_distance", "multi_objective"):
                distance_limit = 15.0
            elif mode == "urgency_distance":
                distance_limit = (30.0, 5.0, 10.0)[ngo_id - 1]
            demand = quantity * self.rng.uniform(0.6, 1.8)
            if mode == "trust_distance":
                trust_score = (0.9, 0.55, 0.7)[ngo_id - 1]
            elif mode == "capacity_distance":
                trust_score = (0.85, 0.65, 0.7)[ngo_id - 1]
            elif mode == "demand_trust":
                trust_score = (0.9, 0.62, 0.7)[ngo_id - 1]
                demand = (quantity * 0.4, quantity * 1.8, quantity)[ngo_id - 1]
            elif mode == "urgency_distance":
                trust_score = (0.95, 0.3, 0.55)[ngo_id - 1]
            elif mode == "multi_objective":
                trust_score = (0.9, 0.7, 0.55)[ngo_id - 1]
                demand = (quantity * 0.8, quantity * 1.2, quantity * 1.8)[ngo_id - 1]
            ngos.append(SimNGO(
                id=ngo_id,
                name=f"NGO {ngo_id}",
                location=location,
                trust_score=round(max(self.TRUST_RANGE[0], min(self.TRUST_RANGE[1], trust_score)), 4),
                max_distance_km=distance_limit,
                max_capacity=round(max_capacity, 2),
                current_load=round(self.rng.uniform(0.0, max_capacity * 0.2), 2),
                requested_food_types=requested_food_types,
                demand=round(max(10.0, min(180.0, demand)), 2),
            ))

        vehicles = []
        if mode in self.TRADEOFF_MODES:
            vehicles.append(Vehicle(
                id=1, capacity=round(max(quantity * 1.2, 25.0), 2), available=True,
                location=restaurant_location, reliability_score=0.9,
                avg_speed_kmph=30.0, current_load=0.0,
            ))
        for vehicle_id in range(1, 4):
            if mode in self.TRADEOFF_MODES and vehicle_id == 1:
                continue
            capacity = self.rng.uniform(*self.VEHICLE_CAPACITY_RANGE)
            if mode == "low_capacity":
                capacity = self.rng.uniform(1.0, max(1.0, min(40.0, quantity * 0.6)))
            vehicles.append(Vehicle(
                id=vehicle_id,
                capacity=round(capacity, 2),
                available=(False if mode == "unavailable" else self.rng.random() >= 0.15),
                location=self._location(),
                reliability_score=round(self.rng.uniform(*self.VEHICLE_RELIABILITY_RANGE), 4),
                avg_speed_kmph=round(self.rng.uniform(*self.VEHICLE_SPEED_RANGE), 2),
                current_load=round(self.rng.uniform(0.0, capacity * 0.25), 2),
            ))

        return SimulationScenario(
            offer=SimOffer(
                id=offer_id,
                food_type=food_type,
                quantity=round(quantity, 2),
                expiry_hours=round(expiry_hours, 2),
                created_at=datetime.now(timezone.utc),
                restaurant_location=restaurant_location,
                deadline_hours=round(self.rng.uniform(1.0, 8.0), 2),
            ),
            ngos=ngos,
            vehicles=vehicles,
            hub=SimStorageHub(
                capacity=round(self.rng.uniform(300.0, 700.0), 2),
                current_stock=round(self.rng.uniform(0.0, 150.0), 2),
            ),
            mode=mode,
        )


@dataclass
class EpisodeResult:
    offer_id: int
    outcome_label: str
    reward: float
    chosen_ngo_id: Optional[int]
    routed_to_hub: bool = False
    wasted: bool = False
    delivered_quantity: float = 0.0
    delivery_time_hours: Optional[float] = None
    negotiation_success: bool = False


def _logistics_category(vehicles, pickup_location, dropoff_location, quantity,
                        deadline_hours, remaining_hours):
    assignment = assign_vehicle(
        vehicles, pickup_location, dropoff_location, quantity,
        min(deadline_hours, remaining_hours), euclidean_km,
    )
    if assignment.vehicle_id is None:
        return "none"
    return "available" if assignment.meets_deadline else "limited"


def run_episode(
    offer: SimOffer,
    ngos: List[SimNGO],
    vehicles: List[Vehicle],
    hub: SimStorageHub,
    rl_agent: Optional[QLearningAgent] = None,
    use_rl: Optional[bool] = None,
    policy: str = "confidence",
    learn: bool = True,
    trace: Optional[dict] = None,
    stochastic_logistics: bool = False,
    seed: Optional[int] = None,
) -> EpisodeResult:
    """
    Runs the full pipeline for one offer:
    filter -> score -> negotiate (or RL-select among top3) -> logistics
    -> outcome -> reward -> (if RL policy) Q-update -> trust update.

    Confidence-ranked selection (`policy="confidence"`) is the primary default policy.
    The Step 27 audit found that confidence ranking is counterfactually optimal in
    99.41% of multi-candidate decisions and the theoretical oracle improvement is
    only +0.000193 reward. `policy="rl"` remains available as an optional experimental
    policy.
    """
    if use_rl is True:
        policy = "rl"
    elif use_rl is False and policy == "confidence":
        policy = "confidence"
    if is_expired(offer.created_at, offer.expiry_hours):
        if trace is not None:
            trace.update({
                "candidates_before_filter": len(ngos),
                "candidates_after_filter": 0,
                "candidates_ranked": 0,
                "filter_rejections": [],
                "negotiation_candidates": 0,
                "negotiation_results": [],
            })
        return EpisodeResult(offer.id, "expired", -1.0, None, wasted=True)

    # --- feasibility filtering (same rules as core/filtering.py) ---
    feasible = []
    filter_rejections = []
    for ngo in ngos:
        if not food_type_compatible(ngo, offer.food_type):
            filter_rejections.append("incompatible food")
            continue
        if not has_remaining_capacity(ngo, offer.quantity):
            filter_rejections.append("insufficient capacity")
            continue
        distance = euclidean_km(offer.restaurant_location, ngo.location)
        if not is_within_distance(distance, ngo.max_distance_km):
            filter_rejections.append("distance constraint")
            continue
        feasible.append((ngo, distance))

    if trace is not None:
        trace.update({
            "candidates_before_filter": len(ngos),
            "candidates_after_filter": len(feasible),
            "filter_rejections": filter_rejections,
        })

    if not feasible:
        if trace is not None:
            trace.update({
                "candidates_ranked": 0,
                "negotiation_candidates": 0,
                "negotiation_results": [],
            })
        remaining = remaining_shelf_life_hours(offer.created_at, offer.expiry_hours)
        decision = can_route_to_hub(hub.capacity, hub.current_stock, offer.quantity, offer.created_at, offer.expiry_hours)
        if decision.feasible:
            hub.current_stock = receive_into_hub(hub.current_stock, offer.quantity)
            return EpisodeResult(offer.id, "successful", 0.1, None, routed_to_hub=True,
                                delivered_quantity=offer.quantity)
        return EpisodeResult(offer.id, "wasted", -1.0, None, wasted=True)

    # --- confidence scoring ---
    scored = []
    for ngo, distance in feasible:
        confidence = calculate_confidence(distance, ngo.max_distance_km, ngo.trust_score, offer.quantity)
        scored.append((ngo, distance, confidence))
    scored.sort(key=lambda t: t[2], reverse=True)
    top3 = scored[:3]
    if trace is not None:
        trace["candidates_ranked"] = len(scored)
        trace["negotiation_candidates"] = len(top3)

    remaining_hours = remaining_shelf_life_hours(offer.created_at, offer.expiry_hours)
    chosen_ngo = None
    chosen_distance = None
    chosen_quantity = 0.0

    neg_candidates = [
        NegCandidate(ngo_id=ngo.id, confidence=conf, capacity_remaining=ngo.remaining_capacity(),
                     trust=ngo.trust_score, distance_km=dist, workload=ngo.current_load)
        for ngo, dist, conf in top3
    ]

    if policy == "rl" and rl_agent is not None:
        # Negotiate first; RL chooses only among accepted candidates.
        negotiated = []
        if trace is not None:
            trace["negotiation_results"] = []
        for candidate, scored_candidate in zip(neg_candidates, top3):
            negotiation = run_negotiation(offer.quantity, [candidate], remaining_hours)
            if trace is not None:
                trace["negotiation_results"].append({
                    "ngo_id": candidate.ngo_id,
                    "accepted": negotiation.accepted,
                    "reason": "accepted" if negotiation.accepted else negotiation.reason,
                })
            if negotiation.accepted:
                negotiated.append((scored_candidate, negotiation.accepted_quantity))
        if trace is not None:
            trace["negotiated_candidates"] = len(negotiated)
            trace["rl_candidates"] = len(negotiated)
            trace["rl_action"] = None
            trace["negotiated_details"] = [
                {
                    "ngo_id": item[0][0].id,
                    "name": item[0][0].name,
                    "confidence": item[0][2],
                    "distance": item[0][1],
                    "quantity": item[1],
                    "trust": item[0][0].trust_score,
                    "quantity_compatibility": item[1] / offer.quantity if offer.quantity else 0.0,
                    "remaining_capacity": item[0][0].remaining_capacity(),
                    "workload": item[0][0].current_load,
                    "demand_match": True,
                    "demand": item[0][0].demand,
                    "max_distance": item[0][0].max_distance_km,
                    "logistics": _logistics_category(
                        vehicles, offer.restaurant_location, item[0][0].location,
                        offer.quantity, offer.deadline_hours, remaining_hours,
                    ),
                    "negotiation_rank": ("top", "middle", "low")[min(index, 2)],
                }
                for index, item in enumerate(negotiated)
            ]

        if len(negotiated) == 1:
            (chosen_ngo, chosen_distance, _), chosen_quantity = negotiated[0]
            action = 0
            negotiation_rank = "top"
        elif negotiated:
            state = encode_candidate_state(offer.quantity, remaining_hours, trace["negotiated_details"] if trace is not None else [
                {"trust": item[0][0].trust_score, "distance": item[0][1],
                 "remaining_capacity": item[0][0].remaining_capacity(),
                 "workload": item[0][0].current_load, "demand_match": True,
                 "logistics": _logistics_category(
                     vehicles, offer.restaurant_location, item[0][0].location,
                     offer.quantity, offer.deadline_hours, remaining_hours,
                 )}
                for item in negotiated
            ])
            action = rl_agent.select_action(state, num_available_actions=len(negotiated))
            if trace is not None:
                trace["rl_action"] = action
                trace["selection_state"] = state
            (chosen_ngo, chosen_distance, _), chosen_quantity = negotiated[action]
            negotiation_rank = ("top", "middle", "low")[min(action, 2)]
        else:
            negotiation_rank = "low"

        if not negotiated:
            return EpisodeResult(offer.id, "wasted", -1.0, None, wasted=True)

        if chosen_ngo is not None:
            if len(negotiated) == 1:
                state = encode_candidate_state(offer.quantity, remaining_hours, [{
                    "trust": chosen_ngo.trust_score,
                    "distance": chosen_distance,
                    "remaining_capacity": chosen_ngo.remaining_capacity(),
                    "workload": chosen_ngo.current_load,
                    "demand_match": True,
                    "logistics": _logistics_category(
                        vehicles, offer.restaurant_location, chosen_ngo.location,
                        offer.quantity, offer.deadline_hours, remaining_hours,
                    ),
                }])
            if trace is not None:
                trace["update_state"] = state
    else:
        result = run_negotiation(offer.quantity, neg_candidates, remaining_hours)
        if trace is not None:
            trace["negotiated_candidates"] = 1 if result.accepted else 0
            trace["rl_candidates"] = 0
            trace["rl_action"] = None
            trace["negotiated_details"] = (
                [{"ngo_id": result.ngo_id, "distance": chosen_distance, "quantity": result.accepted_quantity}]
                if result.accepted else []
            )
            trace["negotiation_results"] = [{
                "ngo_id": candidate.ngo_id,
                "accepted": result.accepted and candidate.ngo_id == result.ngo_id,
                "reason": "accepted" if result.accepted and candidate.ngo_id == result.ngo_id else result.reason,
            } for candidate in neg_candidates]
        if result.accepted:
            chosen_ngo = next(n for n, _ in feasible if n.id == result.ngo_id)
            chosen_distance = next(d for n, d in feasible if n.id == result.ngo_id)
            chosen_quantity = result.accepted_quantity

    if chosen_ngo is None:
        decision = can_route_to_hub(hub.capacity, hub.current_stock, offer.quantity, offer.created_at, offer.expiry_hours)
        if decision.feasible:
            hub.current_stock = receive_into_hub(hub.current_stock, offer.quantity)
            return EpisodeResult(offer.id, "successful", 0.1, None, routed_to_hub=True,
                                delivered_quantity=offer.quantity)
        return EpisodeResult(offer.id, "wasted", -1.0, None, wasted=True)

    # --- logistics ---
    logistics = simulate_delivery(
        vehicles, offer.restaurant_location, chosen_ngo.location,
        chosen_quantity, offer.deadline_hours, remaining_hours, euclidean_km,
        stochastic=stochastic_logistics, seed=seed,
    )
    actual_hours = logistics.total_hours if logistics.total_hours is not None else offer.deadline_hours * 2

    # --- outcome + reward ---
    outcome = determine_outcome(
        terminal_status=logistics.outcome if logistics.outcome == "expired" else (
            "failed" if logistics.outcome == "failed" else None
        ),
        promised_quantity=offer.quantity,
        delivered_quantity=chosen_quantity,
        deadline_hours=offer.deadline_hours,
        actual_hours_taken=actual_hours,
    )
    delivered = logistics.outcome == "delivered"
    urgency = urgency_score(remaining_hours)
    reward = compute_reward(
        outcome.label, outcome.quantity_ratio, chosen_distance, chosen_ngo.max_distance_km,
        was_at_risk_of_waste=urgency > 0.6,
        demand_fulfillment=(
            min(chosen_quantity, chosen_ngo.demand) / chosen_ngo.demand
            if chosen_ngo.demand > 0 and delivered else 0.0
        ),
    )

    # --- persist effects back onto the sim state ---
    if delivered:
        chosen_ngo.current_load += chosen_quantity
    trust_event = OUTCOME_TO_TRUST_EVENT[outcome.label]
    chosen_ngo.trust_score = compute_new_trust(chosen_ngo.trust_score, trust_event)

    if policy == "rl" and rl_agent is not None and learn:
        rl_agent.update(state, action, reward, next_state=None)

    return EpisodeResult(
        offer.id, outcome.label, reward, chosen_ngo.id,
        delivered_quantity=chosen_quantity if delivered else 0.0,
        delivery_time_hours=logistics.total_hours if delivered else None,
        negotiation_success=chosen_ngo is not None,
    )
