import random
from dataclasses import dataclass
from typing import Optional, List, Callable, Tuple


@dataclass
class Vehicle:
    id: int
    capacity: float
    available: bool
    location: Tuple[float, float]
    reliability_score: float = 0.8  # historical on-time rate, 0-1
    avg_speed_kmph: float = 30.0
    current_load: float = 0.0


@dataclass
class LogisticsAssignment:
    vehicle_id: Optional[int]
    eta_hours: Optional[float]
    meets_deadline: bool
    reason: str


@dataclass
class LogisticsSimulation:
    assignment: LogisticsAssignment
    stages: Tuple[str, ...]
    pickup_hours: Optional[float] = None
    transit_hours: Optional[float] = None
    total_hours: Optional[float] = None
    outcome: str = "failed"
    deterministic_eta: Optional[float] = None
    traffic_multiplier: Optional[float] = None
    reliability_delay: Optional[float] = None
    realized_transit_time: Optional[float] = None
    caused_expiry: bool = False


def _eta_hours(distance_km: float, vehicle: Vehicle) -> float:
    if vehicle.avg_speed_kmph <= 0:
        return float("inf")
    return round(distance_km / vehicle.avg_speed_kmph, 2)


def assign_vehicle(
    vehicles: List[Vehicle],
    pickup_location: Tuple[float, float],
    dropoff_location: Tuple[float, float],
    quantity: float,
    deadline_hours: float,
    distance_fn: Callable[[Tuple[float, float], Tuple[float, float]], float],
) -> LogisticsAssignment:
    """
    Picks the best feasible vehicle: available, enough capacity, and
    (preferably) able to reach the destination before `deadline_hours`,
    ranked by ETA then reliability. Falls back to the fastest vehicle
    overall if none can beat the deadline, flagging that in the result.
    """
    available = [v for v in vehicles if v.available]
    feasible = [
        v for v in vehicles
        if v.available and v.capacity - v.current_load >= quantity
    ]
    if not feasible:
        reason = "no_available_vehicle" if not available else "no_feasible_vehicle"
        return LogisticsAssignment(vehicle_id=None, eta_hours=None, meets_deadline=False, reason=reason)

    pickup_leg = distance_fn(pickup_location, dropoff_location)

    scored = []
    for v in feasible:
        to_pickup = distance_fn(v.location, pickup_location)
        eta = _eta_hours(to_pickup, v) + _eta_hours(pickup_leg, v)
        scored.append((v, eta))

    on_time = [(v, eta) for v, eta in scored if eta <= deadline_hours]
    pool = on_time if on_time else scored
    reason = "assigned_on_time" if on_time else "assigned_best_effort_late"

    # Best = lowest ETA, tie-broken by higher reliability
    best_vehicle, best_eta = min(
        pool,
        key=lambda pair: (pair[1], pair[0].current_load, -pair[0].reliability_score),
    )

    return LogisticsAssignment(
        vehicle_id=best_vehicle.id,
        eta_hours=best_eta,
        meets_deadline=best_eta <= deadline_hours,
        reason=reason,
    )


def simulate_delivery(
    vehicles: List[Vehicle],
    pickup_location: Tuple[float, float],
    dropoff_location: Tuple[float, float],
    quantity: float,
    deadline_hours: float,
    expiry_hours: float,
    distance_fn: Callable[[Tuple[float, float], Tuple[float, float]], float],
    stochastic: bool = False,
    rng: Optional[random.Random] = None,
    seed: Optional[int] = None,
) -> LogisticsSimulation:
    """Simulate pickup, transit, arrival, and delivery using ``assign_vehicle``.

    Supports optional controlled stochastic travel-time noise and reliability-based delay
    when ``stochastic=True``. By default (``stochastic=False``), execution is 100%
    deterministic for backward compatibility.
    """
    assignment = assign_vehicle(
        vehicles, pickup_location, dropoff_location, quantity,
        min(deadline_hours, expiry_hours), distance_fn,
    )
    if assignment.vehicle_id is None:
        return LogisticsSimulation(assignment, ("selection_failed",), outcome="failed")

    vehicle = next(v for v in vehicles if v.id == assignment.vehicle_id)
    pickup_hours = _eta_hours(distance_fn(vehicle.location, pickup_location), vehicle)
    transit_hours = _eta_hours(distance_fn(pickup_location, dropoff_location), vehicle)
    deterministic_eta = round(pickup_hours + transit_hours, 2)

    if stochastic:
        local_rng = rng if rng is not None else random.Random(seed)
        traffic_mult = round(local_rng.uniform(0.75, 1.25), 4)

        # Vehicle reliability delay risk: lower reliability -> higher risk of delay
        rel_score = max(0.0, min(1.0, vehicle.reliability_score))
        if local_rng.random() > rel_score:
            rel_delay = round(1.0 + local_rng.uniform(0.0, 0.30) * (1.0 - rel_score), 4)
        else:
            rel_delay = 1.0

        realized_time = (pickup_hours + transit_hours) * traffic_mult * rel_delay
        total_hours = round(max(0.01, realized_time), 2)
        caused_expiry = (total_hours > expiry_hours and deterministic_eta <= expiry_hours)
    else:
        traffic_mult = 1.0
        rel_delay = 1.0
        total_hours = deterministic_eta
        caused_expiry = False

    if total_hours > expiry_hours:
        return LogisticsSimulation(
            assignment,
            ("vehicle_selected", "pickup", "transit", "expiry_reached"),
            pickup_hours,
            transit_hours,
            total_hours,
            outcome="expired",
            deterministic_eta=deterministic_eta,
            traffic_multiplier=traffic_mult,
            reliability_delay=rel_delay,
            realized_transit_time=total_hours,
            caused_expiry=caused_expiry,
        )

    vehicle.available = False
    vehicle.current_load += quantity
    try:
        stages = ("vehicle_selected", "pickup", "transit", "arrival", "delivery")
        return LogisticsSimulation(
            assignment, stages, pickup_hours, transit_hours, total_hours,
            outcome="delivered",
            deterministic_eta=deterministic_eta,
            traffic_multiplier=traffic_mult,
            reliability_delay=rel_delay,
            realized_transit_time=total_hours,
            caused_expiry=caused_expiry,
        )
    finally:
        vehicle.current_load -= quantity
        vehicle.available = True

