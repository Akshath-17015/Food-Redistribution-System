"""Database repository layer for food redistribution API (Step 35, Step 36, Step 37)."""

from typing import Optional, List, Tuple, Any
from sqlalchemy.orm import Session

from api.models import OfferModel, NGOModel, RestaurantModel, NGORequestModel
from api.schemas import (
    OfferCreate, NGOCreate, MatchResult,
    RestaurantRegister, NGORegister,
    NGORequestCreate,
)
from api.auth import hash_password, verify_password
from core.classification import classify_food_item
from core.matching import calculate_confidence
from core.trust import calculate_ngo_trust, trust_scorer
from core.expiry import is_expired, remaining_shelf_life_hours
from core.filtering import food_type_compatible, has_remaining_capacity, is_within_distance
from core.negotiation import Candidate, run_negotiation
from utils.routing import routing_engine


def create_offer(db: Session, offer_in: OfferCreate) -> OfferModel:
    """Creates and persists a new offer record in the database with automatic food classification."""
    raw_name = offer_in.food_name or offer_in.food_type or "food_item"
    norm_name, detected_category = classify_food_item(raw_name)

    if not offer_in.food_name and offer_in.food_type:
        detected_category = offer_in.food_type

    db_offer = OfferModel(
        food_name=raw_name,
        food_category=detected_category,
        food_type=detected_category,
        quantity=offer_in.quantity,
        expiry_hours=offer_in.expiry_hours,
        restaurant_lat=offer_in.restaurant_location[0],
        restaurant_lng=offer_in.restaurant_location[1],
        deadline_hours=offer_in.deadline_hours,
    )
    db.add(db_offer)
    db.commit()
    db.refresh(db_offer)
    return db_offer


def get_offer(db: Session, offer_id: int) -> Optional[OfferModel]:
    """Retrieves an offer record by ID from the database."""
    return db.query(OfferModel).filter(OfferModel.id == offer_id).first()


def create_ngo(db: Session, ngo_in: NGOCreate) -> NGOModel:
    """Creates and persists a new NGO record in the database with automatic trust scoring."""
    db_ngo = NGOModel(
        name=ngo_in.name,
        latitude=ngo_in.latitude,
        longitude=ngo_in.longitude,
        max_distance_km=ngo_in.max_distance_km,
        max_capacity=ngo_in.max_capacity,
        current_load=0.0,
        requested_food_types=ngo_in.requested_food_types,
        demand=ngo_in.demand,
    )
    if ngo_in.trust_score is not None:
        db_ngo.trust_score = ngo_in.trust_score
    else:
        score, _ = calculate_ngo_trust(db_ngo)
        db_ngo.trust_score = score

    db.add(db_ngo)
    db.commit()
    db.refresh(db_ngo)
    return db_ngo


def get_ngo(db: Session, ngo_id: int) -> Optional[NGOModel]:
    """Retrieves an NGO record by ID from the database (Step 36)."""
    return db.query(NGOModel).filter(NGOModel.id == ngo_id).first()


def list_ngos(db: Session) -> List[NGOModel]:
    """Retrieves all registered NGOs from the database (Step 36)."""
    return db.query(NGOModel).all()


def match_offer(db: Session, offer_id: int) -> Optional[MatchResult]:
    """
    Runs AI-driven food matching and negotiation to find the optimal NGO for an offer (Phase 7 & 8).
    
    Matches surplus offers against active NGO demand requests and capacity constraints.
    Fulfills active requests upon successful match.
    """
    offer = get_offer(db, offer_id)
    if not offer:
        return None

    ngos = list_ngos(db)
    active_requests = db.query(NGORequestModel).filter(
        NGORequestModel.status.in_(["active", "partially_fulfilled"])
    ).all()

    from core.ai_matching import run_ai_matching_pipeline

    result = run_ai_matching_pipeline(
        offer=offer,
        ngos=ngos,
        routing_engine=routing_engine,
        active_requests=active_requests,
    )

    if result.get("matched"):
        matched_ngo = db.query(NGOModel).filter(NGOModel.id == result["ngo_id"]).first()
        if matched_ngo:
            matched_ngo.current_load += result["quantity_matched"]

        # Fulfill matching active NGO demand request if present
        req_id = result.get("matched_request_id")
        target_req = None
        if req_id:
            target_req = db.query(NGORequestModel).filter(NGORequestModel.id == req_id).first()
        else:
            target_req = db.query(NGORequestModel).filter(
                NGORequestModel.ngo_id == result["ngo_id"],
                NGORequestModel.status.in_(["active", "partially_fulfilled"]),
            ).first()

        if target_req:
            target_req.remaining_quantity = max(0.0, target_req.remaining_quantity - result["quantity_matched"])
            if target_req.remaining_quantity <= 0:
                target_req.status = "fulfilled"
            else:
                target_req.status = "partially_fulfilled"

        db.commit()
        if matched_ngo:
            db.refresh(matched_ngo)

        return MatchResult(
            offer_id=offer_id,
            matched=True,
            ngo_id=result["ngo_id"],
            ngo_name=result["ngo_name"],
            confidence_score=result.get("confidence_score"),
            match_score=result.get("match_score"),
            distance_km=result.get("distance_km"),
            quantity_matched=result.get("quantity_matched"),
            negotiation_rounds=result.get("negotiation_rounds", 1),
            reason=result.get("reason", "accepted"),
            decision_method=result.get("decision_method", "ai"),
            explanation=result.get("explanation"),
        )
    else:
        return MatchResult(
            offer_id=offer_id,
            matched=False,
            reason=result.get("reason", "no_feasible_ngo"),
            decision_method=result.get("decision_method", "ai"),
        )


def create_ngo_request(db: Session, req_in: NGORequestCreate) -> NGORequestModel:
    """Creates and persists a new food demand request for an NGO."""
    raw_name = req_in.food_name or req_in.food_category or "food_item"
    norm_name, detected_cat = classify_food_item(raw_name)
    category = req_in.food_category or detected_cat or "other"

    db_req = NGORequestModel(
        ngo_id=req_in.ngo_id,
        food_category=category,
        food_name=req_in.food_name,
        requested_quantity=req_in.requested_quantity,
        remaining_quantity=req_in.requested_quantity,
        urgency=req_in.urgency or "medium",
        required_by=req_in.required_by,
        status="active",
    )
    db.add(db_req)
    db.commit()
    db.refresh(db_req)
    return db_req


def get_ngo_request(db: Session, request_id: int) -> Optional[NGORequestModel]:
    """Retrieves an NGO demand request by ID."""
    return db.query(NGORequestModel).filter(NGORequestModel.id == request_id).first()


def list_ngo_requests(
    db: Session, ngo_id: Optional[int] = None, status: Optional[str] = None
) -> List[NGORequestModel]:
    """Lists NGO demand requests, optionally filtered by NGO ID or status."""
    query = db.query(NGORequestModel)
    if ngo_id is not None:
        query = query.filter(NGORequestModel.ngo_id == ngo_id)
    if status is not None:
        query = query.filter(NGORequestModel.status == status)
    return query.order_by(NGORequestModel.created_at.desc()).all()


def cancel_ngo_request(db: Session, request_id: int) -> Optional[NGORequestModel]:
    """Cancels an active or partially fulfilled NGO demand request."""
    req = get_ngo_request(db, request_id)
    if not req:
        return None
    req.status = "cancelled"
    db.commit()
    db.refresh(req)
    return req



def match_offer_deterministic(db: Session, offer_id: int) -> Optional[MatchResult]:
    """
    Runs pure deterministic confidence-ranked baseline matching for an offer.
    """
    offer = get_offer(db, offer_id)
    if not offer:
        return None

    if is_expired(offer.created_at, offer.expiry_hours):
        return MatchResult(
            offer_id=offer_id,
            matched=False,
            reason="offer_expired",
            decision_method="fallback",
        )

    remaining_shelf_life = remaining_shelf_life_hours(offer.created_at, offer.expiry_hours)
    ngos = list_ngos(db)

    feasible: List[Tuple[NGOModel, float]] = []
    for ngo in ngos:
        if not food_type_compatible(ngo, offer.food_type):
            continue
        if not has_remaining_capacity(ngo, offer.quantity):
            continue
        try:
            distance = routing_engine.get_driving_distance(
                (offer.restaurant_lat, offer.restaurant_lng),
                (ngo.latitude, ngo.longitude),
            )
        except Exception:
            continue
        if not is_within_distance(distance, ngo.max_distance_km):
            continue
        feasible.append((ngo, distance))

    if not feasible:
        return MatchResult(
            offer_id=offer_id,
            matched=False,
            reason="no_feasible_ngo",
            decision_method="fallback",
        )

    from core.ai_matching import run_deterministic_fallback_matching
    res = run_deterministic_fallback_matching(offer, feasible, remaining_shelf_life)

    if res.get("matched"):
        matched_ngo = db.query(NGOModel).filter(NGOModel.id == res["ngo_id"]).first()
        if matched_ngo:
            matched_ngo.current_load += res["quantity_matched"]
            db.commit()
            db.refresh(matched_ngo)

        return MatchResult(
            offer_id=offer_id,
            matched=True,
            ngo_id=res["ngo_id"],
            ngo_name=res["ngo_name"],
            confidence_score=res.get("confidence_score"),
            match_score=res.get("match_score"),
            distance_km=res.get("distance_km"),
            quantity_matched=res.get("quantity_matched"),
            negotiation_rounds=res.get("negotiation_rounds", 1),
            reason=res.get("reason", "accepted"),
            decision_method="fallback",
            explanation=res.get("explanation"),
        )
    return MatchResult(
        offer_id=offer_id,
        matched=False,
        reason=res.get("reason", "no_feasible_ngo"),
        decision_method="fallback",
    )


# ============================================================================
# AUTHENTICATION REPOSITORY FUNCTIONS
# ============================================================================

def create_restaurant(db: Session, restaurant_in: RestaurantRegister) -> Optional[RestaurantModel]:
    """Creates a new donor restaurant account in SQLite with hashed password."""
    existing = get_restaurant_by_email(db, restaurant_in.email)
    if existing:
        return None  # Duplicate email

    pwd_hash = hash_password(restaurant_in.password)
    db_restaurant = RestaurantModel(
        name=restaurant_in.name,
        email=restaurant_in.email,
        password_hash=pwd_hash,
        phone=restaurant_in.phone,
        latitude=restaurant_in.latitude,
        longitude=restaurant_in.longitude,
    )
    db.add(db_restaurant)
    db.commit()
    db.refresh(db_restaurant)
    return db_restaurant


def get_restaurant_by_email(db: Session, email: str) -> Optional[RestaurantModel]:
    """Retrieves a restaurant account by email."""
    return db.query(RestaurantModel).filter(RestaurantModel.email == email).first()


def authenticate_restaurant(db: Session, email: str, password: str) -> Optional[RestaurantModel]:
    """Authenticates a restaurant by verifying the stored password hash."""
    restaurant = get_restaurant_by_email(db, email)
    if not restaurant:
        return None
    if verify_password(password, restaurant.password_hash):
        return restaurant
    return None


def register_ngo_account(db: Session, ngo_in: NGORegister) -> Optional[NGOModel]:
    """Creates a new NGO beneficiary account in SQLite with hashed password and automatic trust scoring."""
    if ngo_in.email:
        existing = get_ngo_by_email(db, ngo_in.email)
        if existing:
            return None  # Duplicate email

    pwd_hash = hash_password(ngo_in.password)
    db_ngo = NGOModel(
        name=ngo_in.name,
        email=ngo_in.email,
        password_hash=pwd_hash,
        phone=ngo_in.phone,
        latitude=ngo_in.latitude,
        longitude=ngo_in.longitude,
        max_distance_km=ngo_in.max_distance_km,
        max_capacity=ngo_in.max_capacity,
        current_load=0.0,
        requested_food_types=ngo_in.requested_food_types,
        demand=ngo_in.demand,
    )
    # Trust score is always calculated automatically from signals
    score, _ = calculate_ngo_trust(db_ngo)
    db_ngo.trust_score = score

    db.add(db_ngo)
    db.commit()
    db.refresh(db_ngo)
    return db_ngo


def recalculate_ngo_trust_score(
    db: Session, ngo_id: int, history: Optional[List[Any]] = None
) -> Optional[Tuple[float, dict]]:
    """Recalculates and persists the updated trust score for an NGO."""
    ngo = get_ngo(db, ngo_id)
    if not ngo:
        return None
    score, factors = calculate_ngo_trust(ngo, history)
    ngo.trust_score = score
    db.commit()
    db.refresh(ngo)
    return score, factors


def get_ngo_by_email(db: Session, email: str) -> Optional[NGOModel]:
    """Retrieves an NGO account by email."""
    return db.query(NGOModel).filter(NGOModel.email == email).first()


def authenticate_ngo(db: Session, email: str, password: str) -> Optional[NGOModel]:
    """Authenticates an NGO by verifying the stored password hash."""
    ngo = get_ngo_by_email(db, email)
    if not ngo or not ngo.password_hash:
        return None
    if verify_password(password, ngo.password_hash):
        return ngo
    return None


def get_restaurant_by_id(db: Session, restaurant_id: int) -> Optional[RestaurantModel]:
    """Retrieves a restaurant record by ID."""
    return db.query(RestaurantModel).filter(RestaurantModel.id == restaurant_id).first()


def update_restaurant_location(db: Session, restaurant_id: int, latitude: float, longitude: float) -> Optional[RestaurantModel]:
    """Updates the location coordinates of a donor restaurant in local SQLite."""
    restaurant = get_restaurant_by_id(db, restaurant_id)
    if not restaurant:
        return None
    restaurant.latitude = latitude
    restaurant.longitude = longitude
    db.commit()
    db.refresh(restaurant)
    return restaurant
