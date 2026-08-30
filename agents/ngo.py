import math
from utils.routing import routing_engine

class NGOAgent:
    def __init__(self, agent_id, location, demand=None):
        self.agent_id = agent_id
        self.location = location
        self.name = f"NGO-{agent_id}"
        self.demand = demand if demand is not None else 30  # units needed
        self.trust_score = round(0.5 + (agent_id % 5) * 0.08, 2)  # varied initial trust
        self.food_received = 0

    def calculate_distance(self, restaurant_location):
        # Using real-world OSRM routing distance (in km)
        return routing_engine.get_driving_distance(self.location, restaurant_location)

    def place_bid(self, offer, distance_weight=0.02):
        """
        Bid score = trust_score - (distance_km * weight)
        Higher is better.
        """
        dist = self.calculate_distance(offer["location"])
        score = self.trust_score - (dist * distance_weight)
        score = max(0.0, round(score, 4))
        return {
            "ngo_id": self.agent_id,
            "ngo_name": self.name,
            "location": self.location,
            "trust_score": self.trust_score,
            "distance": round(dist, 2),
            "score": score,
            "demand": self.demand,
        }

    def receive_food(self, quantity):
        self.food_received += quantity
        self.demand = max(0, self.demand - quantity)

    def update_trust(self, success):
        if success:
            self.trust_score = min(1.0, round(self.trust_score + 0.1, 3))
        else:
            self.trust_score = max(0.0, round(self.trust_score - 0.2, 3))
