import random

class RestaurantAgent:
    def __init__(self, agent_id, location):
        self.agent_id = agent_id
        self.location = location  # (x, y)
        self.name = f"Restaurant-{agent_id}"

    def generate_offer(self, step):
        """Generate a food surplus offer each time step."""
        quantity = random.randint(5, 50)
        expiry = random.randint(1, 10)  # hours until expiry
        food_type = random.choice(["Cooked Meal", "Bread", "Vegetables", "Rice", "Fruits"])
        return {
            "restaurant_id": self.agent_id,
            "restaurant_name": self.name,
            "location": self.location,
            "quantity": quantity,
            "expiry": expiry,
            "food_type": food_type,
            "step": step,
        }

    def select_best_option(self, offer, ngo_bids, hub, expiry_threshold=3):
        """
        Rule-based decision:
        - If expiry is critically low → send to hub
        - Else → select NGO with highest trust-weighted bid score
        """
        if offer["expiry"] <= expiry_threshold:
            return {"type": "hub", "target": hub, "reason": "critical_expiry"}

        if not ngo_bids:
            return {"type": "hub", "target": hub, "reason": "no_bids"}

        best = max(ngo_bids, key=lambda b: b["score"])
        return {"type": "ngo", "target": best, "reason": "best_bid"}
