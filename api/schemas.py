"""Pydantic schemas for the food redistribution backend API (Step 34, Step 36, Step 37)."""

from datetime import datetime
from typing import Tuple, Optional, Dict, Any
from pydantic import BaseModel, Field


class OfferCreate(BaseModel):
    food_name: Optional[str] = Field(None, example="Paneer Butter Masala", description="Raw name of the surplus food item")
    food_type: Optional[str] = Field(None, example="vegetables", description="Legacy food type or category")
    quantity: float = Field(..., gt=0, example=30.0, description="Quantity of food in kg")
    expiry_hours: float = Field(..., gt=0, example=8.0, description="Hours until food expires")
    restaurant_location: Tuple[float, float] = Field(..., example=(12.97, 77.58), description="Latitude/longitude coordinates of donor restaurant")
    deadline_hours: float = Field(3.0, gt=0, example=3.0, description="Matching/pickup deadline in hours")


class OfferResponse(BaseModel):
    id: int
    food_name: Optional[str] = None
    food_category: Optional[str] = None
    food_type: str
    quantity: float
    expiry_hours: float
    created_at: datetime
    restaurant_location: Tuple[float, float]
    deadline_hours: float



class ClassifyRequest(BaseModel):
    food_name: str = Field(..., min_length=1, example="Paneer Butter Masala", description="Entered food item name")


class ClassifyResponse(BaseModel):
    food_name: str
    normalized_name: str
    food_category: str


class NGOCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=100, example="Food For All NGO", description="Name of the NGO")
    latitude: float = Field(..., ge=-90, le=90, example=12.97, description="Latitude coordinate of NGO location")
    longitude: float = Field(..., ge=-180, le=180, example=77.58, description="Longitude coordinate of NGO location")
    trust_score: Optional[float] = Field(None, ge=0.0, le=1.0, description="Optional manual override for legacy test fixtures; automatically scored if None")
    max_distance_km: float = Field(15.0, gt=0, example=15.0, description="Maximum distance NGO can travel for pickup (km)")
    max_capacity: float = Field(100.0, gt=0, example=100.0, description="Maximum food storage capacity (kg)")
    requested_food_types: str = Field("", example="vegetables,dairy,cooked_meals", description="Comma-separated list of preferred food types")
    demand: float = Field(30.0, ge=0, example=30.0, description="Food demand in kg")


class NGOResponse(BaseModel):
    id: int
    name: str
    latitude: float
    longitude: float
    trust_score: float
    max_distance_km: float
    max_capacity: float
    current_load: float
    requested_food_types: str
    demand: float
    created_at: datetime


class MatchResult(BaseModel):
    """Result of AI-driven & confidence-ranked matching between an offer and NGOs (Phase 7)."""
    offer_id: int
    matched: bool
    ngo_id: Optional[int] = None
    ngo_name: Optional[str] = None
    confidence_score: Optional[float] = None
    match_score: Optional[float] = None
    distance_km: Optional[float] = None
    quantity_matched: Optional[float] = None
    negotiation_rounds: Optional[int] = None
    reason: str = Field(..., description="Explanation of match outcome")
    decision_method: str = Field("ai", description="Method used for decision: 'ai' or 'fallback'")
    explanation: Optional[str] = None



# ============================================================================
# AUTHENTICATION SCHEMAS
# ============================================================================

class RestaurantRegister(BaseModel):
    name: str = Field(..., min_length=1, max_length=100, example="Spice Garden")
    email: str = Field(..., min_length=3, max_length=100, example="restaurant@example.com")
    password: str = Field(..., min_length=4, description="Raw password, hashed before DB insertion")
    phone: Optional[str] = Field(None, example="+1234567890")
    latitude: float = Field(12.97, ge=-90, le=90)
    longitude: float = Field(77.58, ge=-180, le=180)


class RestaurantLogin(BaseModel):
    email: str = Field(..., example="restaurant@example.com")
    password: str = Field(...)


class RestaurantResponse(BaseModel):
    id: int
    name: str
    email: str
    phone: Optional[str] = None
    latitude: float
    longitude: float
    created_at: datetime


class NGORegister(BaseModel):
    name: str = Field(..., min_length=1, max_length=100, example="Food For All NGO")
    email: str = Field(..., min_length=3, max_length=100, example="ngo@example.com")
    password: str = Field(..., min_length=4, description="Raw password, hashed before DB insertion")
    phone: Optional[str] = Field(None, example="+1234567890")
    latitude: float = Field(12.97, ge=-90, le=90)
    longitude: float = Field(77.58, ge=-180, le=180)
    trust_score: Optional[float] = Field(None, ge=0.0, le=1.0, description="Calculated automatically by AI trust scoring engine")
    max_distance_km: float = Field(15.0, gt=0)
    max_capacity: float = Field(100.0, gt=0)
    requested_food_types: str = Field("")
    demand: float = Field(30.0, ge=0)


class NGOLogin(BaseModel):
    email: str = Field(..., example="ngo@example.com")
    password: str = Field(...)


class AuthResponse(BaseModel):
    success: bool
    message: str
    user_id: int
    name: str
    role: str


class LocationUpdate(BaseModel):
    latitude: float = Field(..., ge=-90, le=90, example=12.97)
    longitude: float = Field(..., ge=-180, le=180, example=77.58)


class NGOTrustResponse(BaseModel):
    ngo_id: int
    name: str
    trust_score: float
    factors: Dict[str, Any]


# ============================================================================
# NGO FOOD DEMAND & REQUEST SCHEMAS (Phase 8)
# ============================================================================

class NGORequestCreate(BaseModel):
    ngo_id: int = Field(..., example=1, description="ID of requesting NGO")
    food_category: Optional[str] = Field(None, example="vegetables", description="Target food category")
    food_name: Optional[str] = Field(None, example="Fresh Tomatoes", description="Optional specific food item name")
    requested_quantity: float = Field(..., gt=0, example=30.0, description="Requested quantity in kg")
    urgency: str = Field("medium", example="high", description="Urgency: low, medium, high, critical")
    required_by: Optional[datetime] = Field(None, description="Optional deadline date/time")


class NGORequestResponse(BaseModel):
    id: int
    ngo_id: int
    food_category: str
    food_name: Optional[str] = None
    requested_quantity: float
    remaining_quantity: float
    fulfilled_quantity: float
    urgency: str
    required_by: Optional[datetime] = None
    status: str
    created_at: datetime


