"""
Single source of truth for the offer/bid/delivery lifecycle (Step 7).

Every layer (backend, agents, simulation, frontend) should treat these
strings as the only valid values, and use `can_transition` before writing
a new status rather than assigning directly.
"""

PENDING = "pending"
NEGOTIATING = "negotiating"
ACCEPTED = "accepted"
PICKUP = "pickup"
IN_TRANSIT = "in_transit"
DELIVERED = "delivered"

REJECTED = "rejected"
EXPIRED = "expired"
FAILED = "failed"

ACTIVE_STATES = {PENDING, NEGOTIATING, ACCEPTED, PICKUP, IN_TRANSIT}
TERMINAL_STATES = {DELIVERED, REJECTED, EXPIRED, FAILED}
ALL_STATES = ACTIVE_STATES | TERMINAL_STATES

# Allowed forward transitions. A state can always move to EXPIRED or FAILED
# from any active state (handled separately in can_transition).
_TRANSITIONS = {
    PENDING: {NEGOTIATING, ACCEPTED, REJECTED},
    NEGOTIATING: {ACCEPTED, REJECTED},
    ACCEPTED: {PICKUP},
    PICKUP: {IN_TRANSIT},
    IN_TRANSIT: {DELIVERED, FAILED},
}


def can_transition(current: str, target: str) -> bool:
    """Returns True if moving from `current` to `target` is a legal transition."""
    if current not in ALL_STATES or target not in ALL_STATES:
        return False
    if current in TERMINAL_STATES:
        return False  # terminal states never transition further
    if target in (EXPIRED, FAILED) and current in ACTIVE_STATES:
        return True  # any active state can be cut short by expiry/failure
    return target in _TRANSITIONS.get(current, set())


def assert_transition(current: str, target: str) -> None:
    """Raises ValueError with a clear message if the transition is invalid."""
    if not can_transition(current, target):
        raise ValueError(f"Invalid state transition: '{current}' -> '{target}'")
