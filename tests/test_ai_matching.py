"""
Comprehensive tests for core/ai_matching.py (Phase 7 - AI Matching & Negotiation).
"""

import unittest
from types import SimpleNamespace
from datetime import datetime, timezone, timedelta
from unittest.mock import patch

from core.ai_matching import (
    MatchFeatures,
    construct_match_features,
    LocalAIMatchingModel,
    LocalAINegotiationAgent,
    NegotiationContext,
    run_ai_matching_pipeline,
    run_deterministic_fallback_matching,
)
from utils.routing import routing_engine


class TestAIMatchingAndNegotiation(unittest.TestCase):
    """Unit tests for AI matching, feature extraction, negotiation, and fallback."""

    def setUp(self):
        self.matching_model = LocalAIMatchingModel()
        self.negotiator = LocalAINegotiationAgent()

        self.mock_offer = SimpleNamespace(
            id=1,
            food_name="Paneer Butter Masala",
            food_category="cooked_meals",
            food_type="cooked_meals",
            quantity=40.0,
            expiry_hours=6.0,
            restaurant_lat=12.9716,
            restaurant_lng=77.5946,
            deadline_hours=3.0,
            created_at=datetime.now(timezone.utc),
        )

        self.mock_ngo = SimpleNamespace(
            id=101,
            name="Shelter One",
            latitude=12.9800,
            longitude=77.6000,
            trust_score=0.85,
            max_capacity=100.0,
            current_load=10.0,
            demand=40.0,
            max_distance_km=15.0,
            requested_food_types="cooked_meals,vegetables",
        )

    def test_feature_construction(self):
        """Test feature extraction builds all normalized feature attributes."""
        features = construct_match_features(self.mock_offer, self.mock_ngo, distance_km=2.5)
        self.assertEqual(features.food_name, "Paneer Butter Masala")
        self.assertEqual(features.food_category, "cooked_meals")
        self.assertEqual(features.quantity, 40.0)
        self.assertEqual(features.ngo_id, 101)
        self.assertEqual(features.trust_score, 0.85)
        self.assertEqual(features.remaining_capacity, 90.0)
        self.assertEqual(features.category_match_exactness, 1.0)
        self.assertGreater(features.urgency, 0.0)

    def test_ai_matching_prediction(self):
        """Test AI matching model returns bounded match_score, confidence, and explanations."""
        features = construct_match_features(self.mock_offer, self.mock_ngo, distance_km=2.5)
        pred = self.matching_model.predict(features)

        self.assertGreaterEqual(pred.match_score, 0.0)
        self.assertLessEqual(pred.match_score, 1.0)
        self.assertGreaterEqual(pred.confidence, 0.0)
        self.assertLessEqual(pred.confidence, 1.0)
        self.assertIn("AI Match Score", pred.explanation)
        self.assertIn("trust", pred.feature_contributions)
        self.assertIn("distance", pred.feature_contributions)
        self.assertIn("category", pred.feature_contributions)
        self.assertIn("urgency", pred.feature_contributions)
        self.assertIn("capacity", pred.feature_contributions)

    def test_ai_negotiation_full_acceptance(self):
        """Test full acceptance when NGO has sufficient remaining capacity."""
        ctx = NegotiationContext(remaining_shelf_life_hours=5.0, urgency=0.5)
        decision = self.negotiator.negotiate(self.mock_offer, self.mock_ngo, 40.0, ctx)

        self.assertTrue(decision.accepted)
        self.assertEqual(decision.accepted_quantity, 40.0)
        self.assertEqual(decision.rounds_used, 1)
        self.assertEqual(decision.reason, "accepted")

    def test_ai_negotiation_partial_counteroffer(self):
        """Test partial counteroffer acceptance when NGO capacity is less than requested quantity."""
        small_ngo = SimpleNamespace(
            id=102,
            name="Small Pantry",
            max_capacity=30.0,
            current_load=10.0,  # 20kg remaining
        )
        ctx = NegotiationContext(remaining_shelf_life_hours=5.0, urgency=0.5)
        decision = self.negotiator.negotiate(self.mock_offer, small_ngo, 50.0, ctx)

        self.assertTrue(decision.accepted)
        self.assertEqual(decision.accepted_quantity, 20.0)
        self.assertEqual(decision.rounds_used, 2)
        self.assertEqual(decision.reason, "partial_accepted")

    def test_ai_negotiation_zero_capacity_rejection(self):
        """Test strict rejection when NGO has 0 remaining capacity."""
        full_ngo = SimpleNamespace(
            id=103,
            name="Full Pantry",
            max_capacity=50.0,
            current_load=50.0,  # 0 remaining
        )
        ctx = NegotiationContext(remaining_shelf_life_hours=5.0, urgency=0.5)
        decision = self.negotiator.negotiate(self.mock_offer, full_ngo, 20.0, ctx)

        self.assertFalse(decision.accepted)
        self.assertEqual(decision.accepted_quantity, 0.0)
        self.assertEqual(decision.reason, "insufficient_capacity")

    def test_ai_negotiation_expired_offer_rejection(self):
        """Test rejection when remaining shelf life is zero or negative."""
        ctx = NegotiationContext(remaining_shelf_life_hours=0.0, urgency=1.0)
        decision = self.negotiator.negotiate(self.mock_offer, self.mock_ngo, 20.0, ctx)

        self.assertFalse(decision.accepted)
        self.assertEqual(decision.reason, "offer_expired_before_negotiation")

    def test_pipeline_food_incompatibility(self):
        """Test filtering out incompatible food types."""
        incompatible_ngo = SimpleNamespace(
            id=104,
            name="Vegetarian Only",
            latitude=12.9800,
            longitude=77.6000,
            trust_score=0.8,
            max_capacity=100.0,
            current_load=0.0,
            max_distance_km=15.0,
            requested_food_types="bakery,fruits",  # Not cooked_meals
        )
        res = run_ai_matching_pipeline(self.mock_offer, [incompatible_ngo], routing_engine)
        self.assertFalse(res["matched"])
        self.assertEqual(res["reason"], "no_feasible_ngo")

    def test_pipeline_distance_constraint(self):
        """Test filtering out NGOs exceeding maximum operational distance."""
        far_ngo = SimpleNamespace(
            id=105,
            name="Far Away NGO",
            latitude=14.0,  # Very far
            longitude=79.0,
            trust_score=0.9,
            max_capacity=100.0,
            current_load=0.0,
            max_distance_km=10.0,
            requested_food_types="all",
        )
        res = run_ai_matching_pipeline(self.mock_offer, [far_ngo], routing_engine)
        self.assertFalse(res["matched"])
        self.assertEqual(res["reason"], "no_feasible_ngo")

    def test_pipeline_ai_failure_transparent_fallback(self):
        """Test that if the AI matching model raises an exception, the pipeline falls back seamlessly."""
        with patch.object(LocalAIMatchingModel, "predict", side_effect=RuntimeError("AI Model OOM")):
            res = run_ai_matching_pipeline(self.mock_offer, [self.mock_ngo], routing_engine)
            self.assertTrue(res["matched"])
            self.assertEqual(res["decision_method"], "fallback")
            self.assertEqual(res["ngo_id"], 101)
            self.assertEqual(res["quantity_matched"], 40.0)

    def test_deterministic_pipeline_remains_directly_callable(self):
        """Test deterministic baseline matching function is callable directly."""
        feasible = [(self.mock_ngo, 2.5)]
        res = run_deterministic_fallback_matching(self.mock_offer, feasible, remaining_hours=5.0)
        self.assertTrue(res["matched"])
        self.assertEqual(res["decision_method"], "fallback")
        self.assertEqual(res["ngo_id"], 101)


if __name__ == "__main__":
    unittest.main()
