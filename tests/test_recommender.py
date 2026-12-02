import unittest

import numpy as np
import pandas as pd

from machine_learning.recommender.combined_recommender import (
    recommend,
    generate_explanation
)


class TestCombinedRecommender(unittest.TestCase):

    def setUp(self):

        self.scores = [1, 5, 2, 5, 0]
        self.keywords = "hiking mountains lakes trekking"

    # Test 1: Recommendation count
    def test_recommendation_count(self):

        results = recommend(
            self.scores,
            self.keywords
        )

        self.assertEqual(len(results), 5)

    # Test 2: Province filtering
    def test_province_filter(self):

        results = recommend(
            self.scores,
            self.keywords,
            province="Gandaki"
        )

        self.assertEqual(len(results), 5)

        self.assertTrue(
            (results["province_name"] == "Gandaki").all()
        )

    # Test 3: Descending ranking
    def test_score_order(self):

        results = recommend(
            self.scores,
            self.keywords
        )

        self.assertTrue(
            results["combined_score"]
            .is_monotonic_decreasing
        )

    # Test 4: Valid score range
    def test_score_range(self):

        results = recommend(
            self.scores,
            self.keywords
        )

        self.assertTrue(
            results["combined_score"]
            .between(-1e-9, 1 + 1e-9)
            .all()
        )

    # Test 5: No duplicate destination IDs
    def test_unique_destinations(self):

        results = recommend(
            self.scores,
            self.keywords
        )

        self.assertTrue(
            results["destination_id"].is_unique
        )

    # Test 6: Exclude records requiring review
    def test_excluded_records(self):

        results = recommend(
            self.scores,
            self.keywords,
            top_k=1000
        )

        self.assertNotIn(
            487,
            results["destination_id"].tolist()
        )

        self.assertFalse(
            (results["verification_status"]
             == "review_required").any()
        )

    # Test 7: Reject all-zero interests
    def test_zero_preferences(self):

        with self.assertRaises(ValueError):

            recommend([0, 0, 0, 0, 0])

    # Test 8: Reject scores above 5
    def test_invalid_high_score(self):

        with self.assertRaises(ValueError):

            recommend([1, 6, 2, 5, 0])

    # Test 9: Reject negative scores
    def test_negative_score(self):

        with self.assertRaises(ValueError):

            recommend([1, -1, 2, 5, 0])

    # Test 10: Reject incorrect number of interests
    def test_invalid_profile_length(self):

        with self.assertRaises(ValueError):

            recommend([1, 5, 2])

    # Test 11: Reject invalid province
    def test_invalid_province(self):

        with self.assertRaises(ValueError):

            recommend(
                self.scores,
                province="Invalid Province"
            )

    # Test 12: Optional keywords
    def test_empty_keywords(self):

        results = recommend(
            self.scores,
            keywords=""
        )

        self.assertEqual(len(results), 5)

        np.testing.assert_allclose(
            results["combined_score"],
            results["numeric_similarity"]
        )

    # Test 13: Unrecognized keywords
    def test_unknown_keywords(self):

        results = recommend(
            self.scores,
            keywords="xyzunknownkeyword123"
        )

        self.assertEqual(len(results), 5)

        np.testing.assert_allclose(
            results["combined_score"],
            results["numeric_similarity"]
        )

    # Test 14: Recommendation explanations
    def test_explanations(self):

        results = recommend(
            self.scores,
            self.keywords,
            province="Gandaki"
        )

        for _, row in results.iterrows():

            reasons = generate_explanation(
                row,
                self.scores,
                self.keywords,
                "Gandaki"
            )

            self.assertTrue(len(reasons) > 0)

            self.assertIn(
                "Matches your preferred province: Gandaki",
                reasons
            )

    # Test 15: Consistent recommendations
    def test_reproducibility(self):

        first = recommend(
            self.scores,
            self.keywords
        )

        second = recommend(
            self.scores,
            self.keywords
        )

        pd.testing.assert_frame_equal(
            first,
            second
        )

    # Test 16: Reject non-finite values
    def test_non_finite_scores(self):

        for invalid in [np.nan, np.inf, -np.inf]:

            with self.subTest(value=invalid):

                with self.assertRaises(ValueError):

                    recommend([1, invalid, 2, 5, 0])

    # Test 17: Reject invalid recommendation count
    def test_invalid_top_k(self):

        for invalid in [0, -1, 2.5]:

            with self.subTest(value=invalid):

                with self.assertRaises(ValueError):

                    recommend(
                        self.scores,
                        top_k=invalid
                    )


if __name__ == "__main__":

    unittest.main(verbosity=2)