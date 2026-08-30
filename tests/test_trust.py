"""
Unit tests for core/trust.py automatic AI trust scoring engine (Phase 6).
"""

import unittest
from types import SimpleNamespace
from datetime import datetime, timezone, timedelta

from core.trust import (
    TrustSignals,
    TrustFeatureExtractor,
    DeterministicTrustScorer,
    calculate_ngo_trust,
    trust_scorer,
)


class TestTrustEngine(unittest.TestCase):
    """Tests for the NGO trust scoring engine."""

    def test_cold_start_score_bounded_and_deterministic(self):
        """Test that cold-start NGOs receive a deterministic score in [0.0, 1.0]."""
        ngo1 = SimpleNamespace(
            name="Community Care",
            email="care@ngo.org",
            phone="+1234567890",
            latitude=12.9716,
            longitude=77.5946,
            max_capacity=100.0,
            current_load=0.0,
            demand=30.0,
            max_distance_km=15.0,
            requested_food_types="vegetables,cooked_meals",
            created_at=datetime.now(timezone.utc),
        )

        score1, factors1 = calculate_ngo_trust(ngo1)
        score2, factors2 = calculate_ngo_trust(ngo1)

        # Must be strictly deterministic
        self.assertEqual(score1, score2)
        self.assertEqual(factors1, factors2)

        # Must be bounded in [0, 1]
        self.assertGreaterEqual(score1, 0.0)
        self.assertLessEqual(score1, 1.0)

        # Not hardcoded to 0.5
        self.assertNotEqual(score1, 0.5)

        # Cold-start prior
        self.assertEqual(factors1["score_type"], "cold_start_prior")
        self.assertIn("profile_completeness", factors1)
        self.assertIn("capacity_health", factors1)
        self.assertIn("demand_consistency", factors1)
        self.assertIn("radius_feasibility", factors1)

    def test_profile_completeness_impacts_cold_start(self):
        """Test that complete profiles score higher than sparse profiles."""
        complete_ngo = SimpleNamespace(
            name="Full NGO",
            email="full@ngo.org",
            phone="+1234567890",
            latitude=12.97,
            longitude=77.58,
            max_capacity=100.0,
            current_load=0.0,
            demand=30.0,
            max_distance_km=15.0,
            requested_food_types="vegetables,dairy",
        )

        sparse_ngo = SimpleNamespace(
            name="Sparse NGO",
            email=None,
            phone=None,
            latitude=12.97,
            longitude=77.58,
            max_capacity=100.0,
            current_load=0.0,
            demand=30.0,
            max_distance_km=15.0,
            requested_food_types="",
        )

        score_complete, _ = calculate_ngo_trust(complete_ngo)
        score_sparse, _ = calculate_ngo_trust(sparse_ngo)

        self.assertGreater(score_complete, score_sparse)

    def test_historical_fulfillment_adjusts_score(self):
        """Test that history (fulfillment vs cancellation) adjusts score appropriately."""
        ngo = SimpleNamespace(
            name="Active NGO",
            email="active@ngo.org",
            phone="+1234567890",
            latitude=12.97,
            longitude=77.58,
            max_capacity=100.0,
            current_load=10.0,
            demand=40.0,
            max_distance_km=15.0,
            requested_food_types="cooked_meals",
        )

        # Successful fulfillment history
        good_history = [
            SimpleNamespace(status="completed"),
            SimpleNamespace(status="completed"),
            SimpleNamespace(status="completed"),
            SimpleNamespace(status="completed"),
        ]

        # Poor cancellation history
        bad_history = [
            SimpleNamespace(status="cancelled"),
            SimpleNamespace(status="rejected_by_ngo"),
            SimpleNamespace(status="cancelled"),
            SimpleNamespace(status="rejected_by_ngo"),
        ]

        good_score, good_factors = calculate_ngo_trust(ngo, good_history)
        bad_score, bad_factors = calculate_ngo_trust(ngo, bad_history)

        self.assertEqual(good_factors["score_type"], "historical_weighted")
        self.assertEqual(bad_factors["score_type"], "historical_weighted")
        self.assertGreater(good_score, bad_score)
        self.assertGreater(good_score, 0.70)
        self.assertLess(bad_score, 0.50)

    def test_overloaded_capacity_penalizes_capacity_health(self):
        """Test that an overloaded NGO receives lower capacity health."""
        normal_ngo = SimpleNamespace(
            name="Normal Load",
            email="normal@ngo.org",
            phone="+123",
            latitude=12.97,
            longitude=77.58,
            max_capacity=100.0,
            current_load=20.0,
            demand=30.0,
            max_distance_km=15.0,
            requested_food_types="dairy",
        )
        overloaded_ngo = SimpleNamespace(
            name="Overloaded Load",
            email="normal@ngo.org",
            phone="+123",
            latitude=12.97,
            longitude=77.58,
            max_capacity=100.0,
            current_load=180.0,  # 180kg in 100kg capacity
            demand=30.0,
            max_distance_km=15.0,
            requested_food_types="dairy",
        )

        score_normal, factors_normal = calculate_ngo_trust(normal_ngo)
        score_overloaded, factors_overloaded = calculate_ngo_trust(overloaded_ngo)

        self.assertGreater(factors_normal["capacity_health"], factors_overloaded["capacity_health"])
        self.assertGreater(score_normal, score_overloaded)


if __name__ == "__main__":
    unittest.main()
