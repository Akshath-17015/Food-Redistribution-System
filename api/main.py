"""FastAPI backend application foundation for food redistribution (Step 35, Step 36, Step 37, Step 39)."""

from typing import List, Optional
from fastapi import FastAPI, HTTPException, Depends, status
from fastapi.responses import HTMLResponse
from sqlalchemy.orm import Session

from api.database import engine, Base, get_db, init_db_tables
from api.schemas import (
    OfferCreate, OfferResponse, NGOCreate, NGOResponse, MatchResult,
    RestaurantRegister, RestaurantLogin, RestaurantResponse,
    NGORegister, NGOLogin, AuthResponse, LocationUpdate,
    ClassifyRequest, ClassifyResponse, NGOTrustResponse,
    NGORequestCreate, NGORequestResponse,
)
from core.classification import classify_food_item
from core.trust import calculate_ngo_trust
from api.models import OfferModel
from api.ui import HTML_CONTENT
from api.pages import (
    ROLE_SELECTION_PAGE,
    RESTAURANT_LOGIN_PAGE, RESTAURANT_REGISTER_PAGE, RESTAURANT_DASHBOARD,
    NGO_LOGIN_PAGE, NGO_REGISTER_PAGE, NGO_DASHBOARD,
    LOGISTICS_LOGIN_PAGE, LOGISTICS_DASHBOARD,
)
import api.repository as repository

# Create and migrate database tables automatically on startup
init_db_tables(bind_engine=engine)

from fastapi.middleware.cors import CORSMiddleware

app = FastAPI(
    title="Food Redistribution Backend API",
    description="REST API foundation for surplus food offer and NGO management with local SQLite persistence.",
    version="1.0.0",
)

# Enable CORS for local development (supports access across localhost, 127.0.0.1, and different ports)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/", response_class=HTMLResponse)
def serve_role_selection():
    """Serves the role selection page - entry point to the system."""
    return ROLE_SELECTION_PAGE


# ============================================================================
# AUTHENTICATION API ENDPOINTS
# ============================================================================

@app.post("/auth/restaurant/register", response_model=RestaurantResponse, status_code=status.HTTP_201_CREATED)
def register_restaurant(restaurant_in: RestaurantRegister, db: Session = Depends(get_db)):
    """Registers a new donor restaurant with hashed password in local SQLite."""
    restaurant = repository.create_restaurant(db, restaurant_in)
    if not restaurant:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Restaurant account with this email already exists",
        )
    return restaurant


@app.post("/auth/restaurant/login", response_model=AuthResponse)
def login_restaurant(login_in: RestaurantLogin, db: Session = Depends(get_db)):
    """Authenticates a restaurant by email and password."""
    restaurant = repository.authenticate_restaurant(db, login_in.email, login_in.password)
    if not restaurant:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
        )
    return AuthResponse(
        success=True,
        message="Login successful",
        user_id=restaurant.id,
        name=restaurant.name,
        role="restaurant",
    )


@app.post("/auth/ngo/register", response_model=NGOResponse, status_code=status.HTTP_201_CREATED)
def register_ngo(ngo_in: NGORegister, db: Session = Depends(get_db)):
    """Registers a new NGO beneficiary with hashed password in local SQLite."""
    ngo = repository.register_ngo_account(db, ngo_in)
    if not ngo:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="NGO account with this email already exists",
        )
    return ngo


@app.post("/auth/ngo/login", response_model=AuthResponse)
def login_ngo(login_in: NGOLogin, db: Session = Depends(get_db)):
    """Authenticates an NGO by email and password."""
    ngo = repository.authenticate_ngo(db, login_in.email, login_in.password)
    if not ngo:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
        )
    return AuthResponse(
        success=True,
        message="Login successful",
        user_id=ngo.id,
        name=ngo.name,
        role="ngo",
    )


# ============================================================================
# RESTAURANT ROUTES
# ============================================================================

@app.get("/restaurant/login", response_class=HTMLResponse)
def restaurant_login():
    """Restaurant login page."""
    return RESTAURANT_LOGIN_PAGE


@app.get("/restaurant/register", response_class=HTMLResponse)
def restaurant_register():
    """Restaurant registration page."""
    return RESTAURANT_REGISTER_PAGE


@app.get("/restaurant", response_class=HTMLResponse)
def restaurant_dashboard():
    """Restaurant donor dashboard - create and manage food offers."""
    return RESTAURANT_DASHBOARD


@app.get("/restaurants/{restaurant_id}", response_model=RestaurantResponse)
def get_restaurant_profile(restaurant_id: int, db: Session = Depends(get_db)):
    """Retrieves a donor restaurant profile by ID."""
    restaurant = repository.get_restaurant_by_id(db, restaurant_id)
    if not restaurant:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Restaurant with ID {restaurant_id} not found",
        )
    return restaurant


@app.put("/restaurants/{restaurant_id}/location", response_model=RestaurantResponse)
def update_restaurant_location(restaurant_id: int, location_in: LocationUpdate, db: Session = Depends(get_db)):
    """Updates the location coordinates of a donor restaurant in local SQLite."""
    restaurant = repository.update_restaurant_location(
        db, restaurant_id, location_in.latitude, location_in.longitude
    )
    if not restaurant:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Restaurant with ID {restaurant_id} not found",
        )
    return restaurant


# ============================================================================
# NGO ROUTES
# ============================================================================

@app.get("/ngo/login", response_class=HTMLResponse)
def ngo_login():
    """NGO login page."""
    return NGO_LOGIN_PAGE


@app.get("/ngo/register", response_class=HTMLResponse)
def ngo_register():
    """NGO registration page."""
    return NGO_REGISTER_PAGE


@app.get("/ngo", response_class=HTMLResponse)
def ngo_dashboard():
    """NGO dashboard - register, view offers, and manage matches."""
    return NGO_DASHBOARD


# ============================================================================
# LOGISTICS ROUTES
# ============================================================================

@app.get("/logistics/login", response_class=HTMLResponse)
def logistics_login():
    """Logistics login page for demo authentication."""
    return LOGISTICS_LOGIN_PAGE


@app.get("/logistics", response_class=HTMLResponse)
def logistics_dashboard():
    """Logistics coordinator dashboard - monitor all deliveries and system status."""
    return LOGISTICS_DASHBOARD


@app.get("/health")
def health_check():
    """Health check endpoint."""
    return {"status": "ok", "service": "food_redistribution_api"}


@app.post("/classify-food", response_model=ClassifyResponse)
def classify_food_route(req: ClassifyRequest):
    """Classifies a raw food item name into a standardized food category."""
    norm_name, category = classify_food_item(req.food_name)
    return ClassifyResponse(
        food_name=req.food_name,
        normalized_name=norm_name,
        food_category=category,
    )


@app.post("/offers", response_model=OfferResponse, status_code=status.HTTP_201_CREATED)
def create_offer(offer_in: OfferCreate, db: Session = Depends(get_db)):
    """Creates and persists a new surplus food offer in local SQLite."""
    db_offer = repository.create_offer(db, offer_in)
    return db_offer


@app.get("/offers", response_model=List[OfferResponse])
def list_offers(db: Session = Depends(get_db)):
    """Retrieves all created food offers from local SQLite (Step 39)."""
    offers = db.query(OfferModel).all()
    return offers


@app.get("/offers/{offer_id}", response_model=OfferResponse)
def get_offer(offer_id: int, db: Session = Depends(get_db)):
    """Retrieves an existing surplus food offer by ID from local SQLite."""
    db_offer = repository.get_offer(db, offer_id)
    if not db_offer:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Offer with ID {offer_id} not found",
        )
    return db_offer


@app.post("/offers/{offer_id}/match", response_model=MatchResult)
def match_offer(offer_id: int, db: Session = Depends(get_db)):
    """
    Runs confidence-ranked matching to find the best NGO for an offer (Step 37).
    
    Uses existing core matching/filtering/negotiation logic to score and select
    the optimal NGO based on trust, distance, and quantity considerations.
    
    Returns 404 if the offer does not exist.
    Returns MatchResult with matched=False if no feasible NGO is found.
    """
    match_result = repository.match_offer(db, offer_id)
    if match_result is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Offer with ID {offer_id} not found",
        )
    return match_result


@app.post("/classify", response_model=ClassifyResponse)
@app.post("/classify-food", response_model=ClassifyResponse)
def classify_food(req: ClassifyRequest):
    """Automatically identifies and classifies food item names into standard categories (Phase 4)."""
    norm_name, category = classify_food_item(req.food_name)
    return ClassifyResponse(
        food_name=req.food_name,
        normalized_name=norm_name,
        food_category=category,
    )


@app.post("/ngos", response_model=NGOResponse, status_code=status.HTTP_201_CREATED)
def create_ngo(ngo_in: NGOCreate, db: Session = Depends(get_db)):
    """Creates and persists a new NGO beneficiary record in local SQLite (Step 36)."""
    db_ngo = repository.create_ngo(db, ngo_in)
    return db_ngo


@app.get("/ngos", response_model=List[NGOResponse])
def list_ngos(db: Session = Depends(get_db)):
    """Retrieves all registered NGOs from local SQLite (Step 36)."""
    ngos = repository.list_ngos(db)
    return ngos


@app.get("/ngos/{ngo_id}", response_model=NGOResponse)
def get_ngo(ngo_id: int, db: Session = Depends(get_db)):
    """Retrieves an existing NGO beneficiary by ID from local SQLite (Step 36)."""
    db_ngo = repository.get_ngo(db, ngo_id)
    if not db_ngo:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"NGO with ID {ngo_id} not found",
        )
    return db_ngo


@app.get("/ngos/{ngo_id}/trust", response_model=NGOTrustResponse)
def get_ngo_trust_details(ngo_id: int, db: Session = Depends(get_db)):
    """Retrieves the calculated trust score and factor breakdown for an NGO."""
    db_ngo = repository.get_ngo(db, ngo_id)
    if not db_ngo:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"NGO with ID {ngo_id} not found",
        )
    score, factors = calculate_ngo_trust(db_ngo)
    return NGOTrustResponse(
        ngo_id=db_ngo.id,
        name=db_ngo.name,
        trust_score=db_ngo.trust_score,
        factors=factors,
    )


@app.post("/ngos/{ngo_id}/trust/recalculate", response_model=NGOTrustResponse)
def recalculate_ngo_trust(ngo_id: int, db: Session = Depends(get_db)):
    """Recalculates and persists the updated trust score for an NGO."""
    result = repository.recalculate_ngo_trust_score(db, ngo_id)
    if not result:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"NGO with ID {ngo_id} not found",
        )
    score, factors = result
    db_ngo = repository.get_ngo(db, ngo_id)
    return NGOTrustResponse(
        ngo_id=db_ngo.id,
        name=db_ngo.name,
        trust_score=score,
        factors=factors,
    )


# ============================================================================
# NGO FOOD DEMAND & REQUEST ENDPOINTS (Phase 8)
# ============================================================================

@app.post("/requests", response_model=NGORequestResponse, status_code=status.HTTP_201_CREATED)
def create_ngo_request(req_in: NGORequestCreate, db: Session = Depends(get_db)):
    """Creates a new NGO food demand request in local SQLite."""
    ngo = repository.get_ngo(db, req_in.ngo_id)
    if not ngo:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"NGO with ID {req_in.ngo_id} not found",
        )
    db_req = repository.create_ngo_request(db, req_in)
    return db_req


@app.get("/requests", response_model=List[NGORequestResponse])
def list_ngo_requests(
    ngo_id: Optional[int] = None, status: Optional[str] = None, db: Session = Depends(get_db)
):
    """Retrieves NGO demand requests, optionally filtered by NGO ID or status."""
    return repository.list_ngo_requests(db, ngo_id=ngo_id, status=status)


@app.get("/requests/{request_id}", response_model=NGORequestResponse)
def get_ngo_request(request_id: int, db: Session = Depends(get_db)):
    """Retrieves a specific NGO demand request by ID."""
    req = repository.get_ngo_request(db, request_id)
    if not req:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Request with ID {request_id} not found",
        )
    return req


@app.post("/requests/{request_id}/cancel", response_model=NGORequestResponse)
def cancel_ngo_request(request_id: int, db: Session = Depends(get_db)):
    """Cancels an active NGO demand request."""
    req = repository.cancel_ngo_request(db, request_id)
    if not req:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Request with ID {request_id} not found",
        )
    return req


