"""
Centralized expiry / urgency calculations (Steps 3 & 5).

FoodOffer stores `created_at` (timestamp) and `expiry_hours` (duration from
creation). Everything else — is it expired, how much shelf life is left,
how urgent is it — is derived here so no other module re-implements it.
"""

from datetime import datetime, timezone


def expiry_at(created_at: datetime, expiry_hours: float) -> datetime:
    """Absolute expiry timestamp for an offer."""
    if created_at.tzinfo is None:
        created_at = created_at.replace(tzinfo=timezone.utc)
    from datetime import timedelta
    return created_at + timedelta(hours=expiry_hours)


def remaining_shelf_life_hours(created_at: datetime, expiry_hours: float, now: datetime = None) -> float:
    """Hours left before the offer expires. Negative if already expired."""
    now = now or datetime.now(timezone.utc)
    if now.tzinfo is None:
        now = now.replace(tzinfo=timezone.utc)
    remaining = (expiry_at(created_at, expiry_hours) - now).total_seconds() / 3600.0
    return round(remaining, 2)


def is_expired(created_at: datetime, expiry_hours: float, now: datetime = None) -> bool:
    return remaining_shelf_life_hours(created_at, expiry_hours, now) <= 0


# Urgency tiers, in hours of remaining shelf life
URGENCY_CRITICAL_HOURS = 3
URGENCY_HIGH_HOURS = 6


def urgency_level(remaining_hours: float) -> str:
    """Returns 'expired' | 'critical' | 'high' | 'normal'."""
    if remaining_hours <= 0:
        return "expired"
    if remaining_hours <= URGENCY_CRITICAL_HOURS:
        return "critical"
    if remaining_hours <= URGENCY_HIGH_HOURS:
        return "high"
    return "normal"


def urgency_score(remaining_hours: float, max_horizon_hours: float = 24.0) -> float:
    """
    0.0 (plenty of time) to 1.0 (about to expire). Used to prioritize
    offers in matching/negotiation without redesigning the algorithm.
    """
    if remaining_hours <= 0:
        return 1.0
    score = 1 - min(1.0, remaining_hours / max_horizon_hours)
    return round(score, 4)
