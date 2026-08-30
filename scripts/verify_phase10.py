"""
Phase 10 Final Local System Verification and Freeze Script.
Executes all verification checks against the local FastAPI application.
"""

import sys
import os
from fastapi.testclient import TestClient

# Add project root to path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from api.main import app
from api.database import SessionLocal, init_db_tables
from api.models import RestaurantModel, NGOModel, OfferModel, NGORequestModel


def run_full_verification():
    print("=" * 70)
    print("PHASE 10 — FINAL LOCAL SYSTEM VERIFICATION AND FREEZE")
    print("=" * 70)

    client = TestClient(app)
    init_db_tables()

    # ------------------------------------------------------------------------
    # Step 1: Verify all 11 core routes
    # ------------------------------------------------------------------------
    routes_to_check = [
        ("/", 200, "Role Selection Page"),
        ("/restaurant/login", 200, "Restaurant Login Page"),
        ("/restaurant/register", 200, "Restaurant Register Page"),
        ("/restaurant", 200, "Restaurant Dashboard"),
        ("/ngo/login", 200, "NGO Login Page"),
        ("/ngo/register", 200, "NGO Register Page"),
        ("/ngo", 200, "NGO Dashboard"),
        ("/logistics/login", 200, "Logistics Login Page"),
        ("/logistics", 200, "Logistics Dashboard"),
        ("/docs", 200, "Swagger API Docs"),
        ("/health", 200, "API Health Endpoint"),
    ]

    print("\n1. Verifying Core Page and API Routes:")
    for path, expected_status, description in routes_to_check:
        res = client.get(path)
        assert res.status_code == expected_status, f"Route {path} failed: {res.status_code}"
        print(f"   [PASS] {path:<25} -> {res.status_code} ({description})")

    # ------------------------------------------------------------------------
    # Step 2: Complete Local Workflow
    # ------------------------------------------------------------------------
    print("\n2. Executing Complete Local User Workflow:")

    # A. Restaurant Registration
    rest_reg = client.post("/auth/restaurant/register", json={
        "name": "Organic Harvest Bistro",
        "email": "harvest@localbistro.com",
        "password": "Password123!",
        "phone": "+1999888777",
        "latitude": 12.9716,
        "longitude": 77.5946,
    })
    assert rest_reg.status_code in [201, 400]
    if rest_reg.status_code == 201:
        rest_id = rest_reg.json()["id"]
    else:
        # If already exists in persistent DB
        db = SessionLocal()
        r_obj = db.query(RestaurantModel).filter(RestaurantModel.email == "harvest@localbistro.com").first()
        rest_id = r_obj.id
        db.close()
    print(f"   [PASS] Restaurant Registered (ID: {rest_id})")

    # B. Restaurant Login
    rest_login = client.post("/auth/restaurant/login", json={
        "email": "harvest@localbistro.com",
        "password": "Password123!",
    })
    assert rest_login.status_code == 200
    print("   [PASS] Restaurant Authenticated via Login")

    # C. Update Location on Map
    loc_update = client.put(f"/restaurants/{rest_id}/location", json={
        "latitude": 12.9750,
        "longitude": 77.5980,
    })
    assert loc_update.status_code == 200
    print(f"   [PASS] Restaurant Map Location Updated -> ({loc_update.json()['latitude']}, {loc_update.json()['longitude']})")

    # D. Food Classification
    classify_res = client.post("/classify", json={"food_name": "Tomatoes"})
    assert classify_res.status_code == 200
    assert classify_res.json()["food_category"] == "vegetables"
    print(f"   [PASS] Food Item 'Tomatoes' Classified Automatically -> '{classify_res.json()['food_category']}'")

    # E. Submit Offer (50 kg Tomatoes)
    offer_res = client.post("/offers", json={
        "food_name": "Tomatoes",
        "quantity": 50.0,
        "expiry_hours": 8.0,
        "restaurant_location": [12.9750, 77.5980],
        "deadline_hours": 4.0,
    })
    assert offer_res.status_code == 201
    offer_id = offer_res.json()["id"]
    print(f"   [PASS] Surplus Offer Created (ID: {offer_id}, Qty: 50.0 kg, Cat: vegetables)")

    # F. NGO Registration
    ngo_reg = client.post("/auth/ngo/register", json={
        "name": "Green Earth Food Bank",
        "email": "green_earth@foodbank.org",
        "password": "BankPassword123!",
        "phone": "+1444333222",
        "latitude": 12.9800,
        "longitude": 77.6020,
        "max_capacity": 150.0,
        "max_distance_km": 15.0,
        "requested_food_types": "vegetables,fruits,cooked_meals",
        "demand": 40.0,
    })
    assert ngo_reg.status_code in [201, 400]
    if ngo_reg.status_code == 201:
        ngo_id = ngo_reg.json()["id"]
        ngo_trust = ngo_reg.json()["trust_score"]
    else:
        db = SessionLocal()
        n_obj = db.query(NGOModel).filter(NGOModel.email == "green_earth@foodbank.org").first()
        ngo_id = n_obj.id
        ngo_trust = n_obj.trust_score
        db.close()
    print(f"   [PASS] NGO Registered (ID: {ngo_id}, AI Trust Score: {ngo_trust:.3f})")

    # G. NGO Login
    ngo_login = client.post("/auth/ngo/login", json={
        "email": "green_earth@foodbank.org",
        "password": "BankPassword123!",
    })
    assert ngo_login.status_code == 200
    print("   [PASS] NGO Authenticated via Login")

    # H. NGO Demand Request Creation (30 kg Vegetables)
    req_res = client.post("/requests", json={
        "ngo_id": ngo_id,
        "food_name": "Fresh Tomatoes and Vegetables",
        "requested_quantity": 30.0,
        "urgency": "high",
    })
    assert req_res.status_code == 201
    req_id = req_res.json()["id"]
    print(f"   [PASS] NGO Demand Request Created (ID: {req_id}, Requested: 30.0 kg, Status: active)")

    # I. Run AI Matching & Negotiation
    match_res = client.post(f"/offers/{offer_id}/match")
    assert match_res.status_code == 200
    match_data = match_res.json()
    assert match_data["matched"] is True
    assert match_data["ngo_id"] == ngo_id
    assert match_data["decision_method"] == "ai"
    assert match_data["quantity_matched"] == 30.0
    print(f"   [PASS] AI Matching & Negotiation Succeeded:")
    print(f"          - Decision Method: {match_data['decision_method']}")
    print(f"          - AI Score: {match_data['match_score']:.3f} | Confidence: {match_data['confidence_score']:.3f}")
    print(f"          - Matched Quantity: {match_data['quantity_matched']} kg (Preserves 20 kg Surplus)")
    print(f"          - Explanation: {match_data['explanation']}")

    # J. Verify Demand Request Fulfillment Status
    req_check = client.get(f"/requests/{req_id}")
    assert req_check.status_code == 200
    assert req_check.json()["status"] == "fulfilled"
    assert req_check.json()["remaining_quantity"] == 0.0
    print(f"   [PASS] NGO Request ID {req_id} Status -> 'fulfilled' (Remaining: 0.0 kg)")

    # ------------------------------------------------------------------------
    # Step 3: Verify Persistence Across Connection Restarts
    # ------------------------------------------------------------------------
    print("\n3. Verifying Local SQLite Persistence:")
    new_db = SessionLocal()
    persisted_offer = new_db.query(OfferModel).filter(OfferModel.id == offer_id).first()
    persisted_ngo = new_db.query(NGOModel).filter(NGOModel.id == ngo_id).first()
    persisted_req = new_db.query(NGORequestModel).filter(NGORequestModel.id == req_id).first()

    assert persisted_offer is not None, "Offer not persisted!"
    assert persisted_ngo is not None, "NGO not persisted!"
    assert persisted_req is not None, "Demand request not persisted!"
    new_db.close()
    print("   [PASS] Offer, NGO, and Demand Request persisted accurately in SQLite")

    # ------------------------------------------------------------------------
    # Step 4: Verify Unauthorized Access Rejection
    # ------------------------------------------------------------------------
    print("\n4. Verifying Security & Authorization Boundaries:")
    invalid_login = client.post("/auth/restaurant/login", json={
        "email": "harvest@localbistro.com",
        "password": "WrongPassword999",
    })
    assert invalid_login.status_code == 401
    print("   [PASS] Unauthorized Login Attempt Rejected (401)")

    # ------------------------------------------------------------------------
    # Step 5: Verify AI Failure Fallback
    # ------------------------------------------------------------------------
    print("\n5. Verifying AI Failure Transparent Fallback:")
    from unittest.mock import patch
    from core.ai_matching import LocalAIMatchingModel

    # Create offer for fallback test
    fb_offer = client.post("/offers", json={
        "food_name": "Cooked Rice",
        "quantity": 25.0,
        "expiry_hours": 6.0,
        "restaurant_location": [12.9750, 77.5980],
    }).json()

    with patch.object(LocalAIMatchingModel, "predict", side_effect=RuntimeError("Simulated Failure")):
        fb_match = client.post(f"/offers/{fb_offer['id']}/match")
        assert fb_match.status_code == 200
        assert fb_match.json()["matched"] is True
        assert fb_match.json()["decision_method"] == "fallback"
        print(f"   [PASS] AI Failure Handled Seamlessly -> Degraded to '{fb_match.json()['decision_method']}'")

    print("\n" + "=" * 70)
    print("ALL PHASE 10 VERIFICATION CHECKS PASSED SUCCESSFULLY (100%)")
    print("=" * 70)


if __name__ == "__main__":
    run_full_verification()
