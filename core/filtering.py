"""
Candidate filtering (Step 10).

Removes institutions that cannot actually fulfil an offer BEFORE confidence
scoring runs. Filtering is deliberately kept separate from scoring: this
module only answers "is this candidate feasible at all?", never "how good
is this candidate?".
"""

from core.expiry import is_expired
from utils.routing import routing_engine


def food_type_compatible(agent_state, food_type: str) -> bool:
    requested = (agent_state.requested_food_types or "all").strip().lower()
    if requested == "all":
        return True
    keywords = [t.strip().lower() for t in requested.split(",") if t.strip()]
    food_lower = food_type.lower()
    return any(kw in food_lower or food_lower in kw for kw in keywords)


def has_remaining_capacity(ngo, quantity: float) -> bool:
    """
    Falls back to True if the User model hasn't been given capacity fields
    yet, so this filter degrades gracefully on older schemas.
    """
    max_capacity = getattr(ngo, "max_capacity", None)
    current_load = getattr(ngo, "current_load", 0) or 0
    if max_capacity is None:
        return True
    return (max_capacity - current_load) >= quantity


def is_within_distance(distance_km: float, max_distance_km: float) -> bool:
    return distance_km <= max_distance_km


def filter_candidates(db, offer, restaurant, ngos):
    """
    Returns the list of (ngo, agent_state, distance) tuples that are
    genuinely feasible for `offer` — active, food-compatible, within
    distance/capacity, and the offer itself isn't already expired.
    """
    from backend.models import AgentState  # local import avoids a circular import

    feasible = []

    if is_expired(offer.created_at, offer.expiry_hours):
        return feasible  # nothing is feasible for an expired offer

    if not restaurant or restaurant.latitude is None:
        return feasible

    for ngo in ngos:
        if ngo.latitude is None:
            continue

        agent = db.query(AgentState).filter(AgentState.user_id == ngo.id).first()
        if not agent or not agent.active:
            continue

        if not food_type_compatible(agent, offer.food_type):
            continue

        if not has_remaining_capacity(ngo, offer.quantity):
            continue

        distance = routing_engine.get_driving_distance(
            (restaurant.latitude, restaurant.longitude),
            (ngo.latitude, ngo.longitude),
        )

        if not is_within_distance(distance, agent.max_distance_km):
            continue

        feasible.append((ngo, agent, distance))

    return feasible
