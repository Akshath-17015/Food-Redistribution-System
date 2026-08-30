class StorageHubAgent:
    def __init__(self, agent_id, location, capacity=500):
        self.agent_id = agent_id
        self.location = location
        self.name = f"Hub-{agent_id}"
        self.capacity = capacity
        self.current_stock = 0
        self.total_received = 0

    def receive_food(self, quantity, expiry):
        """Accept food if capacity allows. Returns accepted quantity."""
        available = self.capacity - self.current_stock
        accepted = min(quantity, available)
        self.current_stock += accepted
        self.total_received += accepted
        return accepted

    def dispatch_old_stock(self):
        """Simulate dispatching stock periodically to free capacity."""
        dispatched = int(self.current_stock * 0.3)
        self.current_stock -= dispatched
        return dispatched

    @property
    def utilization(self):
        return round(self.current_stock / self.capacity, 2)
