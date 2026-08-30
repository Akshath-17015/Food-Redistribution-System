"""SQLAlchemy database models for surplus food redistribution (Step 35, Step 36)."""

from datetime import datetime, timezone
from sqlalchemy import Column, Integer, String, Float, DateTime
from api.database import Base


class OfferModel(Base):
    """SQLAlchemy model for storing surplus food offers in local SQLite."""

    __tablename__ = "offers"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    food_name = Column(String, nullable=True)
    food_category = Column(String, nullable=True)
    food_type = Column(String, nullable=False)
    quantity = Column(Float, nullable=False)
    expiry_hours = Column(Float, nullable=False)
    restaurant_lat = Column(Float, nullable=False)
    restaurant_lng = Column(Float, nullable=False)
    deadline_hours = Column(Float, nullable=False, default=3.0)
    created_at = Column(DateTime, nullable=False, default=lambda: datetime.now(timezone.utc))

    @property
    def display_food_name(self) -> str:
        return self.food_name or self.food_type

    @property
    def derived_category(self) -> str:
        return self.food_category or self.food_type

    @property
    def restaurant_location(self):
        return (self.restaurant_lat, self.restaurant_lng)


class RestaurantModel(Base):
    """SQLAlchemy model for storing registered donor restaurants in local SQLite."""

    __tablename__ = "restaurants"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    name = Column(String, nullable=False, index=True)
    email = Column(String, nullable=False, unique=True, index=True)
    password_hash = Column(String, nullable=False)
    phone = Column(String, nullable=True)
    latitude = Column(Float, nullable=False, default=12.97)
    longitude = Column(Float, nullable=False, default=77.58)
    created_at = Column(DateTime, nullable=False, default=lambda: datetime.now(timezone.utc))


class NGOModel(Base):
    """SQLAlchemy model for storing NGO beneficiary data in local SQLite (Step 36)."""

    __tablename__ = "ngos"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    name = Column(String, nullable=False, index=True)
    email = Column(String, nullable=True, unique=True, index=True)
    password_hash = Column(String, nullable=True)
    phone = Column(String, nullable=True)
    latitude = Column(Float, nullable=False)
    longitude = Column(Float, nullable=False)
    trust_score = Column(Float, nullable=False, default=0.5)
    max_distance_km = Column(Float, nullable=False, default=15.0)
    max_capacity = Column(Float, nullable=False, default=100.0)
    current_load = Column(Float, nullable=False, default=0.0)
    requested_food_types = Column(String, nullable=False, default="")
    demand = Column(Float, nullable=False, default=30.0)
    created_at = Column(DateTime, nullable=False, default=lambda: datetime.now(timezone.utc))

    @property
    def location(self):
        return (self.latitude, self.longitude)


class NGORequestModel(Base):
    """SQLAlchemy model for storing NGO food demand requests in local SQLite (Phase 8)."""

    __tablename__ = "ngo_requests"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    ngo_id = Column(Integer, nullable=False, index=True)
    food_category = Column(String, nullable=False, index=True)
    food_name = Column(String, nullable=True)
    requested_quantity = Column(Float, nullable=False)
    remaining_quantity = Column(Float, nullable=False)
    urgency = Column(String, nullable=False, default="medium")  # low, medium, high, critical
    required_by = Column(DateTime, nullable=True)
    status = Column(String, nullable=False, default="active")  # active, partially_fulfilled, fulfilled, cancelled, expired
    created_at = Column(DateTime, nullable=False, default=lambda: datetime.now(timezone.utc))

    @property
    def fulfilled_quantity(self) -> float:
        return max(0.0, self.requested_quantity - self.remaining_quantity)

