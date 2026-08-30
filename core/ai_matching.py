"""
AI-Driven Food Matching and Negotiation Engine (Step Phase 7).

Provides multi-signal candidate feature extraction, AI matching prediction,
and constraint-safe AI negotiation, with seamless fallback to deterministic
confidence matching if AI encounters any failure or invalid outputs.
"""

from typing import List, Optional, Tuple, Dict, Any
from dataclasses import dataclass, field
import logging

from core.classification import classify_food_item
from core.matching import calculate_confidence
from core.expiry import is_expired, remaining_shelf_life_hours, urgency_score
from core.filtering import food_type_compatible, has_remaining_capacity, is_within_distance
from core.negotiation import Candidate, run_negotiation
from core.trust import calculate_ngo_trust

logger = logging.getLogger(__name__)


# ============================================================================
# 1. CANDIDATE FEATURE REPRESENTATION
# ============================================================================

@dataclass
class MatchFeatures:
    """Explicit multi-signal feature vector for an Offer-NGO pairing."""
    offer_id: int
    food_name: str
    food_category: str
    quantity: float
    expiry_remaining_hours: float
    deadline_hours: float
    urgency: float

    ngo_id: int
    ngo_name: str
    trust_score: float
    max_capacity: float
    current_load: float
    remaining_capacity: float
    demand: float
    max_distance_km: float
    requested_food_types: str

    distance_km: float
    category_match_exactness: float
    demand_fulfillment_ratio: float
    capacity_safety_margin: float
    matched_request_id: Optional[int] = None
    requested_demand_qty: Optional[float] = None


def construct_match_features(
    offer: Any, ngo: Any, distance_km: float, active_requests: Optional[List[Any]] = None
) -> MatchFeatures:
    """Constructs a normalized feature representation for a candidate match, including active request signals."""
    raw_food_name = getattr(offer, "food_name", None) or getattr(offer, "food_type", "food_item")
    _, detected_category = classify_food_item(raw_food_name)
    category = getattr(offer, "food_category", None) or detected_category or getattr(offer, "food_type", "other")
    
    quantity = float(getattr(offer, "quantity", 0.0))
    created_at = getattr(offer, "created_at", None)
    expiry_hours = float(getattr(offer, "expiry_hours", 6.0))
    deadline_hours = float(getattr(offer, "deadline_hours", 3.0))

    remaining_hours = remaining_shelf_life_hours(created_at, expiry_hours)
    urgency = urgency_score(remaining_hours)

    max_cap = float(getattr(ngo, "max_capacity", 100.0) or 100.0)
    curr_load = float(getattr(ngo, "current_load", 0.0) or 0.0)
    rem_cap = max(0.0, max_cap - curr_load)
    demand = float(getattr(ngo, "demand", 30.0) or 30.0)
    max_dist = float(getattr(ngo, "max_distance_km", 15.0) or 15.0)
    trust = float(getattr(ngo, "trust_score", 0.5) or 0.5)
    requested = getattr(ngo, "requested_food_types", "") or ""

    # Category match exactness
    req_clean = requested.strip().lower()
    if not req_clean or req_clean == "all":
        cat_match = 0.90
    else:
        req_list = [t.strip().lower() for t in req_clean.split(",") if t.strip()]
        if category.lower() in req_list or raw_food_name.lower() in req_list:
            cat_match = 1.0
        elif any(kw in category.lower() or kw in raw_food_name.lower() for kw in req_list):
            cat_match = 0.85
        else:
            cat_match = 0.20

    # Check for specific active NGO demand requests (Phase 8)
    matched_req_id = None
    matched_req_qty = None
    if active_requests:
        for req in active_requests:
            if getattr(req, "ngo_id", None) == getattr(ngo, "id", None) and getattr(req, "status", "active") in ["active", "partially_fulfilled"]:
                req_cat = (getattr(req, "food_category", "") or "").lower()
                req_name = (getattr(req, "food_name", "") or "").lower()
                if (req_cat and (req_cat in category.lower() or category.lower() in req_cat)) or \
                   (req_name and (req_name in raw_food_name.lower() or raw_food_name.lower() in req_name)):
                    matched_req_id = getattr(req, "id", None)
                    matched_req_qty = float(getattr(req, "remaining_quantity", demand) or demand)
                    cat_match = 1.0
                    # Boost urgency if NGO marked request as high/critical
                    req_urgency = (getattr(req, "urgency", "medium") or "medium").lower()
                    urg_boost = {"critical": 1.0, "high": 0.85, "medium": 0.60, "low": 0.35}.get(req_urgency, 0.60)
                    urgency = max(urgency, urg_boost)
                    break

    # Demand fulfillment ratio
    target_demand = matched_req_qty if matched_req_qty is not None else demand
    demand_ratio = min(1.5, quantity / target_demand) if target_demand > 0 else 1.0

    # Capacity safety margin (remaining capacity after this offer)
    cap_margin = (rem_cap - quantity) / max_cap if max_cap > 0 else 0.0

    return MatchFeatures(
        offer_id=getattr(offer, "id", 0),
        food_name=raw_food_name,
        food_category=category,
        quantity=quantity,
        expiry_remaining_hours=remaining_hours,
        deadline_hours=deadline_hours,
        urgency=urgency,
        ngo_id=getattr(ngo, "id", 0),
        ngo_name=getattr(ngo, "name", "NGO"),
        trust_score=trust,
        max_capacity=max_cap,
        current_load=curr_load,
        remaining_capacity=rem_cap,
        demand=demand,
        max_distance_km=max_dist,
        requested_food_types=requested,
        distance_km=distance_km,
        category_match_exactness=cat_match,
        demand_fulfillment_ratio=demand_ratio,
        capacity_safety_margin=cap_margin,
        matched_request_id=matched_req_id,
        requested_demand_qty=matched_req_qty,
    )


# ============================================================================
# 2. AI MATCHING MODEL
# ============================================================================

@dataclass
class AIMatchScore:
    """Output score, confidence, rank, and explanation from matching model."""
    match_score: float
    confidence: float
    rank_score: float
    explanation: str
    feature_contributions: Dict[str, float]


class BaseMatchingModel:
    """Abstract interface for matching prediction models."""
    def predict(self, features: MatchFeatures) -> AIMatchScore:
        raise NotImplementedError


class LocalAIMatchingModel(BaseMatchingModel):
    """
    High-performance, deterministic AI matching model.
    Evaluates multi-dimensional utility (trust, proximity, category alignment, urgency, capacity).
    Architecture easily accepts trained neural net or XGBoost weights.
    """
    WEIGHT_TRUST = 0.30
    WEIGHT_DISTANCE = 0.25
    WEIGHT_CATEGORY = 0.20
    WEIGHT_URGENCY = 0.15
    WEIGHT_CAPACITY = 0.10

    def predict(self, f: MatchFeatures) -> AIMatchScore:
        # Distance normalized score [0, 1]
        dist_score = max(0.0, 1.0 - (f.distance_km / f.max_distance_km)) if f.max_distance_km > 0 else 0.0

        # Urgency alignment score: when urgency is high, prioritize closer and high-trust NGOs
        urgency_factor = f.urgency if f.urgency > 0.5 else 0.5

        # Capacity compatibility
        if f.remaining_capacity >= f.quantity:
            capacity_score = 1.0
        elif f.remaining_capacity > 0:
            capacity_score = f.remaining_capacity / f.quantity
        else:
            capacity_score = 0.0

        # Feature contributions
        c_trust = f.trust_score * self.WEIGHT_TRUST
        c_dist = dist_score * self.WEIGHT_DISTANCE
        c_cat = f.category_match_exactness * self.WEIGHT_CATEGORY
        c_urg = (dist_score * 0.5 + f.trust_score * 0.5) * self.WEIGHT_URGENCY * urgency_factor
        c_cap = capacity_score * self.WEIGHT_CAPACITY

        rank_score = c_trust + c_dist + c_cat + c_urg + c_cap
        match_score = round(max(0.0, min(1.0, rank_score)), 4)

        # Confidence metric aligned with system baseline
        confidence = calculate_confidence(
            distance=f.distance_km,
            max_distance=f.max_distance_km,
            trust_score=f.trust_score,
            quantity=f.quantity,
        )

        explanation = (
            f"AI Match Score {match_score:.2f} (Trust: {f.trust_score:.2f}, "
            f"Distance: {f.distance_km:.1f}km / {f.max_distance_km:.1f}km, "
            f"Category Match: {f.category_match_exactness * 100:.0f}%, "
            f"Capacity Margin: {f.remaining_capacity:.1f}kg remaining)"
        )

        return AIMatchScore(
            match_score=match_score,
            confidence=confidence,
            rank_score=rank_score,
            explanation=explanation,
            feature_contributions={
                "trust": round(c_trust, 4),
                "distance": round(c_dist, 4),
                "category": round(c_cat, 4),
                "urgency": round(c_urg, 4),
                "capacity": round(c_cap, 4),
            },
        )


# ============================================================================
# 3. AI NEGOTIATION AGENT
# ============================================================================

@dataclass
class NegotiationContext:
    remaining_shelf_life_hours: float
    urgency: float
    attempt_number: int = 1


@dataclass
class NegotiationDecision:
    accepted: bool
    accepted_quantity: float
    rounds_used: int
    reason: str
    details: Dict[str, Any] = field(default_factory=dict)


class BaseNegotiationAgent:
    """Abstract interface for AI negotiation agents."""
    def negotiate(
        self,
        offer: Any,
        ngo: Any,
        proposed_quantity: float,
        context: NegotiationContext,
    ) -> NegotiationDecision:
        raise NotImplementedError


class LocalAINegotiationAgent(BaseNegotiationAgent):
    """
    Constraint-safe AI Negotiation Agent.
    Strictly enforces physical invariants (capacity, expiry, route, compatibility)
    while executing multi-round partial acceptance negotiation.
    """
    def negotiate(
        self,
        offer: Any,
        ngo: Any,
        proposed_quantity: float,
        context: NegotiationContext,
    ) -> NegotiationDecision:
        # --- Hard Safety Invariant Checks ---
        if context.remaining_shelf_life_hours <= 0:
            return NegotiationDecision(
                accepted=False,
                accepted_quantity=0.0,
                rounds_used=1,
                reason="offer_expired_before_negotiation",
            )

        max_cap = float(getattr(ngo, "max_capacity", 0.0) or 0.0)
        curr_load = float(getattr(ngo, "current_load", 0.0) or 0.0)
        rem_cap = max(0.0, max_cap - curr_load)

        if rem_cap <= 0:
            return NegotiationDecision(
                accepted=False,
                accepted_quantity=0.0,
                rounds_used=1,
                reason="insufficient_capacity",
            )

        if proposed_quantity <= 0:
            return NegotiationDecision(
                accepted=False,
                accepted_quantity=0.0,
                rounds_used=1,
                reason="invalid_proposed_quantity",
            )

        # Round 1: Full acceptance check
        if rem_cap >= proposed_quantity:
            return NegotiationDecision(
                accepted=True,
                accepted_quantity=proposed_quantity,
                rounds_used=1,
                reason="accepted",
                details={
                    "requested": proposed_quantity,
                    "accepted": proposed_quantity,
                    "remaining_capacity_after": rem_cap - proposed_quantity,
                },
            )

        # Round 2: Counteroffer with remaining capacity
        counter_qty = rem_cap
        if counter_qty > 0:
            return NegotiationDecision(
                accepted=True,
                accepted_quantity=counter_qty,
                rounds_used=2,
                reason="partial_accepted",
                details={
                    "requested": proposed_quantity,
                    "counter_proposed": counter_qty,
                    "accepted": counter_qty,
                    "remaining_capacity_after": 0.0,
                },
            )

        return NegotiationDecision(
            accepted=False,
            accepted_quantity=0.0,
            rounds_used=2,
            reason="insufficient_capacity",
        )


# Global instances
ai_matching_model = LocalAIMatchingModel()
ai_negotiator = LocalAINegotiationAgent()


# ============================================================================
# 4. PIPELINE ORCHESTRATOR WITH FAIL-SAFE FALLBACK
# ============================================================================

def run_ai_matching_pipeline(
    offer: Any,
    ngos: List[Any],
    routing_engine: Any,
    active_requests: Optional[List[Any]] = None,
) -> Dict[str, Any]:
    """
    Executes the end-to-end AI matching and negotiation pipeline.
    Matches surplus offers against compatible NGOs and active demand requests.
    If the AI engine encounters an exception or invalid state, it falls back
    transparently to the deterministic baseline confidence algorithm.
    """
    # 1. Feasibility filtering
    if is_expired(offer.created_at, offer.expiry_hours):
        return {
            "matched": False,
            "reason": "offer_expired",
            "decision_method": "deterministic",
        }

    remaining_hours = remaining_shelf_life_hours(offer.created_at, offer.expiry_hours)
    urgency = urgency_score(remaining_hours)
    context = NegotiationContext(remaining_shelf_life_hours=remaining_hours, urgency=urgency)

    feasible: List[Tuple[Any, float]] = []
    for ngo in ngos:
        if not food_type_compatible(ngo, offer.food_type):
            continue
        # Check if NGO has active capacity for the offer or an active request
        if not has_remaining_capacity(ngo, 0.01):
            continue
        # If no active request, ensure it has capacity for the full offer (or at least partial)
        if not has_remaining_capacity(ngo, offer.quantity):
            # Check if there is an active request with smaller quantity that fits
            has_fitting_request = False
            if active_requests:
                for req in active_requests:
                    if getattr(req, "ngo_id", None) == getattr(ngo, "id", None) and getattr(req, "status", "active") in ["active", "partially_fulfilled"]:
                        if has_remaining_capacity(ngo, getattr(req, "remaining_quantity", offer.quantity)):
                            has_fitting_request = True
                            break
            if not has_fitting_request:
                continue

        try:
            dist = routing_engine.get_driving_distance(
                (offer.restaurant_lat, offer.restaurant_lng),
                (ngo.latitude, ngo.longitude),
            )
        except Exception:
            continue
        if not is_within_distance(dist, ngo.max_distance_km):
            continue
        feasible.append((ngo, dist))

    if not feasible:
        return {
            "matched": False,
            "reason": "no_feasible_ngo",
            "decision_method": "deterministic",
        }

    # 2. AI Matching & Negotiation Attempt
    try:
        candidate_evaluations = []
        for ngo, dist in feasible:
            features = construct_match_features(offer, ngo, dist, active_requests=active_requests)
            score_result = ai_matching_model.predict(features)
            candidate_evaluations.append((ngo, dist, features, score_result))

        # Rank candidates by AI score descending
        candidate_evaluations.sort(key=lambda item: item[3].rank_score, reverse=True)

        # Negotiate with top candidate(s)
        for ngo, dist, features, score_result in candidate_evaluations:
            # Target proposed quantity is capped by NGO's requested demand if a specific request exists
            proposed_qty = offer.quantity
            if features.requested_demand_qty is not None and features.requested_demand_qty > 0:
                proposed_qty = min(offer.quantity, features.requested_demand_qty)

            decision = ai_negotiator.negotiate(
                offer=offer,
                ngo=ngo,
                proposed_quantity=proposed_qty,
                context=context,
            )

            if decision.accepted and decision.accepted_quantity > 0:
                return {
                    "matched": True,
                    "ngo": ngo,
                    "ngo_id": ngo.id,
                    "ngo_name": ngo.name,
                    "confidence_score": score_result.confidence,
                    "match_score": score_result.match_score,
                    "distance_km": dist,
                    "quantity_matched": decision.accepted_quantity,
                    "remaining_offer_surplus": max(0.0, offer.quantity - decision.accepted_quantity),
                    "negotiation_rounds": decision.rounds_used,
                    "reason": decision.reason,
                    "decision_method": "ai",
                    "explanation": score_result.explanation,
                    "matched_request_id": features.matched_request_id,
                }

        # If all candidates rejected during negotiation
        return {
            "matched": False,
            "reason": "negotiation_rejected_all",
            "decision_method": "ai",
        }

    except Exception as e:
        logger.warning(f"AI matching failed ({e}), falling back to deterministic baseline.")

    # 3. Fallback to Deterministic Heuristic Matching
    return run_deterministic_fallback_matching(offer, feasible, remaining_hours)


def run_deterministic_fallback_matching(
    offer: Any,
    feasible: List[Tuple[Any, float]],
    remaining_hours: float,
) -> Dict[str, Any]:
    """Pure deterministic confidence-based matching and negotiation fallback."""
    candidates = []
    ngo_map = {}
    for ngo, dist in feasible:
        conf = calculate_confidence(
            distance=dist,
            max_distance=ngo.max_distance_km,
            trust_score=ngo.trust_score,
            quantity=offer.quantity,
        )
        rem_cap = max(0.0, ngo.max_capacity - ngo.current_load)
        candidate = Candidate(
            ngo_id=ngo.id,
            confidence=conf,
            capacity_remaining=rem_cap,
            trust=ngo.trust_score,
            distance_km=dist,
            workload=ngo.current_load,
        )
        candidates.append(candidate)
        ngo_map[ngo.id] = (ngo, dist)

    neg_res = run_negotiation(
        requested_quantity=offer.quantity,
        candidates=candidates,
        remaining_shelf_life_hours=remaining_hours,
    )

    if neg_res.accepted and neg_res.ngo_id:
        chosen_ngo, dist = ngo_map[neg_res.ngo_id]
        conf = calculate_confidence(
            distance=dist,
            max_distance=chosen_ngo.max_distance_km,
            trust_score=chosen_ngo.trust_score,
            quantity=offer.quantity,
        )
        return {
            "matched": True,
            "ngo": chosen_ngo,
            "ngo_id": chosen_ngo.id,
            "ngo_name": chosen_ngo.name,
            "confidence_score": conf,
            "match_score": conf,
            "distance_km": dist,
            "quantity_matched": neg_res.accepted_quantity,
            "negotiation_rounds": neg_res.rounds_used,
            "reason": neg_res.reason,
            "decision_method": "fallback",
            "explanation": "Deterministic heuristic confidence fallback",
        }

    return {
        "matched": False,
        "reason": neg_res.reason or "fallback_no_match",
        "decision_method": "fallback",
    }
