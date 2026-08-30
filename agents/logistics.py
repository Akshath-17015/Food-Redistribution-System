import random

class LogisticsAgent:
    def __init__(self, agent_id):
        self.agent_id = agent_id
        self.name = f"Logistics-{agent_id}"
        self.deliveries_attempted = 0
        self.deliveries_successful = 0
        self.failure_probability = 0.15  # 15% chance of failure

    def attempt_delivery(self, offer, destination_name):
        """Simulate delivery attempt with a random success/failure outcome."""
        self.deliveries_attempted += 1
        success = random.random() > self.failure_probability
        if success:
            self.deliveries_successful += 1
        return {
            "logistics_id": self.agent_id,
            "logistics_name": self.name,
            "offer_restaurant": offer["restaurant_name"],
            "destination": destination_name,
            "quantity": offer["quantity"],
            "food_type": offer["food_type"],
            "success": success,
        }

    @property
    def success_rate(self):
        if self.deliveries_attempted == 0:
            return 0.0
        return round(self.deliveries_successful / self.deliveries_attempted, 2)
