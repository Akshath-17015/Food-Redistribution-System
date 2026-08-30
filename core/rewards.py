"""
Centralized reward system (Step 18). Built before RL so the reward
function is a well-defined, testable, standalone unit rather than logic
buried inside a training loop.

Reward is normalized to roughly [-1, 1].
"""

from core.outcomes import SUCCESSFUL, EARLY, ON_TIME, LATE, PARTIAL, REJECTED, FAILED, EXPIRED

BASE_REWARD = {
    SUCCESSFUL: 1.0,
    EARLY: 1.0,
    ON_TIME: 0.8,
    LATE: 0.3,
    PARTIAL: 0.2,
    REJECTED: -0.4,
    FAILED: -0.6,
    EXPIRED: -1.0,
}

DISTANCE_PENALTY_WEIGHT = 0.15   # up to -0.15 for using the full max_distance budget
WASTE_AVOIDED_BONUS = 0.2        # extra credit for offers that would otherwise have been wasted
FULFILLMENT_WEIGHT = 0.1         # modest bonus for meeting receiver demand


def compute_reward_components(
    outcome_label: str,
    quantity_ratio: float,
    distance_km: float,
    max_distance_km: float,
    was_at_risk_of_waste: bool = False,
    demand_fulfillment: float = 0.0,
) -> dict:
    """Return reward terms before final clamping."""
    if outcome_label not in BASE_REWARD:
        raise ValueError(f"Unknown outcome label: '{outcome_label}'")

    outcome_component = BASE_REWARD[outcome_label]
    if outcome_label not in (REJECTED, FAILED, EXPIRED):
        outcome_component *= max(0.1, quantity_ratio)

    distance_penalty = 0.0
    if max_distance_km > 0 and outcome_label not in (REJECTED, FAILED, EXPIRED):
        distance_penalty = DISTANCE_PENALTY_WEIGHT * min(1.0, distance_km / max_distance_km)

    waste_bonus = 0.0
    if was_at_risk_of_waste and outcome_label in (SUCCESSFUL, EARLY, ON_TIME, PARTIAL):
        waste_bonus = WASTE_AVOIDED_BONUS

    fulfillment_component = 0.0
    if outcome_label not in (REJECTED, FAILED, EXPIRED):
        fulfillment_component = FULFILLMENT_WEIGHT * max(0.0, min(1.0, demand_fulfillment))

    return {
        "outcome_component": outcome_component,
        "fulfillment_component": fulfillment_component,
        "waste_bonus": waste_bonus,
        "distance_penalty": distance_penalty,
        "unclamped_total": outcome_component + fulfillment_component + waste_bonus - distance_penalty,
    }


def compute_reward(
    outcome_label: str,
    quantity_ratio: float,
    distance_km: float,
    max_distance_km: float,
    was_at_risk_of_waste: bool = False,
    demand_fulfillment: float = 0.0,
) -> float:
    """
    outcome_label: one of the labels in core/outcomes.py
    quantity_ratio: delivered/promised, 0-1
    was_at_risk_of_waste: True if this offer was urgent/near-expiry, so
      successfully saving it is worth an extra bonus.
    """
    components = compute_reward_components(
        outcome_label, quantity_ratio, distance_km, max_distance_km,
        was_at_risk_of_waste, demand_fulfillment,
    )
    return round(max(-1.0, min(1.0, components["unclamped_total"])), 4)
