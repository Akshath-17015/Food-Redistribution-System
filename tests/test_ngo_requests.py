"""
Comprehensive unit and integration tests for Phase 8: NGO Food Request and Demand Matching.
"""

import unittest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from api.database import Base, get_db, init_db_tables
from api.main import app
from api.models import NGORequestModel


class TestNGORequestsAndDemandMatching(unittest.TestCase):
    """Test suite for Phase 8 NGO demand requests, matching, and fulfillment."""

    def setUp(self):
        self.engine = create_engine(
            "sqlite:///:memory:",
            connect_args={"check_same_thread": False},
            poolclass=StaticPool,
        )
        self.TestingSessionLocal = sessionmaker(
            autocommit=False, autoflush=False, bind=self.engine
        )
        init_db_tables(bind_engine=self.engine)

        def override_get_db():
            db = self.TestingSessionLocal()
            try:
                yield db
            finally:
                db.close()

        app.dependency_overrides[get_db] = override_get_db
        self.client = TestClient(app)

    def tearDown(self):
        app.dependency_overrides.clear()
        Base.metadata.drop_all(bind=self.engine)

    def _create_sample_ngo(self, name="Hope Kitchen", requested_food="vegetables,cooked_meals", capacity=150.0):
        res = self.client.post("/auth/ngo/register", json={
            "name": name,
            "email": f"{name.lower().replace(' ', '_')}@example.com",
            "password": "securepassword",
            "phone": "+1234567890",
            "latitude": 12.9716,
            "longitude": 77.5946,
            "max_capacity": capacity,
            "max_distance_km": 15.0,
            "requested_food_types": requested_food,
            "demand": 40.0,
        })
        self.assertEqual(res.status_code, 201)
        return res.json()

    def test_create_and_retrieve_ngo_request(self):
        """Test creating an NGO demand request with auto-classification and retrieving it."""
        ngo = self._create_sample_ngo()
        req_res = self.client.post("/requests", json={
            "ngo_id": ngo["id"],
            "food_name": "Fresh Tomatoes and Carrots",
            "requested_quantity": 30.0,
            "urgency": "high",
        })
        self.assertEqual(req_res.status_code, 201)
        req_data = req_res.json()
        self.assertEqual(req_data["ngo_id"], ngo["id"])
        self.assertEqual(req_data["food_category"], "vegetables")
        self.assertEqual(req_data["requested_quantity"], 30.0)
        self.assertEqual(req_data["remaining_quantity"], 30.0)
        self.assertEqual(req_data["fulfilled_quantity"], 0.0)
        self.assertEqual(req_data["urgency"], "high")
        self.assertEqual(req_data["status"], "active")

        # Retrieve by ID
        get_res = self.client.get(f"/requests/{req_data['id']}")
        self.assertEqual(get_res.status_code, 200)
        self.assertEqual(get_res.json()["id"], req_data["id"])

    def test_list_and_filter_requests(self):
        """Test listing requests filtered by NGO ID and status."""
        ngo1 = self._create_sample_ngo("NGO One")
        ngo2 = self._create_sample_ngo("NGO Two")

        self.client.post("/requests", json={
            "ngo_id": ngo1["id"],
            "food_name": "Apples",
            "requested_quantity": 15.0,
            "urgency": "medium",
        })
        self.client.post("/requests", json={
            "ngo_id": ngo2["id"],
            "food_name": "Bread",
            "requested_quantity": 25.0,
            "urgency": "low",
        })

        # Filter by ngo1
        list_ngo1 = self.client.get(f"/requests?ngo_id={ngo1['id']}")
        self.assertEqual(list_ngo1.status_code, 200)
        self.assertEqual(len(list_ngo1.json()), 1)
        self.assertEqual(list_ngo1.json()[0]["food_category"], "fruits")

        # Filter by status
        list_active = self.client.get("/requests?status=active")
        self.assertEqual(list_active.status_code, 200)
        self.assertEqual(len(list_active.json()), 2)

    def test_cancel_request(self):
        """Test cancelling an active demand request."""
        ngo = self._create_sample_ngo()
        req_res = self.client.post("/requests", json={
            "ngo_id": ngo["id"],
            "food_name": "Cooked Rice",
            "requested_quantity": 20.0,
        })
        req_id = req_res.json()["id"]

        cancel_res = self.client.post(f"/requests/{req_id}/cancel")
        self.assertEqual(cancel_res.status_code, 200)
        self.assertEqual(cancel_res.json()["status"], "cancelled")

    def test_matching_full_fulfillment_against_demand_request(self):
        """Test surplus offer fully fulfilling an NGO demand request."""
        ngo = self._create_sample_ngo("Full Fulfillment Beneficiary", requested_food="cooked_meals")
        req_res = self.client.post("/requests", json={
            "ngo_id": ngo["id"],
            "food_name": "Paneer Butter Masala",
            "requested_quantity": 30.0,
            "urgency": "critical",
        })
        req_id = req_res.json()["id"]

        # Restaurant creates matching offer
        offer_res = self.client.post("/offers", json={
            "food_name": "Paneer Butter Masala",
            "quantity": 30.0,
            "expiry_hours": 6.0,
            "restaurant_location": [12.9716, 77.5946],
            "deadline_hours": 3.0,
        })
        offer_id = offer_res.json()["id"]

        # Run match
        match_res = self.client.post(f"/offers/{offer_id}/match")
        self.assertEqual(match_res.status_code, 200)
        match_data = match_res.json()
        self.assertTrue(match_data["matched"])
        self.assertEqual(match_data["ngo_id"], ngo["id"])
        self.assertEqual(match_data["quantity_matched"], 30.0)

        # Verify request status in DB
        updated_req = self.client.get(f"/requests/{req_id}").json()
        self.assertEqual(updated_req["remaining_quantity"], 0.0)
        self.assertEqual(updated_req["fulfilled_quantity"], 30.0)
        self.assertEqual(updated_req["status"], "fulfilled")

    def test_matching_partial_fulfillment_large_demand_request(self):
        """Test smaller offer partially fulfilling a larger demand request."""
        ngo = self._create_sample_ngo("Large Demand Shelter", requested_food="vegetables", capacity=200.0)
        req_res = self.client.post("/requests", json={
            "ngo_id": ngo["id"],
            "food_name": "Tomatoes",
            "requested_quantity": 50.0,
            "urgency": "high",
        })
        req_id = req_res.json()["id"]

        # Restaurant creates offer for only 20 kg
        offer_res = self.client.post("/offers", json={
            "food_name": "Tomatoes",
            "quantity": 20.0,
            "expiry_hours": 8.0,
            "restaurant_location": [12.9716, 77.5946],
            "deadline_hours": 4.0,
        })
        offer_id = offer_res.json()["id"]

        match_res = self.client.post(f"/offers/{offer_id}/match")
        self.assertEqual(match_res.status_code, 200)
        match_data = match_res.json()
        self.assertTrue(match_data["matched"])
        self.assertEqual(match_data["quantity_matched"], 20.0)

        # Verify request is now partially fulfilled with 30 kg remaining
        updated_req = self.client.get(f"/requests/{req_id}").json()
        self.assertEqual(updated_req["remaining_quantity"], 30.0)
        self.assertEqual(updated_req["fulfilled_quantity"], 20.0)
        self.assertEqual(updated_req["status"], "partially_fulfilled")

    def test_matching_partial_offer_allocation_preserves_surplus(self):
        """Test large offer fulfilling a smaller demand request (50kg offer -> 30kg demand)."""
        ngo = self._create_sample_ngo("Pantry Hub", requested_food="vegetables", capacity=100.0)
        req_res = self.client.post("/requests", json={
            "ngo_id": ngo["id"],
            "food_name": "Fresh Vegetables",
            "requested_quantity": 30.0,
            "urgency": "high",
        })
        req_id = req_res.json()["id"]

        # Restaurant offers 50 kg
        offer_res = self.client.post("/offers", json={
            "food_name": "Fresh Vegetables",
            "quantity": 50.0,
            "expiry_hours": 8.0,
            "restaurant_location": [12.9716, 77.5946],
            "deadline_hours": 4.0,
        })
        offer_id = offer_res.json()["id"]

        match_res = self.client.post(f"/offers/{offer_id}/match")
        self.assertEqual(match_res.status_code, 200)
        match_data = match_res.json()
        self.assertTrue(match_data["matched"])
        self.assertEqual(match_data["quantity_matched"], 30.0)

        # Request is completely fulfilled
        updated_req = self.client.get(f"/requests/{req_id}").json()
        self.assertEqual(updated_req["remaining_quantity"], 0.0)
        self.assertEqual(updated_req["status"], "fulfilled")

    def test_incompatible_food_offer_does_not_fulfill_request(self):
        """Test that offer of different category does not fulfill an incompatible demand request."""
        ngo = self._create_sample_ngo("Bakery Beneficiary", requested_food="bakery,dairy")
        req_res = self.client.post("/requests", json={
            "ngo_id": ngo["id"],
            "food_name": "Bread",
            "requested_quantity": 25.0,
        })
        req_id = req_res.json()["id"]

        # Create offer for meat (incompatible)
        offer_res = self.client.post("/offers", json={
            "food_name": "Chicken Curry",
            "quantity": 25.0,
            "expiry_hours": 4.0,
            "restaurant_location": [12.9716, 77.5946],
        })
        offer_id = offer_res.json()["id"]

        match_res = self.client.post(f"/offers/{offer_id}/match")
        self.assertEqual(match_res.status_code, 200)
        # Should not match
        self.assertFalse(match_res.json()["matched"])

        # Request should remain active with full remaining quantity
        req = self.client.get(f"/requests/{req_id}").json()
        self.assertEqual(req["remaining_quantity"], 25.0)
        self.assertEqual(req["status"], "active")


if __name__ == "__main__":
    unittest.main()
