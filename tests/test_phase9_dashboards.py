"""
Phase 9 Integration Test: Complete Restaurant and NGO Dashboards & E2E Workflow.
"""

import unittest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from api.database import Base, get_db, init_db_tables
from api.main import app


class TestPhase9DashboardIntegration(unittest.TestCase):
    """End-to-end integration test for Phase 9 full dashboard workflow."""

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

    def test_complete_phase9_e2e_workflow(self):
        """
        Tests the full Phase 9 integrated lifecycle:
        Restaurant registration -> login -> location update -> post food offer with auto-classification
        -> NGO registration -> auto trust score -> login -> create food request
        -> AI matching -> AI negotiation -> demand fulfillment -> match inspection.
        """
        # 1. Restaurant Registration & Login
        rest_reg_res = self.client.post("/auth/restaurant/register", json={
            "name": "The Royal Spice",
            "email": "royal_spice@example.com",
            "password": "ChefPassword123",
            "phone": "+15551234567",
            "latitude": 12.9716,
            "longitude": 77.5946,
        })
        self.assertEqual(rest_reg_res.status_code, 201)
        rest_data = rest_reg_res.json()
        rest_id = rest_data["id"]

        rest_login_res = self.client.post("/auth/restaurant/login", json={
            "email": "royal_spice@example.com",
            "password": "ChefPassword123",
        })
        self.assertEqual(rest_login_res.status_code, 200)
        self.assertEqual(rest_login_res.json()["role"], "restaurant")

        # 2. Update Restaurant Location via Map
        loc_res = self.client.put(f"/restaurants/{rest_id}/location", json={
            "latitude": 12.9800,
            "longitude": 77.6000,
        })
        self.assertEqual(loc_res.status_code, 200)
        self.assertEqual(loc_res.json()["latitude"], 12.9800)

        # 3. Automatic Food Classification Check
        classify_res = self.client.post("/classify", json={
            "food_name": "Paneer Butter Masala with Naan",
        })
        self.assertEqual(classify_res.status_code, 200)
        self.assertEqual(classify_res.json()["food_category"], "cooked_meals")

        # 4. Post Food Offer (50 kg cooked meals)
        offer_res = self.client.post("/offers", json={
            "food_name": "Paneer Butter Masala with Naan",
            "quantity": 50.0,
            "expiry_hours": 6.0,
            "restaurant_location": [12.9800, 77.6000],
            "deadline_hours": 3.0,
        })
        self.assertEqual(offer_res.status_code, 201)
        offer_data = offer_res.json()
        offer_id = offer_data["id"]
        self.assertEqual(offer_data["food_category"], "cooked_meals")
        self.assertEqual(offer_data["quantity"], 50.0)

        # 5. NGO Registration & Auto Trust Scoring
        ngo_reg_res = self.client.post("/auth/ngo/register", json={
            "name": "Community Food Shelter",
            "email": "shelter@example.com",
            "password": "ShelterPassword123",
            "phone": "+15559876543",
            "latitude": 12.9850,
            "longitude": 77.6050,
            "max_capacity": 100.0,
            "max_distance_km": 15.0,
            "requested_food_types": "cooked_meals,vegetables",
            "demand": 30.0,
        })
        self.assertEqual(ngo_reg_res.status_code, 201)
        ngo_data = ngo_reg_res.json()
        ngo_id = ngo_data["id"]
        self.assertGreaterEqual(ngo_data["trust_score"], 0.5)

        # 6. NGO Login & Trust Inspection
        ngo_login_res = self.client.post("/auth/ngo/login", json={
            "email": "shelter@example.com",
            "password": "ShelterPassword123",
        })
        self.assertEqual(ngo_login_res.status_code, 200)
        self.assertEqual(ngo_login_res.json()["role"], "ngo")

        trust_res = self.client.get(f"/ngos/{ngo_id}/trust")
        self.assertEqual(trust_res.status_code, 200)
        self.assertIn("profile_completeness", trust_res.json()["factors"])

        # 7. Create NGO Food Demand Request (30 kg Paneer Butter Masala)
        req_res = self.client.post("/requests", json={
            "ngo_id": ngo_id,
            "food_name": "Paneer Butter Masala",
            "requested_quantity": 30.0,
            "urgency": "critical",
        })
        self.assertEqual(req_res.status_code, 201)
        req_data = req_res.json()
        req_id = req_data["id"]
        self.assertEqual(req_data["status"], "active")
        self.assertEqual(req_data["remaining_quantity"], 30.0)

        # 8. Run AI Matching & AI Negotiation on the Surplus Offer
        match_res = self.client.post(f"/offers/{offer_id}/match")
        self.assertEqual(match_res.status_code, 200)
        match_result = match_res.json()

        self.assertTrue(match_result["matched"])
        self.assertEqual(match_result["ngo_id"], ngo_id)
        self.assertEqual(match_result["decision_method"], "ai")
        self.assertIsNotNone(match_result["match_score"])
        self.assertIsNotNone(match_result["explanation"])
        self.assertEqual(match_result["quantity_matched"], 30.0)

        # 9. Verify NGO Request Fulfillment Status
        updated_req = self.client.get(f"/requests/{req_id}").json()
        self.assertEqual(updated_req["remaining_quantity"], 0.0)
        self.assertEqual(updated_req["fulfilled_quantity"], 30.0)
        self.assertEqual(updated_req["status"], "fulfilled")

        # 10. Verify Unauthorized / Authentication Boundaries
        bad_login = self.client.post("/auth/restaurant/login", json={
            "email": "royal_spice@example.com",
            "password": "WrongPassword",
        })
        self.assertEqual(bad_login.status_code, 401)

        dup_reg = self.client.post("/auth/restaurant/register", json={
            "name": "Duplicate",
            "email": "royal_spice@example.com",
            "password": "Pass",
            "latitude": 12.97,
            "longitude": 77.58,
        })
        self.assertEqual(dup_reg.status_code, 400)


if __name__ == "__main__":
    unittest.main()
