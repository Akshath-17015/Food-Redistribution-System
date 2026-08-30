from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, status, Body
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session
from backend.database import get_db
from backend.models import User, FoodOffer, AgentState, Bid, Delivery
from backend.schemas import (
    UserCreate, UserResponse, Token, 
    FoodOfferCreate, FoodOfferUpdate, AgentConfigUpdate, AgentConfigResponse
)
from backend.auth import get_password_hash, verify_password, create_access_token, get_current_user
from core import states
from core.trust import apply_trust_event
from core.explain import explain_match

router = APIRouter()

# Expanded validation list for food items, meals, produce, and groceries
ALLOWED_FOOD_KEYWORDS = {
    "food", "grocery", "groceries", "meal", "meals", "fruit", "fruits", "veg", "vegetable", 
    "vegetables", "meat", "dairy", "bakery", "bread", "pastry", "pastries", "milk", "egg", 
    "eggs", "rice", "pasta", "cereal", "grain", "flour", "sugar", "salt", "oil", "spice", 
    "curry", "curries", "dal", "paneer", "roti", "rotis", "chapati", "dosa", "idli", 
    "biryani", "thali", "sabzi", "noodle", "noodles", "salad", "soup", "snack", "snacks", 
    "drink", "beverage", "juice", "water", "pizza", "burger", "sandwich", "sandwiches", 
    "chicken", "beef", "pork", "fish", "apple", "banana", "potato", "onion", "tomato", 
    "cheese", "yogurt", "butter", "cake", "biscuit", "cookies", "dish", "dishes", 
    "platter", "tray", "trays", "box", "boxes", "produce", "item", "items"
}

def is_food_or_grocery(text: str) -> bool:
    text_lower = text.lower()
    for word in ALLOWED_FOOD_KEYWORDS:
        if word in text_lower:
            return True
    return False

@router.post("/auth/register", response_model=UserResponse)
def register(user: UserCreate, db: Session = Depends(get_db)):
    db_user = db.query(User).filter(User.username == user.username).first()
    if db_user:
        raise HTTPException(status_code=400, detail="Username already registered")
    
    if user.role == "admin":
        raise HTTPException(status_code=403, detail="Public admin registration is disabled.")
    
    hashed_password = get_password_hash(user.password)
    new_user = User(
        username=user.username,
        hashed_password=hashed_password,
        role=user.role,
        name=user.name,
        latitude=user.latitude,
        longitude=user.longitude
    )
    db.add(new_user)
    db.commit()
    db.refresh(new_user)
    
    # Initialize an AgentState for this user
    agent = AgentState(user_id=new_user.id)
    db.add(agent)
    db.commit()
    
    return new_user

@router.post("/auth/login", response_model=Token)
def login(form_data: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    user = db.query(User).filter(User.username == form_data.username).first()
    if not user or not verify_password(form_data.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    access_token = create_access_token(data={"sub": user.username})
    return {"access_token": access_token, "token_type": "bearer"}

@router.get("/users/me", response_model=UserResponse)
def read_users_me(current_user: User = Depends(get_current_user)):
    return current_user

# --- Restaurant Endpoints ---
@router.post("/offers")
def create_offer(
    payload: Optional[FoodOfferCreate] = Body(None),
    food_type: Optional[str] = None,
    quantity: Optional[int] = None,
    expiry_hours: Optional[int] = None,
    auto_accept: Optional[bool] = True,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    if current_user.role != "restaurant":
        raise HTTPException(status_code=403, detail="Only restaurants can create offers")
    
    final_food_type = payload.food_type if payload else food_type
    final_quantity = payload.quantity if payload else quantity
    final_expiry = payload.expiry_hours if payload else expiry_hours
    final_auto_accept = payload.auto_accept if (payload and payload.auto_accept is not None) else auto_accept

    if not final_food_type or final_quantity is None or final_expiry is None:
        raise HTTPException(status_code=400, detail="Missing required offer fields (food_type, quantity, expiry_hours)")

    if not is_food_or_grocery(final_food_type):
        raise HTTPException(
            status_code=400, 
            detail=f"Rejected: '{final_food_type}' is not recognized as a food item or grocery."
        )
    
    offer = FoodOffer(
        restaurant_id=current_user.id,
        food_type=final_food_type,
        quantity=final_quantity,
        expiry_hours=final_expiry,
        auto_accept=final_auto_accept
    )
    db.add(offer)
    db.commit()
    db.refresh(offer)
    
    from backend.orchestrator import run_orchestrator
    run_orchestrator(db)
    
    return offer

@router.put("/offers/{offer_id}")
def update_offer(
    offer_id: int,
    payload: Optional[FoodOfferUpdate] = Body(None),
    food_type: Optional[str] = None,
    quantity: Optional[int] = None,
    expiry_hours: Optional[int] = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    offer = db.query(FoodOffer).filter(FoodOffer.id == offer_id, FoodOffer.restaurant_id == current_user.id).first()
    if not offer:
        raise HTTPException(status_code=404, detail="Offer not found")
    
    final_food_type = payload.food_type if payload else food_type
    final_quantity = payload.quantity if payload else quantity
    final_expiry = payload.expiry_hours if payload else expiry_hours

    if final_food_type:
        if not is_food_or_grocery(final_food_type):
            raise HTTPException(status_code=400, detail=f"Rejected: '{final_food_type}' is not recognized as a food item.")
        offer.food_type = final_food_type
    if final_quantity is not None:
        offer.quantity = final_quantity
    if final_expiry is not None:
        offer.expiry_hours = final_expiry

    db.commit()

    from backend.orchestrator import run_orchestrator
    run_orchestrator(db)

    return offer

@router.delete("/offers/{offer_id}")
def delete_offer(offer_id: int, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    offer = db.query(FoodOffer).filter(FoodOffer.id == offer_id, FoodOffer.restaurant_id == current_user.id).first()
    if not offer:
        raise HTTPException(status_code=404, detail="Offer not found")
    db.delete(offer)
    db.commit()
    return {"status": "Deleted"}

@router.post("/bids/{bid_id}/respond")
def respond_to_bid(bid_id: int, accept: bool, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    bid = db.query(Bid).filter(Bid.id == bid_id).first()
    if not bid:
        raise HTTPException(status_code=404, detail="Bid not found")
    
    offer = db.query(FoodOffer).filter(FoodOffer.id == bid.offer_id).first()
    if offer.restaurant_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not your offer")
    
    if accept:
        bid.status = "accepted"
        offer.status = "assigned"
    else:
        bid.status = "rejected"
        offer.status = "available" # Make it available for other agents
    
    db.commit()

    from backend.orchestrator import run_orchestrator
    run_orchestrator(db)

    return {"status": "Updated"}

@router.get("/offers/me")
def get_my_offers(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if current_user.role != "restaurant":
        raise HTTPException(status_code=403, detail="Only restaurants can view their offers")
    offers = db.query(FoodOffer).filter(FoodOffer.restaurant_id == current_user.id).all()
    result = []
    for o in offers:
        bids = db.query(Bid).filter(Bid.offer_id == o.id).all()
        bid_list = []
        for b in bids:
            ngo_user = db.query(User).filter(User.id == b.ngo_id).first()
            bid_list.append({
                "id": b.id,
                "ngo_id": b.ngo_id,
                "ngo_name": ngo_user.name if ngo_user else f"NGO #{b.ngo_id}",
                "status": b.status,
                "confidence": b.confidence_score
            })
        result.append({
            "id": o.id,
            "food_type": o.food_type,
            "quantity": o.quantity,
            "expiry_hours": o.expiry_hours,
            "status": o.status,
            "auto_accept": o.auto_accept,
            "created_at": o.created_at,
            "bids": bid_list
        })
    return result

# --- NGO Endpoints ---
@router.get("/agent/config", response_model=AgentConfigResponse)
def get_agent_config(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if current_user.role != "ngo":
        raise HTTPException(status_code=403, detail="Only NGOs can access agent config")
    agent = db.query(AgentState).filter(AgentState.user_id == current_user.id).first()
    if not agent:
        agent = AgentState(user_id=current_user.id)
        db.add(agent)
        db.commit()
        db.refresh(agent)
    return agent

@router.post("/agent/config")
def update_agent_config(
    payload: Optional[AgentConfigUpdate] = Body(None),
    requested_food_types: Optional[str] = None,
    max_distance_km: Optional[float] = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    if current_user.role != "ngo":
        raise HTTPException(status_code=403, detail="Only NGOs can configure agents")
    
    final_types = payload.requested_food_types if payload else requested_food_types
    final_dist = payload.max_distance_km if payload else max_distance_km

    if not final_types or final_dist is None:
        raise HTTPException(status_code=400, detail="Missing requested_food_types or max_distance_km")

    if final_types.lower() != "all":
        types = [t.strip() for t in final_types.split(",")]
        for t in types:
            if not is_food_or_grocery(t):
                raise HTTPException(
                    status_code=400, 
                    detail=f"Rejected: '{t}' is not a recognized food/grocery category."
                )
    
    agent = db.query(AgentState).filter(AgentState.user_id == current_user.id).first()
    if not agent:
        agent = AgentState(user_id=current_user.id)
        db.add(agent)
    
    agent.requested_food_types = final_types
    agent.max_distance_km = final_dist
    db.commit()

    from backend.orchestrator import run_orchestrator
    run_orchestrator(db)

    return {"status": "Agent updated"}

@router.get("/bids/me")
def get_my_bids(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if current_user.role != "ngo":
        raise HTTPException(status_code=403, detail="Only NGOs can view their bids")
    
    bids = db.query(Bid).filter(Bid.ngo_id == current_user.id).all()
    result = []
    for bid in bids:
        offer = db.query(FoodOffer).filter(FoodOffer.id == bid.offer_id).first()
        if offer:
            result.append({
                "bid_id": bid.id,
                "status": bid.status,
                "confidence": bid.confidence_score,
                # Step 28: plain-language explanation alongside the raw score
                "explanation": explain_match(
                    bid.trust_component, bid.distance_component, bid.quantity_component,
                    bid.confidence_score, current_user.name,
                ) if bid.trust_component is not None else None,
                "offer": {
                    "food_type": offer.food_type,
                    "quantity": offer.quantity,
                    "restaurant_id": offer.restaurant_id
                }
            })
    return result

# --- Delivery outcome (Steps 6, 7, 9): closes the loop from delivery -> trust update ---
DELIVERY_OUTCOME_TO_STATE = {
    "success": states.DELIVERED,
    "early_delivery": states.DELIVERED,
    "partial_delivery": states.DELIVERED,
    "late_delivery": states.DELIVERED,
    "expired": states.EXPIRED,
    "rejected": states.REJECTED,
    "failed": states.FAILED,
}

@router.post("/deliveries/{delivery_id}/outcome")
def record_delivery_outcome(delivery_id: int, event: str = Body(..., embed=True), db: Session = Depends(get_db)):
    """
    Records a delivery outcome, advances it through the shared state machine,
    and applies the corresponding adaptive trust update to the receiving NGO.
    `event` must be one of core.trust.EVENT_DELTAS keys.
    """
    if event not in DELIVERY_OUTCOME_TO_STATE:
        raise HTTPException(status_code=400, detail=f"Unknown outcome event '{event}'")

    delivery = db.query(Delivery).filter(Delivery.id == delivery_id).first()
    if not delivery:
        raise HTTPException(status_code=404, detail="Delivery not found")

    target_state = DELIVERY_OUTCOME_TO_STATE[event]
    if not states.can_transition(delivery.status, target_state):
        raise HTTPException(
            status_code=409,
            detail=f"Cannot move delivery from '{delivery.status}' to '{target_state}'"
        )

    delivery.status = target_state
    if target_state == states.DELIVERED:
        from datetime import datetime, timezone
        delivery.delivered_at = datetime.now(timezone.utc)
    else:
        delivery.failure_reason = event

    ngo = db.query(User).filter(User.id == delivery.ngo_id).first()
    new_trust = None
    if ngo:
        new_trust = apply_trust_event(ngo, event, db=db)
        # free up the capacity we reserved when the match was made
        ngo.current_load = max(0.0, (ngo.current_load or 0.0) - delivery.quantity)

    db.commit()
    return {
        "delivery_id": delivery.id,
        "status": delivery.status,
        "ngo_trust_score": new_trust,
    }

# --- Admin Endpoints ---
@router.get("/admin/metrics")
def get_metrics(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if current_user.role != "admin":
        raise HTTPException(status_code=403, detail="Admin only")
    
    total_offers = db.query(FoodOffer).count()
    assigned = db.query(FoodOffer).filter(FoodOffer.status == "assigned").count()
    negotiating = db.query(FoodOffer).filter(FoodOffer.status == "negotiating").count()
    available = db.query(FoodOffer).filter(FoodOffer.status == "available").count()
    hub = db.query(FoodOffer).filter(FoodOffer.status == "hub").count()
    wasted = db.query(FoodOffer).filter(FoodOffer.status == "wasted").count()
    
    # All users
    users = db.query(User).all()
    all_users = [{
        "id": u.id, "username": u.username, "name": u.name, "role": u.role,
        "lat": u.latitude, "lon": u.longitude, "trust": u.trust_score
    } for u in users]
    
    user_locations = [u for u in all_users if u["lat"] and u["lon"]]
    
    # All offers with restaurant name
    offers = db.query(FoodOffer).all()
    all_offers = []
    for o in offers:
        rest = db.query(User).filter(User.id == o.restaurant_id).first()
        all_offers.append({
            "id": o.id, "food_type": o.food_type, "quantity": o.quantity,
            "expiry_hours": o.expiry_hours, "status": o.status,
            "restaurant": rest.name if rest else "Unknown",
            "created_at": str(o.created_at) if o.created_at else None
        })
    
    # All bids with NGO name
    bids = db.query(Bid).all()
    all_bids = []
    for b in bids:
        ngo = db.query(User).filter(User.id == b.ngo_id).first()
        offer = db.query(FoodOffer).filter(FoodOffer.id == b.offer_id).first()
        all_bids.append({
            "id": b.id, "status": b.status,
            "confidence": b.confidence_score,
            "ngo_name": ngo.name if ngo else "Unknown",
            "food_type": offer.food_type if offer else "Unknown",
            "quantity": offer.quantity if offer else 0
        })
    
    return {
        "total_offers": total_offers,
        "assigned": assigned,
        "negotiating": negotiating,
        "available": available,
        "hub": hub,
        "wasted": wasted,
        "locations": user_locations,
        "users": all_users,
        "offers": all_offers,
        "bids": all_bids
    }

@router.get("/admin/metrics/extended")
def get_extended_metrics(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Step 27: evaluation metrics beyond raw counts."""
    if current_user.role != "admin":
        raise HTTPException(status_code=403, detail="Admin only")

    offers = db.query(FoodOffer).all()
    total_quantity = sum(o.quantity for o in offers) or 1
    saved_statuses = {"assigned", "hub"}
    saved_quantity = sum(o.quantity for o in offers if o.status in saved_statuses)
    wasted_quantity = sum(o.quantity for o in offers if o.status == "wasted")

    deliveries = db.query(Delivery).all()
    delivered = [d for d in deliveries if d.status == states.DELIVERED]
    failed = [d for d in deliveries if d.status in (states.FAILED, states.EXPIRED, states.REJECTED)]
    total_delivery_attempts = len(delivered) + len(failed)
    delivery_success_rate = round(len(delivered) / total_delivery_attempts, 4) if total_delivery_attempts else None

    bids = db.query(Bid).all()
    negotiating_or_resolved = [b for b in bids if b.status in ("accepted", "rejected")]
    negotiation_success_rate = (
        round(len([b for b in negotiating_or_resolved if b.status == "accepted"]) / len(negotiating_or_resolved), 4)
        if negotiating_or_resolved else None
    )

    ngos = db.query(User).filter(User.role == "ngo").all()
    avg_trust = round(sum(n.trust_score for n in ngos) / len(ngos), 4) if ngos else None

    total_demand = sum((n.current_demand or 0) for n in ngos)
    total_fulfilled = sum((n.current_load or 0) for n in ngos)
    demand_fulfillment_rate = round(total_fulfilled / total_demand, 4) if total_demand else None

    return {
        "food_saved_quantity": saved_quantity,
        "food_wasted_quantity": wasted_quantity,
        "food_saved_ratio": round(saved_quantity / total_quantity, 4),
        "delivery_success_rate": delivery_success_rate,
        "negotiation_success_rate": negotiation_success_rate,
        "average_trust": avg_trust,
        "demand_fulfillment_rate": demand_fulfillment_rate,
    }

