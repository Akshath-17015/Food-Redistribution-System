"""
AI-Based NGO Trust Scoring Engine (Step Phase 6).

Calculates deterministic, feature-engineered trust scores for NGOs
based on observable system data, operational consistency, and fulfillment history.
Extensible architecture allowing easy replacement with trained ML models.
"""

from typing import Dict, Any, Optional, Tuple, List
from dataclasses import dataclass, field
from datetime import datetime, timezone
import math


@dataclass
class TrustSignals:
    """Raw operational signals extracted from NGO profile and activity history."""
    has_email: bool
    has_phone: bool
    has_valid_location: bool
    has_food_preferences: bool
    max_capacity: float
    current_load: float
    demand: float
    max_distance_km: float
    total_matches_attempted: int = 0
    total_matches_accepted: int = 0
    total_matches_completed: int = 0
    cancellations: int = 0
    account_age_days: float = 0.0


class TrustFeatureExtractor:
    """Extracts normalized feature vectors from NGO signals."""

    @staticmethod
    def extract_features(signals: TrustSignals) -> Dict[str, float]:
        """Converts raw signals into normalized [0, 1] feature metrics."""
        
        # 1. Profile Completeness (0.0 to 1.0)
        profile_score = 0.0
        if signals.has_email:
            profile_score += 0.3
        if signals.has_phone:
            profile_score += 0.3
        if signals.has_valid_location:
            profile_score += 0.2
        if signals.has_food_preferences:
            profile_score += 0.2
        profile_completeness = min(1.0, profile_score)

        # 2. Capacity Health (0.0 to 1.0)
        if signals.max_capacity <= 0:
            capacity_health = 0.1
        else:
            load_ratio = signals.current_load / signals.max_capacity
            if load_ratio <= 0.8:
                capacity_health = 1.0
            elif load_ratio <= 1.0:
                capacity_health = 0.8
            else:
                # Overloaded
                capacity_health = max(0.1, 1.0 - (load_ratio - 1.0))

        # 3. Demand Consistency (0.0 to 1.0)
        if signals.demand <= 0 or signals.max_capacity <= 0:
            demand_consistency = 0.5
        else:
            ratio = signals.demand / signals.max_capacity
            if ratio <= 1.0:
                demand_consistency = 0.9
            elif ratio <= 1.5:
                demand_consistency = 0.7
            else:
                demand_consistency = 0.4

        # 4. Operational Radius Feasibility (0.0 to 1.0)
        # Sensible urban delivery radius is between 5km and 30km
        if 5.0 <= signals.max_distance_km <= 30.0:
            radius_feasibility = 1.0
        elif signals.max_distance_km < 5.0:
            radius_feasibility = 0.7
        else:
            # Overly large radius
            radius_feasibility = max(0.3, 1.0 - (signals.max_distance_km - 30.0) / 70.0)

        # 5. Historical Fulfillment Rate (0.0 to 1.0 or None)
        if signals.total_matches_attempted > 0:
            acceptance_rate = signals.total_matches_accepted / signals.total_matches_attempted
            completion_rate = (
                signals.total_matches_completed / signals.total_matches_accepted
                if signals.total_matches_accepted > 0 else 0.0
            )
            cancellation_penalty = min(0.5, (signals.cancellations / signals.total_matches_attempted) * 0.5)
            historical_score = max(0.0, min(1.0, (acceptance_rate * 0.4 + completion_rate * 0.6) - cancellation_penalty))
        else:
            historical_score = None

        return {
            "profile_completeness": round(profile_completeness, 4),
            "capacity_health": round(capacity_health, 4),
            "demand_consistency": round(demand_consistency, 4),
            "radius_feasibility": round(radius_feasibility, 4),
            "historical_fulfillment": round(historical_score, 4) if historical_score is not None else None,
            "has_history": 1.0 if historical_score is not None else 0.0,
        }


class BaseTrustScorer:
    """Abstract interface for trust scoring models."""

    def calculate_score(self, ngo: Any, history: Optional[List[Any]] = None) -> Tuple[float, Dict[str, Any]]:
        raise NotImplementedError


class DeterministicTrustScorer(BaseTrustScorer):
    """
    Production deterministic trust scoring model.
    Combines cold-start operational priors with historical performance signals.
    Can be replaced or augmented by an ML/AI model in future iterations.
    """

    # Cold-start baseline prior weights
    WEIGHT_PROFILE = 0.35
    WEIGHT_CAPACITY = 0.25
    WEIGHT_DEMAND = 0.20
    WEIGHT_RADIUS = 0.20

    # Historical weighting vs operational baseline
    WEIGHT_HISTORY = 0.60
    WEIGHT_OPERATIONAL = 0.40

    def _extract_signals(self, ngo: Any, history: Optional[List[Any]] = None) -> TrustSignals:
        email = getattr(ngo, "email", None)
        phone = getattr(ngo, "phone", None)
        lat = getattr(ngo, "latitude", None)
        lng = getattr(ngo, "longitude", None)
        food_types = getattr(ngo, "requested_food_types", "") or ""
        max_capacity = float(getattr(ngo, "max_capacity", 100.0) or 100.0)
        current_load = float(getattr(ngo, "current_load", 0.0) or 0.0)
        demand = float(getattr(ngo, "demand", 30.0) or 30.0)
        max_dist = float(getattr(ngo, "max_distance_km", 15.0) or 15.0)

        has_valid_loc = lat is not None and lng is not None and -90 <= lat <= 90 and -180 <= lng <= 180

        # Account age calculation if created_at exists
        created_at = getattr(ngo, "created_at", None)
        age_days = 0.0
        if created_at and isinstance(created_at, datetime):
            if created_at.tzinfo is None:
                created_at = created_at.replace(tzinfo=timezone.utc)
            now = datetime.now(timezone.utc)
            age_days = max(0.0, (now - created_at).total_seconds() / 86400.0)

        # Parse history if supplied
        total_attempted = 0
        total_accepted = 0
        total_completed = 0
        cancellations = 0

        if history:
            for item in history:
                total_attempted += 1
                status = getattr(item, "status", "")
                if status in ["accepted", "completed", "fulfilled"]:
                    total_accepted += 1
                if status in ["completed", "fulfilled"]:
                    total_completed += 1
                if status in ["cancelled", "rejected_by_ngo"]:
                    cancellations += 1

        return TrustSignals(
            has_email=bool(email and str(email).strip()),
            has_phone=bool(phone and str(phone).strip()),
            has_valid_location=has_valid_loc,
            has_food_preferences=bool(food_types.strip()),
            max_capacity=max_capacity,
            current_load=current_load,
            demand=demand,
            max_distance_km=max_dist,
            total_matches_attempted=total_attempted,
            total_matches_accepted=total_accepted,
            total_matches_completed=total_completed,
            cancellations=cancellations,
            account_age_days=age_days,
        )

    def calculate_score(self, ngo: Any, history: Optional[List[Any]] = None) -> Tuple[float, Dict[str, Any]]:
        """
        Calculates a bounded trust score [0.0, 1.0] and factors breakdown.
        """
        signals = self._extract_signals(ngo, history)
        features = TrustFeatureExtractor.extract_features(signals)

        # Operational prior (cold-start baseline)
        operational_score = (
            features["profile_completeness"] * self.WEIGHT_PROFILE +
            features["capacity_health"] * self.WEIGHT_CAPACITY +
            features["demand_consistency"] * self.WEIGHT_DEMAND +
            features["radius_feasibility"] * self.WEIGHT_RADIUS
        )

        hist_score = features["historical_fulfillment"]
        if hist_score is None:
            # Cold-start new NGO: bounded between 0.20 and 0.95 based on profile/operational health
            final_trust = max(0.20, min(0.95, operational_score))
            score_type = "cold_start_prior"
        else:
            # Active NGO with history
            final_trust = (hist_score * self.WEIGHT_HISTORY) + (operational_score * self.WEIGHT_OPERATIONAL)
            final_trust = max(0.05, min(0.99, final_trust))
            score_type = "historical_weighted"

        final_trust = round(final_trust, 4)

        factors = {
            "score_type": score_type,
            "operational_score": round(operational_score, 4),
            "historical_score": hist_score,
            "profile_completeness": features["profile_completeness"],
            "capacity_health": features["capacity_health"],
            "demand_consistency": features["demand_consistency"],
            "radius_feasibility": features["radius_feasibility"],
        }

        return final_trust, factors


# Global singleton instance
trust_scorer = DeterministicTrustScorer()


def calculate_ngo_trust(ngo: Any, history: Optional[List[Any]] = None) -> Tuple[float, Dict[str, Any]]:
    """Convenience entrypoint for computing an NGO's trust score."""
    return trust_scorer.calculate_score(ngo, history)


# ============================================================================
# EVENT-BASED TRUST UPDATES (Used by simulation & episodic outcomes)
# ============================================================================

def clamp_trust(score: float, min_val: float = 0.0, max_val: float = 1.0) -> float:
    """Clamps trust score between bounds."""
    return max(min_val, min(max_val, score))


EVENT_DELTAS = {
    "success": 0.05,
    "successful": 0.05,
    "successful_delivery": 0.05,
    "partial": 0.02,
    "partial_delivery": 0.02,
    "spoiled": -0.10,
    "cancelled": -0.05,
    "rejected": -0.05,
    "rejected_by_ngo": -0.05,
    "timeout": -0.05,
    "expired": -0.10,
    "failed": -0.08,
}


def compute_new_trust(current_trust: float, event: str) -> float:
    """Computes updated trust score after an episodic fulfillment event."""
    delta = EVENT_DELTAS.get(event, 0.0)
    return round(clamp_trust(current_trust + delta), 4)

