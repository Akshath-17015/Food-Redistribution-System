from sqlalchemy import Column, Integer, String, Float, Boolean, ForeignKey, DateTime
from sqlalchemy.orm import relationship
from datetime import datetime, timezone
from backend.database import Base

class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String, unique=True, index=True)
    hashed_password = Column(String)
    role = Column(String) # "admin", "restaurant", "ngo"
    
    # Common profile info
    name = Column(String)
    latitude = Column(Float, nullable=True) # E.g., for Metropolitan colonies
    longitude = Column(Float, nullable=True)
    
    # For NGOs
    trust_score = Column(Float, default=0.5)

    # For NGOs/Institutions (Step 4): demand & capacity
    max_capacity = Column(Float, nullable=True)   # total units the institution can hold
    current_load = Column(Float, default=0.0)     # units currently held, pending delivery
    current_demand = Column(Float, nullable=True) # units still actively wanted

    offers = relationship("FoodOffer", back_populates="restaurant", foreign_keys="FoodOffer.restaurant_id")
    bids = relationship("Bid", back_populates="ngo", foreign_keys="Bid.ngo_id")
    agent_state = relationship("AgentState", back_populates="user", uselist=False)
    deliveries = relationship("Delivery", back_populates="ngo", foreign_keys="Delivery.ngo_id")

    # --- Step 4 helper methods, kept on the model so backend/agents share them ---
    def remaining_capacity(self) -> float:
        if self.max_capacity is None:
            return float("inf")
        return max(0.0, self.max_capacity - (self.current_load or 0.0))

    def can_accept_offer(self, quantity: float) -> bool:
        return self.remaining_capacity() >= quantity

    def demand_match(self, food_type: str, agent_state) -> bool:
        if not agent_state or not agent_state.requested_food_types:
            return True
        requested = agent_state.requested_food_types.strip().lower()
        if requested == "all":
            return True
        keywords = [t.strip().lower() for t in requested.split(",") if t.strip()]
        food_lower = food_type.lower()
        return any(kw in food_lower or food_lower in kw for kw in keywords)

class FoodOffer(Base):
    __tablename__ = "food_offers"

    id = Column(Integer, primary_key=True, index=True)
    restaurant_id = Column(Integer, ForeignKey("users.id"))
    food_type = Column(String)
    quantity = Column(Integer)
    expiry_hours = Column(Integer)
    auto_accept = Column(Boolean, default=True) # If False, donor must manually approve bids
    status = Column(String, default="available") # "available", "assigned", "wasted", "hub"
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    
    # Step 3: explicit delivery deadline, independent of expiry_hours math,
    # so logistics can be given a hard cutoff distinct from spoilage time.
    delivery_deadline_hours = Column(Float, nullable=True)

    restaurant = relationship("User", back_populates="offers", foreign_keys=[restaurant_id])
    bids = relationship("Bid", back_populates="offer", cascade="all, delete-orphan")
    deliveries = relationship("Delivery", back_populates="offer", cascade="all, delete-orphan")

class Bid(Base):
    __tablename__ = "bids"

    id = Column(Integer, primary_key=True, index=True)
    offer_id = Column(Integer, ForeignKey("food_offers.id"))
    ngo_id = Column(Integer, ForeignKey("users.id"))
    status = Column(String, default="pending") # "pending", "accepted", "rejected"
    confidence_score = Column(Float, default=0.0)

    # Step 11/28: explainable score components + Step 12 negotiation fields
    trust_component = Column(Float, nullable=True)
    distance_component = Column(Float, nullable=True)
    quantity_component = Column(Float, nullable=True)
    distance_km = Column(Float, nullable=True)
    negotiation_round = Column(Integer, default=0)
    counter_quantity = Column(Float, nullable=True)  # NGO's counteroffer, if any
    rejection_reason = Column(String, nullable=True)

    offer = relationship("FoodOffer", back_populates="bids")
    ngo = relationship("User", back_populates="bids", foreign_keys=[ngo_id])

class Delivery(Base):
    """Step 6/7: one delivery record per offer->institution handoff."""
    __tablename__ = "deliveries"

    id = Column(Integer, primary_key=True, index=True)
    offer_id = Column(Integer, ForeignKey("food_offers.id"))
    ngo_id = Column(Integer, ForeignKey("users.id"))
    hub_id = Column(Integer, ForeignKey("storage_hubs.id"), nullable=True)
    status = Column(String, default="pending")  # see core/states.py for valid values
    quantity = Column(Float)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    picked_up_at = Column(DateTime, nullable=True)
    delivered_at = Column(DateTime, nullable=True)
    failure_reason = Column(String, nullable=True)

    offer = relationship("FoodOffer", back_populates="deliveries")
    ngo = relationship("User", back_populates="deliveries", foreign_keys=[ngo_id])
    hub = relationship("StorageHub", back_populates="deliveries")

class StorageHub(Base):
    """Step 6: fallback destination when direct redistribution isn't feasible."""
    __tablename__ = "storage_hubs"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String)
    latitude = Column(Float, nullable=True)
    longitude = Column(Float, nullable=True)
    capacity = Column(Float, default=500.0)
    current_stock = Column(Float, default=0.0)

    deliveries = relationship("Delivery", back_populates="hub")

    def remaining_capacity(self) -> float:
        return max(0.0, self.capacity - (self.current_stock or 0.0))

class AgentState(Base):
    # This stores the "demand profile" for an NGO agent or rules for a Restaurant
    __tablename__ = "agent_states"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), unique=True)
    active = Column(Boolean, default=True)
    requested_food_types = Column(String, default="all") # comma-separated
    max_distance_km = Column(Float, default=20.0)
    
    user = relationship("User", back_populates="agent_state")
