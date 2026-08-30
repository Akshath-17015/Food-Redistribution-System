"""
Shared matching/confidence logic.

This is the single source of truth for how a food offer is scored against
a candidate NGO/institution. Anything that needs to reproduce or reason
about the matching decision (the live orchestrator, the simulation engine,
tests) must import from here instead of re-implementing the formula.
"""

TRUST_WEIGHT = 0.4
DISTANCE_WEIGHT = 0.4
QUANTITY_WEIGHT = 0.2

# "Full confidence" quantity reference point for the quantity sub-score.
QUANTITY_FULL_CONFIDENCE_UNITS = 100


def distance_score(distance_km: float, max_distance_km: float) -> float:
    """1.0 at 0km, decaying linearly to 0.0 at max_distance_km."""
    if max_distance_km <= 0:
        return 0.0
    return max(0.0, 1 - (distance_km / max_distance_km))


def quantity_score(quantity: float) -> float:
    """0.0-1.0, saturating at QUANTITY_FULL_CONFIDENCE_UNITS."""
    return min(1.0, quantity / QUANTITY_FULL_CONFIDENCE_UNITS)


def calculate_confidence(distance: float, max_distance: float, trust_score: float, quantity: float) -> float:
    """
    Calculates a confidence score (0.0 to 1.0) for a match.
    Weights:
    - Trust (40%)
    - Distance (40%): normalized 0-1, where 1 is 0km and 0 is max_distance.
    - Quantity (20%): higher quantities boost confidence in the resource impact.
    """
    d_score = distance_score(distance, max_distance)
    q_score = quantity_score(quantity)
    confidence = (trust_score * TRUST_WEIGHT) + (d_score * DISTANCE_WEIGHT) + (q_score * QUANTITY_WEIGHT)
    return round(confidence, 4)
