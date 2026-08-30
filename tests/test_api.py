"""Unit and integration tests for the FastAPI backend API with SQLite persistence (Step 35, Step 36, Step 37, Step 39)."""

import os
import unittest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from api.database import Base, get_db
from api.main import app
import api.repository as repository
from api.schemas import OfferCreate, NGOCreate

# Use isolated temporary SQLite database for testing
TEST_DB_FILE = os.path.abspath(os.path.join(os.path.dirname(__file__), "test_food_redistribution.db"))
SQLALCHEMY_TEST_DATABASE_URL = f"sqlite:///{TEST_DB_FILE}"

test_engine = create_engine(
    SQLALCHEMY_TEST_DATABASE_URL,
    connect_args={"check_same_thread": False},
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=test_engine)


def override_get_db():
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()


app.dependency_overrides[get_db] = override_get_db


class TestBackendAPI(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        Base.metadata.create_all(bind=test_engine)

    @classmethod
    def tearDownClass(cls):
        Base.metadata.drop_all(bind=test_engine)
        test_engine.dispose()
        if os.path.exists(TEST_DB_FILE):
            try:
                os.remove(TEST_DB_FILE)
            except PermissionError:
                pass

    def setUp(self):
        # Recreate tables per test for isolation
        Base.metadata.drop_all(bind=test_engine)
        Base.metadata.create_all(bind=test_engine)
        self.client = TestClient(app)

    def test_health_check(self):
        response = self.client.get("/health")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"status": "ok", "service": "food_redistribution_api"})

    def test_create_valid_offer(self):
        payload = {
            "food_type": "cooked_meals",
            "quantity": 45.0,
            "expiry_hours": 6.0,
            "restaurant_location": [12.97, 77.58],
            "deadline_hours": 3.0,
        }
        response = self.client.post("/offers", json=payload)
        self.assertEqual(response.status_code, 201)
        data = response.json()
        self.assertEqual(data["id"], 1)
        self.assertEqual(data["food_type"], "cooked_meals")
        self.assertEqual(data["quantity"], 45.0)
        self.assertEqual(data["expiry_hours"], 6.0)
        self.assertEqual(data["restaurant_location"], [12.97, 77.58])
        self.assertEqual(data["deadline_hours"], 3.0)
        self.assertIn("created_at", data)

    def test_create_invalid_offer_quantity(self):
        payload = {
            "food_type": "cooked_meals",
            "quantity": -10.0,
            "expiry_hours": 6.0,
            "restaurant_location": [12.97, 77.58],
        }
        response = self.client.post("/offers", json=payload)
        self.assertEqual(response.status_code, 422)

    def test_get_existing_offer(self):
        payload = {
            "food_type": "bakery",
            "quantity": 15.0,
            "expiry_hours": 12.0,
            "restaurant_location": [12.95, 77.60],
            "deadline_hours": 4.0,
        }
        create_res = self.client.post("/offers", json=payload)
        self.assertEqual(create_res.status_code, 201)
        offer_id = create_res.json()["id"]

        get_res = self.client.get(f"/offers/{offer_id}")
        self.assertEqual(get_res.status_code, 200)
        data = get_res.json()
        self.assertEqual(data["id"], offer_id)
        self.assertEqual(data["food_type"], "bakery")
        self.assertEqual(data["quantity"], 15.0)

    def test_get_nonexistent_offer(self):
        response = self.client.get("/offers/999")
        self.assertEqual(response.status_code, 404)
        self.assertIn("not found", response.json()["detail"].lower())

    def test_sqlite_persistence_across_sessions(self):
        # 1. Create offer via Session 1
        db1 = TestingSessionLocal()
        offer_in = OfferCreate(
            food_type="dairy",
            quantity=25.0,
            expiry_hours=5.0,
            restaurant_location=(12.91, 77.62),
            deadline_hours=2.5,
        )
        created_offer = repository.create_offer(db1, offer_in)
        saved_id = created_offer.id
        db1.close()  # Close Session 1

        # 2. Query offer via Session 2 to verify SQLite disk/memory persistence
        db2 = TestingSessionLocal()
        retrieved = repository.get_offer(db2, saved_id)
        self.assertIsNotNone(retrieved)
        self.assertEqual(retrieved.id, saved_id)
        self.assertEqual(retrieved.food_type, "dairy")
        self.assertEqual(retrieved.quantity, 25.0)
        self.assertEqual(retrieved.restaurant_location, (12.91, 77.62))
        db2.close()

    # ============ NGO Tests (Step 36) ============

    def test_create_valid_ngo(self):
        """Test creating a valid NGO and persisting to SQLite."""
        payload = {
            "name": "Food For All NGO",
            "latitude": 12.97,
            "longitude": 77.58,
            "trust_score": 0.75,
            "max_distance_km": 15.0,
            "max_capacity": 100.0,
            "requested_food_types": "vegetables,dairy",
            "demand": 50.0,
        }
        response = self.client.post("/ngos", json=payload)
        self.assertEqual(response.status_code, 201)
        data = response.json()
        self.assertEqual(data["id"], 1)
        self.assertEqual(data["name"], "Food For All NGO")
        self.assertEqual(data["latitude"], 12.97)
        self.assertEqual(data["longitude"], 77.58)
        self.assertEqual(data["trust_score"], 0.75)
        self.assertEqual(data["max_distance_km"], 15.0)
        self.assertEqual(data["max_capacity"], 100.0)
        self.assertEqual(data["current_load"], 0.0)
        self.assertEqual(data["requested_food_types"], "vegetables,dairy")
        self.assertEqual(data["demand"], 50.0)
        self.assertIn("created_at", data)

    def test_create_ngo_with_defaults(self):
        """Test creating NGO with default values for optional fields."""
        payload = {
            "name": "Basic NGO",
            "latitude": 13.0,
            "longitude": 77.5,
        }
        response = self.client.post("/ngos", json=payload)
        self.assertEqual(response.status_code, 201)
        data = response.json()
        self.assertEqual(data["name"], "Basic NGO")
        self.assertGreaterEqual(data["trust_score"], 0.0)
        self.assertLessEqual(data["trust_score"], 1.0)
        self.assertEqual(data["max_distance_km"], 15.0)
        self.assertEqual(data["max_capacity"], 100.0)
        self.assertEqual(data["current_load"], 0.0)
        self.assertEqual(data["requested_food_types"], "")
        self.assertEqual(data["demand"], 30.0)

    def test_create_ngo_invalid_latitude(self):
        """Test rejecting NGO with invalid latitude."""
        payload = {
            "name": "Invalid NGO",
            "latitude": 95.0,  # Out of valid range [-90, 90]
            "longitude": 77.58,
        }
        response = self.client.post("/ngos", json=payload)
        self.assertEqual(response.status_code, 422)

    def test_create_ngo_invalid_longitude(self):
        """Test rejecting NGO with invalid longitude."""
        payload = {
            "name": "Invalid NGO",
            "latitude": 12.97,
            "longitude": 195.0,  # Out of valid range [-180, 180]
        }
        response = self.client.post("/ngos", json=payload)
        self.assertEqual(response.status_code, 422)

    def test_create_ngo_invalid_trust_score(self):
        """Test rejecting NGO with invalid trust score."""
        payload = {
            "name": "Invalid NGO",
            "latitude": 12.97,
            "longitude": 77.58,
            "trust_score": 1.5,  # Out of valid range [0.0, 1.0]
        }
        response = self.client.post("/ngos", json=payload)
        self.assertEqual(response.status_code, 422)

    def test_get_existing_ngo(self):
        """Test retrieving an existing NGO by ID."""
        payload = {
            "name": "Test NGO",
            "latitude": 12.95,
            "longitude": 77.60,
            "trust_score": 0.8,
        }
        create_res = self.client.post("/ngos", json=payload)
        self.assertEqual(create_res.status_code, 201)
        ngo_id = create_res.json()["id"]

        get_res = self.client.get(f"/ngos/{ngo_id}")
        self.assertEqual(get_res.status_code, 200)
        data = get_res.json()
        self.assertEqual(data["id"], ngo_id)
        self.assertEqual(data["name"], "Test NGO")
        self.assertEqual(data["latitude"], 12.95)
        self.assertEqual(data["longitude"], 77.60)
        self.assertEqual(data["trust_score"], 0.8)

    def test_get_nonexistent_ngo(self):
        """Test retrieving a nonexistent NGO returns 404."""
        response = self.client.get("/ngos/999")
        self.assertEqual(response.status_code, 404)
        self.assertIn("not found", response.json()["detail"].lower())

    def test_list_ngos_empty(self):
        """Test listing NGOs when none exist."""
        response = self.client.get("/ngos")
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data, [])

    def test_list_ngos_multiple(self):
        """Test listing multiple NGOs."""
        ngo1 = {
            "name": "NGO 1",
            "latitude": 12.97,
            "longitude": 77.58,
            "demand": 30.0,
        }
        ngo2 = {
            "name": "NGO 2",
            "latitude": 12.95,
            "longitude": 77.60,
            "demand": 50.0,
        }
        self.client.post("/ngos", json=ngo1)
        self.client.post("/ngos", json=ngo2)

        response = self.client.get("/ngos")
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(len(data), 2)
        self.assertEqual(data[0]["name"], "NGO 1")
        self.assertEqual(data[1]["name"], "NGO 2")

    def test_ngo_sqlite_persistence_across_sessions(self):
        """Test NGO persistence across database sessions (Step 36)."""
        # 1. Create NGO via Session 1
        db1 = TestingSessionLocal()
        ngo_in = NGOCreate(
            name="Persistent NGO",
            latitude=13.0,
            longitude=77.5,
            trust_score=0.85,
            max_distance_km=20.0,
            max_capacity=150.0,
            requested_food_types="cooked_meals",
            demand=40.0,
        )
        created_ngo = repository.create_ngo(db1, ngo_in)
        saved_id = created_ngo.id
        db1.close()  # Close Session 1

        # 2. Query NGO via Session 2 to verify SQLite disk/memory persistence
        db2 = TestingSessionLocal()
        retrieved = repository.get_ngo(db2, saved_id)
        self.assertIsNotNone(retrieved)
        self.assertEqual(retrieved.id, saved_id)
        self.assertEqual(retrieved.name, "Persistent NGO")
        self.assertEqual(retrieved.latitude, 13.0)
        self.assertEqual(retrieved.longitude, 77.5)
        self.assertEqual(retrieved.trust_score, 0.85)
        self.assertEqual(retrieved.max_distance_km, 20.0)
        self.assertEqual(retrieved.max_capacity, 150.0)
        self.assertEqual(retrieved.current_load, 0.0)
        self.assertEqual(retrieved.requested_food_types, "cooked_meals")
        self.assertEqual(retrieved.demand, 40.0)
        db2.close()

    def test_offers_and_ngos_coexist(self):
        """Test that existing offer API still works alongside NGO API."""
        # Create an offer
        offer_payload = {
            "food_type": "vegetables",
            "quantity": 30.0,
            "expiry_hours": 8.0,
            "restaurant_location": [12.97, 77.58],
            "deadline_hours": 3.0,
        }
        offer_res = self.client.post("/offers", json=offer_payload)
        self.assertEqual(offer_res.status_code, 201)
        offer_id = offer_res.json()["id"]

        # Create an NGO
        ngo_payload = {
            "name": "Food For All",
            "latitude": 12.97,
            "longitude": 77.58,
        }
        ngo_res = self.client.post("/ngos", json=ngo_payload)
        self.assertEqual(ngo_res.status_code, 201)
        ngo_id = ngo_res.json()["id"]

        # Verify both exist
        offer_get = self.client.get(f"/offers/{offer_id}")
        self.assertEqual(offer_get.status_code, 200)
        self.assertEqual(offer_get.json()["id"], offer_id)

        ngo_get = self.client.get(f"/ngos/{ngo_id}")
        self.assertEqual(ngo_get.status_code, 200)
        self.assertEqual(ngo_get.json()["id"], ngo_id)

    # ============ Matching Tests (Step 37) ============

    def test_match_nonexistent_offer_returns_404(self):
        """Test that matching a nonexistent offer returns 404."""
        response = self.client.post("/offers/999/match")
        self.assertEqual(response.status_code, 404)
        self.assertIn("not found", response.json()["detail"].lower())

    def test_match_offer_with_no_feasible_ngo(self):
        """Test matching when no NGO is feasible (no NGOs exist)."""
        offer_payload = {
            "food_type": "vegetables",
            "quantity": 30.0,
            "expiry_hours": 8.0,
            "restaurant_location": [12.97, 77.58],
        }
        offer_res = self.client.post("/offers", json=offer_payload)
        offer_id = offer_res.json()["id"]

        response = self.client.post(f"/offers/{offer_id}/match")
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data["offer_id"], offer_id)
        self.assertFalse(data["matched"])
        self.assertEqual(data["reason"], "no_feasible_ngo")

    def test_match_expired_offer(self):
        """Test that matching an expired offer returns unmatched."""
        from datetime import datetime, timezone, timedelta
        
        # Create an offer with old created_at timestamp directly in DB (expired by now)
        db = TestingSessionLocal()
        from api.models import OfferModel
        db_offer = OfferModel(
            food_type="vegetables",
            quantity=30.0,
            expiry_hours=1.0,
            restaurant_lat=12.97,
            restaurant_lng=77.58,
            deadline_hours=3.0,
            created_at=datetime.now(timezone.utc) - timedelta(hours=2),  # Expired 1 hour ago
        )
        db.add(db_offer)
        db.commit()
        db.refresh(db_offer)
        offer_id = db_offer.id
        db.close()

        response = self.client.post(f"/offers/{offer_id}/match")
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertFalse(data["matched"])
        self.assertEqual(data["reason"], "offer_expired")

    def test_match_offer_with_incompatible_food_type(self):
        """Test that NGO requesting different food type is filtered out."""
        # Create offer with vegetables
        offer_payload = {
            "food_type": "vegetables",
            "quantity": 30.0,
            "expiry_hours": 8.0,
            "restaurant_location": [12.97, 77.58],
        }
        offer_res = self.client.post("/offers", json=offer_payload)
        offer_id = offer_res.json()["id"]

        # Create NGO that only wants dairy
        ngo_payload = {
            "name": "Dairy NGO",
            "latitude": 12.97,
            "longitude": 77.58,
            "requested_food_types": "dairy",
        }
        self.client.post("/ngos", json=ngo_payload)

        response = self.client.post(f"/offers/{offer_id}/match")
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertFalse(data["matched"])
        self.assertEqual(data["reason"], "no_feasible_ngo")

    def test_match_offer_with_insufficient_capacity(self):
        """Test that NGO without enough capacity is filtered out."""
        # Create offer with 100 kg
        offer_payload = {
            "food_type": "vegetables",
            "quantity": 100.0,
            "expiry_hours": 8.0,
            "restaurant_location": [12.97, 77.58],
        }
        offer_res = self.client.post("/offers", json=offer_payload)
        offer_id = offer_res.json()["id"]

        # Create NGO with capacity 50 kg
        ngo_payload = {
            "name": "Small NGO",
            "latitude": 12.97,
            "longitude": 77.58,
            "max_capacity": 50.0,
        }
        self.client.post("/ngos", json=ngo_payload)

        response = self.client.post(f"/offers/{offer_id}/match")
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertFalse(data["matched"])
        self.assertEqual(data["reason"], "no_feasible_ngo")

    def test_successful_match_single_feasible_ngo(self):
        """Test successful matching with one feasible NGO."""
        # Create offer
        offer_payload = {
            "food_type": "vegetables",
            "quantity": 30.0,
            "expiry_hours": 8.0,
            "restaurant_location": [12.97, 77.58],
        }
        offer_res = self.client.post("/offers", json=offer_payload)
        offer_id = offer_res.json()["id"]

        # Create feasible NGO at same location
        ngo_payload = {
            "name": "Feasible NGO",
            "latitude": 12.97,
            "longitude": 77.58,
            "trust_score": 0.8,
            "max_distance_km": 15.0,
            "max_capacity": 100.0,
        }
        ngo_res = self.client.post("/ngos", json=ngo_payload)
        ngo_id = ngo_res.json()["id"]

        response = self.client.post(f"/offers/{offer_id}/match")
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data["offer_id"], offer_id)
        self.assertTrue(data["matched"])
        self.assertEqual(data["ngo_id"], ngo_id)
        self.assertEqual(data["ngo_name"], "Feasible NGO")
        self.assertIsNotNone(data["confidence_score"])
        self.assertIsNotNone(data["distance_km"])
        self.assertIsNotNone(data["quantity_matched"])
        self.assertEqual(data["distance_km"], 0.0)  # Same location

    def test_match_selects_higher_confidence_ngo(self):
        """Test that matching selects NGO with higher confidence score."""
        # Create offer
        offer_payload = {
            "food_type": "vegetables",
            "quantity": 30.0,
            "expiry_hours": 8.0,
            "restaurant_location": [12.97, 77.58],
        }
        offer_res = self.client.post("/offers", json=offer_payload)
        offer_id = offer_res.json()["id"]

        # Create NGO 1 with low trust score (at same location for distance advantage)
        ngo1_payload = {
            "name": "Low Trust NGO",
            "latitude": 12.97,
            "longitude": 77.58,
            "trust_score": 0.3,
            "max_distance_km": 15.0,
            "max_capacity": 100.0,
        }
        ngo1_res = self.client.post("/ngos", json=ngo1_payload)

        # Create NGO 2 with higher trust score (slight distance away but better trust)
        ngo2_payload = {
            "name": "High Trust NGO",
            "latitude": 12.97,
            "longitude": 77.59,  # ~1 km away
            "trust_score": 0.9,
            "max_distance_km": 15.0,
            "max_capacity": 100.0,
        }
        ngo2_res = self.client.post("/ngos", json=ngo2_payload)
        ngo2_id = ngo2_res.json()["id"]

        response = self.client.post(f"/offers/{offer_id}/match")
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertTrue(data["matched"])
        # Should select the NGO with higher confidence (higher trust beats small distance penalty)
        self.assertEqual(data["ngo_id"], ngo2_id)
        self.assertEqual(data["ngo_name"], "High Trust NGO")

    def test_match_with_multiple_feasible_ngos_picks_best(self):
        """Test matching with multiple feasible NGOs picks the one with highest confidence."""
        # Create offer
        offer_payload = {
            "food_type": "vegetables",
            "quantity": 50.0,
            "expiry_hours": 8.0,
            "restaurant_location": [12.97, 77.58],
        }
        offer_res = self.client.post("/offers", json=offer_payload)
        offer_id = offer_res.json()["id"]

        # Create 3 feasible NGOs with different confidence scores
        ngo1_payload = {
            "name": "NGO 1 - Medium",
            "latitude": 12.97,
            "longitude": 77.58,
            "trust_score": 0.5,
            "max_distance_km": 15.0,
            "max_capacity": 100.0,
        }
        self.client.post("/ngos", json=ngo1_payload)

        ngo2_payload = {
            "name": "NGO 2 - Low",
            "latitude": 12.97,
            "longitude": 77.58,
            "trust_score": 0.3,
            "max_distance_km": 15.0,
            "max_capacity": 100.0,
        }
        self.client.post("/ngos", json=ngo2_payload)

        ngo3_payload = {
            "name": "NGO 3 - High",
            "latitude": 12.97,
            "longitude": 77.58,
            "trust_score": 0.9,
            "max_distance_km": 15.0,
            "max_capacity": 100.0,
        }
        ngo3_res = self.client.post("/ngos", json=ngo3_payload)
        ngo3_id = ngo3_res.json()["id"]

        response = self.client.post(f"/offers/{offer_id}/match")
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertTrue(data["matched"])
        # Should select NGO 3 with highest confidence
        self.assertEqual(data["ngo_id"], ngo3_id)
        self.assertEqual(data["ngo_name"], "NGO 3 - High")

    def test_match_respects_distance_constraint(self):
        """Test that NGO beyond max_distance is filtered out."""
        # Create offer
        offer_payload = {
            "food_type": "vegetables",
            "quantity": 30.0,
            "expiry_hours": 8.0,
            "restaurant_location": [12.97, 77.58],
        }
        offer_res = self.client.post("/offers", json=offer_payload)
        offer_id = offer_res.json()["id"]

        # Create NGO very far away (different lat/lon, likely >15km away)
        ngo_payload = {
            "name": "Distant NGO",
            "latitude": 13.1,  # ~10km away in latitude
            "longitude": 77.8,  # ~15km away in longitude
            "trust_score": 0.9,
            "max_distance_km": 5.0,  # Only 5km max distance
            "max_capacity": 100.0,
        }
        self.client.post("/ngos", json=ngo_payload)

        response = self.client.post(f"/offers/{offer_id}/match")
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertFalse(data["matched"])
        self.assertEqual(data["reason"], "no_feasible_ngo")

    def test_match_result_returned_for_offer_get_endpoint_unchanged(self):
        """Test that offering GET endpoint still works after matching tests."""
        offer_payload = {
            "food_type": "cooked_meals",
            "quantity": 40.0,
            "expiry_hours": 6.0,
            "restaurant_location": [12.95, 77.60],
        }
        offer_res = self.client.post("/offers", json=offer_payload)
        offer_id = offer_res.json()["id"]

        # GET offer should still work
        get_res = self.client.get(f"/offers/{offer_id}")
        self.assertEqual(get_res.status_code, 200)
        data = get_res.json()
        self.assertEqual(data["id"], offer_id)
        self.assertEqual(data["food_type"], "cooked_meals")
        self.assertEqual(data["quantity"], 40.0)

    # ============ End-to-End Integration Test (Step 38) ============

    def test_end_to_end_local_workflow_creates_and_matches_offers_to_ngos(self):
        """
        Comprehensive end-to-end test verifying the complete local API workflow:
        1. Create multiple NGOs with different characteristics (trust scores, locations, capacity).
        2. Create one food offer at a known restaurant location.
        3. Call the match endpoint to run the confidence-ranked matching pipeline.
        4. Verify that the NGO with the expected highest confidence score is selected.
        
        This test confirms:
        - SQLite persistence works (NGOs and offers are retrieved from DB)
        - Filtering logic works (only feasible NGOs are considered)
        - Confidence scoring works (NGOs ranked by trust/distance/quantity)
        - Negotiation pipeline works (selection based on capacity and feasibility)
        - The existing core matching algorithm is used end-to-end
        """
        # ========== Step 1: Create multiple NGOs with different profiles ==========
        
        # NGO A: Low trust (0.3), same location as restaurant, high capacity
        ngo_a_payload = {
            "name": "NGO A - Low Trust Same Location",
            "latitude": 12.97,
            "longitude": 77.58,
            "trust_score": 0.3,
            "max_distance_km": 20.0,
            "max_capacity": 200.0,
            "requested_food_types": "vegetables",
        }
        ngo_a_res = self.client.post("/ngos", json=ngo_a_payload)
        self.assertEqual(ngo_a_res.status_code, 201)
        ngo_a_id = ngo_a_res.json()["id"]
        ngo_a_name = ngo_a_res.json()["name"]

        # NGO B: Medium trust (0.6), close to restaurant, decent capacity
        ngo_b_payload = {
            "name": "NGO B - Medium Trust Close",
            "latitude": 12.98,
            "longitude": 77.59,
            "trust_score": 0.6,
            "max_distance_km": 15.0,
            "max_capacity": 150.0,
            "requested_food_types": "vegetables,dairy",
        }
        ngo_b_res = self.client.post("/ngos", json=ngo_b_payload)
        self.assertEqual(ngo_b_res.status_code, 201)
        ngo_b_id = ngo_b_res.json()["id"]
        ngo_b_name = ngo_b_res.json()["name"]

        # NGO C: High trust (0.9), same location as restaurant, high capacity
        # This should be selected: highest trust score + zero distance
        ngo_c_payload = {
            "name": "NGO C - High Trust Same Location",
            "latitude": 12.97,
            "longitude": 77.58,
            "trust_score": 0.9,
            "max_distance_km": 20.0,
            "max_capacity": 200.0,
            "requested_food_types": "vegetables",
        }
        ngo_c_res = self.client.post("/ngos", json=ngo_c_payload)
        self.assertEqual(ngo_c_res.status_code, 201)
        ngo_c_id = ngo_c_res.json()["id"]
        ngo_c_name = ngo_c_res.json()["name"]

        # NGO D: Very high trust (0.95) but far away (distance penalty)
        ngo_d_payload = {
            "name": "NGO D - Very High Trust Far Away",
            "latitude": 13.05,
            "longitude": 77.70,
            "trust_score": 0.95,
            "max_distance_km": 30.0,
            "max_capacity": 100.0,
            "requested_food_types": "vegetables",
        }
        ngo_d_res = self.client.post("/ngos", json=ngo_d_payload)
        self.assertEqual(ngo_d_res.status_code, 201)
        ngo_d_id = ngo_d_res.json()["id"]
        ngo_d_name = ngo_d_res.json()["name"]

        # Verify all 4 NGOs were created
        list_res = self.client.get("/ngos")
        self.assertEqual(list_res.status_code, 200)
        ngos = list_res.json()
        self.assertEqual(len(ngos), 4)

        # ========== Step 2: Create one food offer ==========
        
        offer_payload = {
            "food_type": "vegetables",
            "quantity": 50.0,
            "expiry_hours": 6.0,
            "restaurant_location": [12.97, 77.58],  # Same as NGO A and NGO C
            "deadline_hours": 3.0,
        }
        offer_res = self.client.post("/offers", json=offer_payload)
        self.assertEqual(offer_res.status_code, 201)
        offer_id = offer_res.json()["id"]
        offer_data = offer_res.json()

        # Verify offer was persisted correctly
        self.assertEqual(offer_data["food_type"], "vegetables")
        self.assertEqual(offer_data["quantity"], 50.0)
        self.assertEqual(offer_data["restaurant_location"], [12.97, 77.58])

        # ========== Step 3: Call the match endpoint ==========
        
        match_res = self.client.post(f"/offers/{offer_id}/match")
        self.assertEqual(match_res.status_code, 200)
        match_result = match_res.json()

        # ========== Step 4: Verify expected NGO was selected ==========
        
        # Confirm a match was found
        self.assertTrue(match_result["matched"], "A match should be found with feasible NGOs")
        self.assertEqual(match_result["offer_id"], offer_id)

        # Verify NGO C was selected (highest trust + zero distance)
        # Confidence formula: trust_score * 0.4 + distance_score * 0.4 + quantity_score * 0.2
        # NGO C: 0.9 * 0.4 + 1.0 * 0.4 + (50/100) * 0.2 = 0.36 + 0.4 + 0.1 = 0.86
        # NGO A: 0.3 * 0.4 + 1.0 * 0.4 + (50/100) * 0.2 = 0.12 + 0.4 + 0.1 = 0.62
        # NGO B: 0.6 * 0.4 + less_distance * 0.4 + (50/100) * 0.2 = 0.24 + ~0.36 + 0.1 = ~0.70
        # NGO D: 0.95 * 0.4 + reduced_distance * 0.4 + (50/100) * 0.2 = 0.38 + reduced + 0.1 = less than C
        
        self.assertEqual(match_result["ngo_id"], ngo_c_id,
                        f"Expected NGO C (id={ngo_c_id}) to be selected, but got {match_result['ngo_id']}")
        self.assertEqual(match_result["ngo_name"], ngo_c_name)

        # Verify matching metadata
        self.assertIsNotNone(match_result["confidence_score"],
                            "Confidence score should be calculated")
        self.assertGreater(match_result["confidence_score"], 0.5,
                          "Confidence score should be reasonably high")
        self.assertEqual(match_result["distance_km"], 0.0,
                        "Distance should be 0 km (same location)")
        self.assertEqual(match_result["quantity_matched"], 50.0,
                        "Full quantity should be accepted")
        self.assertIn(match_result["reason"], ["accepted", "partial_accepted", "full_acceptance"],
                     "Reason should indicate successful negotiation")

        # ========== Verification: Query the database to confirm persistence ==========
        
        # Verify we can retrieve the matched NGO from the database
        ngo_get = self.client.get(f"/ngos/{ngo_c_id}")
        self.assertEqual(ngo_get.status_code, 200)
        ngo_data = ngo_get.json()
        self.assertEqual(ngo_data["name"], "NGO C - High Trust Same Location")
        self.assertEqual(ngo_data["trust_score"], 0.9)
        self.assertEqual(ngo_data["latitude"], 12.97)
        self.assertEqual(ngo_data["longitude"], 77.58)

        # Verify we can retrieve the offer from the database
        offer_get = self.client.get(f"/offers/{offer_id}")
        self.assertEqual(offer_get.status_code, 200)
        offer_get_data = offer_get.json()
        self.assertEqual(offer_get_data["food_type"], "vegetables")
        self.assertEqual(offer_get_data["quantity"], 50.0)

    # ============ UI Tests (Step 39) ============

    def test_ui_homepage_loads(self):
        """Test that GET / serves the minimal browser-based demo UI."""
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.headers["content-type"], "text/html; charset=utf-8")

    def test_ui_role_selection_page_loads(self):
        """Test that GET / serves the role selection page."""
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.headers["content-type"], "text/html; charset=utf-8")
        html = response.text
        self.assertIn("Food Redistribution System", html)
        self.assertIn("Select your role to proceed", html)
        self.assertIn("/restaurant/login", html)
        self.assertIn("/ngo/login", html)
        self.assertIn("/logistics/login", html)

    def test_ui_restaurant_routes(self):
        """Test GET /restaurant/login and GET /restaurant."""
        login_res = self.client.get("/restaurant/login")
        self.assertEqual(login_res.status_code, 200)
        self.assertIn("Restaurant Login", login_res.text)

        dash_res = self.client.get("/restaurant")
        self.assertEqual(dash_res.status_code, 200)
        self.assertIn("Restaurant Portal", dash_res.text)

    def test_ui_ngo_routes(self):
        """Test GET /ngo/login and GET /ngo."""
        login_res = self.client.get("/ngo/login")
        self.assertEqual(login_res.status_code, 200)
        self.assertIn("NGO Login", login_res.text)

        dash_res = self.client.get("/ngo")
        self.assertEqual(dash_res.status_code, 200)
        self.assertIn("NGO Portal", dash_res.text)

    def test_ui_logistics_routes(self):
        """Test GET /logistics/login and GET /logistics."""
        login_res = self.client.get("/logistics/login")
        self.assertEqual(login_res.status_code, 200)
        self.assertIn("Logistics Login", login_res.text)

        dash_res = self.client.get("/logistics")
        self.assertEqual(dash_res.status_code, 200)
        self.assertIn("Logistics Dashboard", dash_res.text)

    def test_list_offers_endpoint_exists(self):
        """Test that GET /offers endpoint works for listing offers (used by UI)."""
        # Create an offer
        offer_payload = {
            "food_type": "vegetables",
            "quantity": 30.0,
            "expiry_hours": 8.0,
            "restaurant_location": [12.97, 77.58],
        }
        create_res = self.client.post("/offers", json=offer_payload)
        self.assertEqual(create_res.status_code, 201)

        # List all offers
        response = self.client.get("/offers")
        self.assertEqual(response.status_code, 200)
        offers = response.json()
        self.assertIsInstance(offers, list)
        self.assertEqual(len(offers), 1)
        self.assertEqual(offers[0]["food_type"], "vegetables")
        self.assertEqual(offers[0]["quantity"], 30.0)

    def test_ui_api_endpoints_all_work_together(self):
        """Test that all API endpoints work together as used by the UI."""
        # 1. Create NGO via API
        ngo_payload = {
            "name": "Test NGO",
            "latitude": 12.97,
            "longitude": 77.58,
            "trust_score": 0.8,
        }
        ngo_res = self.client.post("/ngos", json=ngo_payload)
        self.assertEqual(ngo_res.status_code, 201)

        # 2. Create offer via API
        offer_payload = {
            "food_type": "vegetables",
            "quantity": 50.0,
            "expiry_hours": 6.0,
            "restaurant_location": [12.97, 77.58],
        }
        offer_res = self.client.post("/offers", json=offer_payload)
        self.assertEqual(offer_res.status_code, 201)
        offer_id = offer_res.json()["id"]

        # 3. List NGOs (UI calls this)
        ngos_res = self.client.get("/ngos")
        self.assertEqual(ngos_res.status_code, 200)
        self.assertEqual(len(ngos_res.json()), 1)

        # 4. List offers (UI calls this)
        offers_res = self.client.get("/offers")
        self.assertEqual(offers_res.status_code, 200)
        self.assertEqual(len(offers_res.json()), 1)

        # 5. Match offer (UI calls this)
        match_res = self.client.post(f"/offers/{offer_id}/match")
        self.assertEqual(match_res.status_code, 200)
        match_data = match_res.json()
        self.assertTrue(match_data["matched"])

    def test_cors_headers_allowed(self):
        """Test that CORS headers allow requests from local origins (127.0.0.1 / localhost)."""
        response = self.client.options(
            "/offers",
            headers={
                "Origin": "http://127.0.0.1:8001",
                "Access-Control-Request-Method": "POST",
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.headers.get("access-control-allow-origin"), "http://127.0.0.1:8001")

    # ============ Phase 2: Authentication Tests ============

    def test_restaurant_registration_success(self):
        """Test registering a new restaurant account successfully."""
        payload = {
            "name": "Tasty Bistro",
            "email": "bistro@example.com",
            "password": "securepassword123",
            "phone": "+1987654321",
            "latitude": 12.95,
            "longitude": 77.60,
        }
        response = self.client.post("/auth/restaurant/register", json=payload)
        self.assertEqual(response.status_code, 201)
        data = response.json()
        self.assertEqual(data["name"], "Tasty Bistro")
        self.assertEqual(data["email"], "bistro@example.com")
        self.assertEqual(data["phone"], "+1987654321")
        self.assertNotIn("password", data)
        self.assertNotIn("password_hash", data)

    def test_restaurant_registration_duplicate_email(self):
        """Test that registering duplicate restaurant email returns 400."""
        payload = {
            "name": "Bistro A",
            "email": "dup@bistro.com",
            "password": "pass",
            "latitude": 12.95,
            "longitude": 77.60,
        }
        res1 = self.client.post("/auth/restaurant/register", json=payload)
        self.assertEqual(res1.status_code, 201)

        res2 = self.client.post("/auth/restaurant/register", json=payload)
        self.assertEqual(res2.status_code, 400)
        self.assertIn("already exists", res2.json()["detail"].lower())

    def test_restaurant_login_valid_credentials(self):
        """Test authenticating a restaurant with valid email and password."""
        reg_payload = {
            "name": "Bistro Login Test",
            "email": "login@bistro.com",
            "password": "mypassword",
            "latitude": 12.95,
            "longitude": 77.60,
        }
        self.client.post("/auth/restaurant/register", json=reg_payload)

        login_payload = {
            "email": "login@bistro.com",
            "password": "mypassword",
        }
        res = self.client.post("/auth/restaurant/login", json=login_payload)
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertTrue(data["success"])
        self.assertEqual(data["name"], "Bistro Login Test")
        self.assertEqual(data["role"], "restaurant")

    def test_restaurant_login_invalid_credentials(self):
        """Test that invalid password or non-existent email returns 401."""
        reg_payload = {
            "name": "Bistro Bad Login",
            "email": "user@bistro.com",
            "password": "correctpassword",
            "latitude": 12.95,
            "longitude": 77.60,
        }
        self.client.post("/auth/restaurant/register", json=reg_payload)

        # Wrong password
        res1 = self.client.post("/auth/restaurant/login", json={"email": "user@bistro.com", "password": "wrongpassword"})
        self.assertEqual(res1.status_code, 401)

        # Non-existent email
        res2 = self.client.post("/auth/restaurant/login", json={"email": "nonexistent@bistro.com", "password": "correctpassword"})
        self.assertEqual(res2.status_code, 401)

    def test_ngo_registration_success(self):
        """Test registering a new NGO account with auth credentials."""
        payload = {
            "name": "Hope Foundation",
            "email": "contact@hope.org",
            "password": "ngopassword123",
            "phone": "+1122334455",
            "latitude": 12.98,
            "longitude": 77.59,
            "trust_score": 0.8,
            "max_capacity": 150.0,
            "requested_food_types": "vegetables,cooked_meals",
        }
        response = self.client.post("/auth/ngo/register", json=payload)
        self.assertEqual(response.status_code, 201)
        data = response.json()
        self.assertEqual(data["name"], "Hope Foundation")
        self.assertGreaterEqual(data["trust_score"], 0.0)
        self.assertLessEqual(data["trust_score"], 1.0)
        self.assertEqual(data["max_capacity"], 150.0)

    def test_ngo_registration_duplicate_email(self):
        """Test that duplicate NGO email registration returns 400."""
        payload = {
            "name": "Hope A",
            "email": "dup@hope.org",
            "password": "pass",
            "latitude": 12.98,
            "longitude": 77.59,
        }
        self.client.post("/auth/ngo/register", json=payload)
        res = self.client.post("/auth/ngo/register", json=payload)
        self.assertEqual(res.status_code, 400)
        self.assertIn("already exists", res.json()["detail"].lower())

    def test_ngo_login_valid_and_invalid(self):
        """Test valid NGO login success and invalid password rejection."""
        reg_payload = {
            "name": "Care NGO",
            "email": "info@care.org",
            "password": "carepassword",
            "latitude": 12.98,
            "longitude": 77.59,
        }
        self.client.post("/auth/ngo/register", json=reg_payload)

        # Valid login
        res_valid = self.client.post("/auth/ngo/login", json={"email": "info@care.org", "password": "carepassword"})
        self.assertEqual(res_valid.status_code, 200)
        self.assertEqual(res_valid.json()["role"], "ngo")
        self.assertEqual(res_valid.json()["name"], "Care NGO")

        # Invalid login
        res_invalid = self.client.post("/auth/ngo/login", json={"email": "info@care.org", "password": "wrong"})
        self.assertEqual(res_invalid.status_code, 401)

    def test_password_hash_not_stored_plaintext(self):
        """Verify that passwords are stored hashed (PBKDF2 salt$hash format) in SQLite."""
        reg_payload = {
            "name": "Secret Restaurant",
            "email": "secret@rest.com",
            "password": "MySuperSecretPassword!123",
            "latitude": 12.95,
            "longitude": 77.60,
        }
        self.client.post("/auth/restaurant/register", json=reg_payload)

        # Query database directly using session
        db = TestingSessionLocal()
        from api.models import RestaurantModel
        rest = db.query(RestaurantModel).filter(RestaurantModel.email == "secret@rest.com").first()
        self.assertIsNotNone(rest)
        self.assertNotEqual(rest.password_hash, "MySuperSecretPassword!123")
        self.assertIn("$", rest.password_hash)
        self.assertNotIn("MySuperSecretPassword", rest.password_hash)
        db.close()

    def test_restaurant_location_get_and_update(self):
        """Test retrieving restaurant profile and updating location coordinates in SQLite."""
        reg_payload = {
            "name": "Map Diner",
            "email": "mapdiner@example.com",
            "password": "password123",
            "latitude": 12.97,
            "longitude": 77.58,
        }
        reg_res = self.client.post("/auth/restaurant/register", json=reg_payload)
        self.assertEqual(reg_res.status_code, 201)
        rest_id = reg_res.json()["id"]

        # GET profile
        get_res = self.client.get(f"/restaurants/{rest_id}")
        self.assertEqual(get_res.status_code, 200)
        self.assertEqual(get_res.json()["latitude"], 12.97)

        # PUT location update
        put_payload = {"latitude": 13.05, "longitude": 77.62}
        put_res = self.client.put(f"/restaurants/{rest_id}/location", json=put_payload)
        self.assertEqual(put_res.status_code, 200)
        self.assertEqual(put_res.json()["latitude"], 13.05)
        self.assertEqual(put_res.json()["longitude"], 77.62)

        # Verify DB directly
        db = TestingSessionLocal()
        from api.models import RestaurantModel
        rest = db.query(RestaurantModel).filter(RestaurantModel.id == rest_id).first()
        self.assertEqual(rest.latitude, 13.05)
        self.assertEqual(rest.longitude, 77.62)
        db.close()

    def test_food_classifier_unit(self):
        """Test core food classifier logic for common food items and unknown fallback."""
        from core.classification import classify_food_item
        self.assertEqual(classify_food_item("Tomatoes")[1], "vegetables")
        self.assertEqual(classify_food_item("Apples")[1], "fruits")
        self.assertEqual(classify_food_item("Paneer Butter Masala")[1], "cooked_meals")
        self.assertEqual(classify_food_item("Milk")[1], "dairy")
        self.assertEqual(classify_food_item("Bread")[1], "bakery")
        self.assertEqual(classify_food_item("Packaged Biscuits")[1], "packaged_foods")
        self.assertEqual(classify_food_item("Unidentified Alien Dish")[1], "other")

    def test_classify_food_endpoint(self):
        """Test POST /classify-food endpoint API response."""
        res = self.client.post("/classify-food", json={"food_name": "Paneer Butter Masala"})
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertEqual(data["food_name"], "Paneer Butter Masala")
        self.assertEqual(data["food_category"], "cooked_meals")

    def test_offer_creation_with_automatic_classification(self):
        """Test creating an offer with raw food_name persists food_name, food_category, and food_type in SQLite."""
        payload = {
            "food_name": "Paneer Butter Masala",
            "quantity": 25.0,
            "expiry_hours": 6.0,
            "restaurant_location": [12.97, 77.58],
            "deadline_hours": 3.0,
        }
        res = self.client.post("/offers", json=payload)
        self.assertEqual(res.status_code, 201)
        data = res.json()
        self.assertEqual(data["food_name"], "Paneer Butter Masala")
        self.assertEqual(data["food_category"], "cooked_meals")
        self.assertEqual(data["food_type"], "cooked_meals")

        # Verify DB model direct fields
        offer_id = data["id"]
        db = TestingSessionLocal()
        from api.models import OfferModel
        db_offer = db.query(OfferModel).filter(OfferModel.id == offer_id).first()
        self.assertIsNotNone(db_offer)
        self.assertEqual(db_offer.food_name, "Paneer Butter Masala")
        self.assertEqual(db_offer.food_category, "cooked_meals")
        self.assertEqual(db_offer.food_type, "cooked_meals")
        db.close()

    def test_ui_automatic_classification_elements(self):
        """Test that RESTAURANT_DASHBOARD serves the food name input and real-time category badge."""
        dash_res = self.client.get("/restaurant")
        self.assertEqual(dash_res.status_code, 200)
        self.assertIn('id="food-name"', dash_res.text)
        self.assertIn('id="detected-category-badge"', dash_res.text)

    def test_phase5_quantity_and_expiry_validation(self):
        """Test Phase 5 exact whole-number, decimal, zero, and negative numeric inputs."""
        # 1. Exact whole number quantity: 50
        res1 = self.client.post("/offers", json={
            "food_name": "Tomatoes",
            "quantity": 50,
            "expiry_hours": 6,
            "restaurant_location": [12.97, 77.58],
            "deadline_hours": 3,
        })
        self.assertEqual(res1.status_code, 201)
        self.assertEqual(res1.json()["quantity"], 50.0)

        # 2. Decimal quantity: 50.5
        res2 = self.client.post("/offers", json={
            "food_name": "Rice",
            "quantity": 50.5,
            "expiry_hours": 12.5,
            "restaurant_location": [12.97, 77.58],
            "deadline_hours": 2.5,
        })
        self.assertEqual(res2.status_code, 201)
        self.assertEqual(res2.json()["quantity"], 50.5)

        # 3. Small quantity: 1
        res3 = self.client.post("/offers", json={
            "food_name": "Bread",
            "quantity": 1,
            "expiry_hours": 24,
            "restaurant_location": [12.97, 77.58],
            "deadline_hours": 1,
        })
        self.assertEqual(res3.status_code, 201)
        self.assertEqual(res3.json()["quantity"], 1.0)

        # 4. Invalid zero quantity -> 422
        res4 = self.client.post("/offers", json={
            "food_name": "Milk",
            "quantity": 0,
            "expiry_hours": 6,
            "restaurant_location": [12.97, 77.58],
        })
        self.assertEqual(res4.status_code, 422)

        # 5. Invalid negative quantity -> 422
        res5 = self.client.post("/offers", json={
            "food_name": "Milk",
            "quantity": -10,
            "expiry_hours": 6,
            "restaurant_location": [12.97, 77.58],
        })
        self.assertEqual(res5.status_code, 422)

        # 6. Invalid zero expiry -> 422
        res6 = self.client.post("/offers", json={
            "food_name": "Milk",
            "quantity": 10,
            "expiry_hours": 0,
            "restaurant_location": [12.97, 77.58],
        })
        self.assertEqual(res6.status_code, 422)

        # 7. Invalid negative expiry -> 422
        res7 = self.client.post("/offers", json={
            "food_name": "Milk",
            "quantity": 10,
            "expiry_hours": -5,
            "restaurant_location": [12.97, 77.58],
        })
        self.assertEqual(res7.status_code, 422)

    def test_phase5_ngo_registration_trust_score_not_required(self):
        """Test NGO registration without trust score calculates automatically."""
        reg_payload = {
            "name": "Phase 5 Hope Shelter",
            "email": "hope5@example.com",
            "password": "securepassword",
            "latitude": 12.9716,
            "longitude": 77.5946,
            "max_capacity": 200.5,
            "max_distance_km": 20.0,
            "requested_food_types": "vegetables,cooked_meals",
        }
        res = self.client.post("/auth/ngo/register", json=reg_payload)
        self.assertEqual(res.status_code, 201)
        ngo_data = res.json()
        self.assertEqual(ngo_data["max_capacity"], 200.5)
        self.assertGreater(ngo_data["trust_score"], 0.0)
        self.assertLessEqual(ngo_data["trust_score"], 1.0)

    def test_phase5_ui_numeric_step_attributes(self):
        """Test that HTML input fields use step='any' and do not expose user trust score on NGO registration."""
        ngo_reg = self.client.get("/ngo/register")
        self.assertEqual(ngo_reg.status_code, 200)
        self.assertNotIn('id="ngo-trust"', ngo_reg.text)
        self.assertIn('step="any"', ngo_reg.text)

        rest_dash = self.client.get("/restaurant")
        self.assertEqual(rest_dash.status_code, 200)
        self.assertIn('id="quantity"', rest_dash.text)
        self.assertIn('id="expiry"', rest_dash.text)
        self.assertIn('step="any"', rest_dash.text)

    def test_phase6_automatic_ngo_trust_calculation_and_endpoints(self):
        """Test Phase 6: automatic calculation, factor breakdown, recalculation, and matching."""
        # 1. Register NGO with complete profile
        reg_payload = {
            "name": "Phase 6 AI Trust Food Bank",
            "email": "trust_ngo@example.com",
            "password": "securepassword",
            "phone": "+1987654321",
            "latitude": 12.9716,
            "longitude": 77.5946,
            "max_capacity": 150.0,
            "max_distance_km": 15.0,
            "requested_food_types": "vegetables,dairy,cooked_meals",
            "demand": 40.0,
            # Even if a client tries to pass manual trust_score, it is automatically computed
            "trust_score": 0.9999,
        }
        res = self.client.post("/auth/ngo/register", json=reg_payload)
        self.assertEqual(res.status_code, 201)
        ngo = res.json()
        ngo_id = ngo["id"]

        # Trust score is calculated automatically from signals, bounded in [0, 1]
        self.assertNotEqual(ngo["trust_score"], 0.9999)
        self.assertGreaterEqual(ngo["trust_score"], 0.5)
        self.assertLessEqual(ngo["trust_score"], 1.0)

        # 2. Inspect trust score factors via GET /ngos/{id}/trust
        trust_res = self.client.get(f"/ngos/{ngo_id}/trust")
        self.assertEqual(trust_res.status_code, 200)
        trust_info = trust_res.json()
        self.assertEqual(trust_info["ngo_id"], ngo_id)
        self.assertEqual(trust_info["trust_score"], ngo["trust_score"])
        self.assertEqual(trust_info["factors"]["score_type"], "cold_start_prior")
        self.assertEqual(trust_info["factors"]["profile_completeness"], 1.0)
        self.assertEqual(trust_info["factors"]["capacity_health"], 1.0)

        # 3. Recalculate trust via POST /ngos/{id}/trust/recalculate
        recalc_res = self.client.post(f"/ngos/{ngo_id}/trust/recalculate")
        self.assertEqual(recalc_res.status_code, 200)
        recalc_info = recalc_res.json()
        self.assertEqual(recalc_info["trust_score"], ngo["trust_score"])

        # 4. Create an offer and verify matching utilizes the calculated trust score
        offer_res = self.client.post("/offers", json={
            "food_name": "Fresh Vegetables",
            "quantity": 30.0,
            "expiry_hours": 6.0,
            "restaurant_location": [12.9716, 77.5946],
            "deadline_hours": 3.0,
        })
        self.assertEqual(offer_res.status_code, 201)
        offer_id = offer_res.json()["id"]

        match_res = self.client.post(f"/offers/{offer_id}/match")
        self.assertEqual(match_res.status_code, 200)
        match_data = match_res.json()
        self.assertTrue(match_data["matched"])
        self.assertGreater(match_data["confidence_score"], 0.0)

    def test_phase7_ai_matching_response_attributes(self):
        """Test Phase 7 POST /offers/{id}/match returns AI matching metadata, score, and explanation."""
        # 1. Create NGO
        ngo_res = self.client.post("/auth/ngo/register", json={
            "name": "Phase 7 AI Matching Beneficiary",
            "email": "ai_match_ngo@example.com",
            "password": "securepassword",
            "phone": "+1987654321",
            "latitude": 12.9716,
            "longitude": 77.5946,
            "max_capacity": 100.0,
            "max_distance_km": 15.0,
            "requested_food_types": "bakery,dairy",
            "demand": 25.0,
        })
        self.assertEqual(ngo_res.status_code, 201)
        ngo_id = ngo_res.json()["id"]

        # 2. Create Offer with specific food item
        offer_res = self.client.post("/offers", json={
            "food_name": "Fresh Bread and Milk",
            "quantity": 25.0,
            "expiry_hours": 8.0,
            "restaurant_location": [12.9716, 77.5946],
            "deadline_hours": 4.0,
        })
        self.assertEqual(offer_res.status_code, 201)
        offer_id = offer_res.json()["id"]

        # 3. Match offer
        match_res = self.client.post(f"/offers/{offer_id}/match")
        self.assertEqual(match_res.status_code, 200)
        data = match_res.json()
        self.assertTrue(data["matched"])
        self.assertEqual(data["ngo_id"], ngo_id)
        self.assertEqual(data["decision_method"], "ai")
        self.assertIsNotNone(data["match_score"])
        self.assertIsNotNone(data["confidence_score"])
        self.assertIsNotNone(data["explanation"])
        self.assertIn("AI Match Score", data["explanation"])
        self.assertEqual(data["quantity_matched"], 25.0)

    def test_phase7_ai_matching_fallback_on_exception(self):
        """Test that if the AI matching component encounters an unexpected runtime error, it degrades to fallback."""
        from unittest.mock import patch
        from core.ai_matching import LocalAIMatchingModel

        # Create NGO
        self.client.post("/auth/ngo/register", json={
            "name": "Fallback Test NGO",
            "email": "fallback_ngo@example.com",
            "password": "securepassword",
            "latitude": 12.97,
            "longitude": 77.58,
            "max_capacity": 100.0,
            "max_distance_km": 15.0,
            "requested_food_types": "vegetables",
        })

        offer_res = self.client.post("/offers", json={
            "food_name": "Tomatoes",
            "quantity": 20.0,
            "expiry_hours": 6.0,
            "restaurant_location": [12.97, 77.58],
            "deadline_hours": 3.0,
        })
        offer_id = offer_res.json()["id"]

        with patch.object(LocalAIMatchingModel, "predict", side_effect=RuntimeError("Simulated AI Crash")):
            match_res = self.client.post(f"/offers/{offer_id}/match")
            self.assertEqual(match_res.status_code, 200)
            data = match_res.json()
            self.assertTrue(data["matched"])
            self.assertEqual(data["decision_method"], "fallback")


if __name__ == "__main__":
    unittest.main()

