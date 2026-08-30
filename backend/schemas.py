from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime

class UserBase(BaseModel):
    username: str
    role: str
    name: str
    latitude: Optional[float] = None
    longitude: Optional[float] = None

class UserCreate(UserBase):
    password: str

class UserResponse(UserBase):
    id: int
    trust_score: float

    class Config:
        from_attributes = True

class Token(BaseModel):
    access_token: str
    token_type: str

class FoodOfferCreate(BaseModel):
    food_type: str
    quantity: int
    expiry_hours: int
    auto_accept: Optional[bool] = True

class FoodOfferUpdate(BaseModel):
    food_type: str
    quantity: int
    expiry_hours: int

class AgentConfigUpdate(BaseModel):
    requested_food_types: str
    max_distance_km: float

class AgentConfigResponse(BaseModel):
    user_id: int
    active: bool
    requested_food_types: str
    max_distance_km: float

    class Config:
        from_attributes = True

