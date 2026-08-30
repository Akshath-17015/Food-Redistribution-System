"""
Storage hub fallback (Step 15). Used only when direct institution
allocation isn't feasible. Direct delivery always stays preferred; this
module never gets consulted unless negotiation already failed.
"""

from dataclasses import dataclass
from core.expiry import is_expired, remaining_shelf_life_hours


@dataclass
class HubDecision:
    feasible: bool
    reason: str


def can_route_to_hub(hub_capacity: float, hub_current_stock: float, quantity: float,
                      created_at, expiry_hours: float, min_dispatch_window_hours: float = 1.0) -> HubDecision:
    """
    A hub is only a valid fallback if: the food isn't already expired, there's
    room for it, and there's realistically enough time left to dispatch it
    back out again before it spoils.
    """
    if is_expired(created_at, expiry_hours):
        return HubDecision(False, "already_expired_never_store")

    remaining = remaining_shelf_life_hours(created_at, expiry_hours)
    if remaining < min_dispatch_window_hours:
        return HubDecision(False, "insufficient_dispatch_window")

    remaining_capacity = max(0.0, hub_capacity - hub_current_stock)
    if remaining_capacity < quantity:
        return HubDecision(False, "hub_at_capacity")

    return HubDecision(True, "routed_to_hub")


def receive_into_hub(hub_current_stock: float, quantity: float) -> float:
    return hub_current_stock + quantity


def dispatch_from_hub(hub_current_stock: float, quantity: float) -> float:
    return max(0.0, hub_current_stock - quantity)
