import unittest
import json
import hashlib
from pathlib import Path

import numpy as np

from machine_learning.recommender.recommendation_engine import (
    RecommendationEngine
)

from machine_learning.recommender.combined_recommender import (
    recommend,
    generate_explanation,
    DATASET_PATH
)


class TestSavedModel(unittest.TestCase):

    @classmethod
    def setUpClass(cls):

        cls.engine = RecommendationEngine()

        cls.scores = [1, 5, 2, 5, 0]

        cls.keywords = (
            "hiking mountains lakes trekking"
        )


    # Test 1: Model loading
    def test_model_loading(self):

        self.assertIsNotNone(self.engine)

        self.assertEqual(
            self.engine.model_version,
            "1.0.0"
        )


    # Test 2: Model dimensions
    def test_model_dimensions(self):

        info = self.engine.get_model_info()

        self.assertEqual(
            info["numerical_features"],
            5
        )

        self.assertGreater(
            info["tfidf_features"],
            0
        )

        self.assertEqual(
            info["destination_count"],
            len(self.engine.df)
        )


    # Test 3: Dataset fingerprint
    def test_dataset_fingerprint(self):

        current_hash = hashlib.sha256(
            DATASET_PATH.read_bytes()
        ).hexdigest()

        saved_hash = self.engine.get_model_info()[
            "dataset_hash"
        ]

        self.assertEqual(
            current_hash,
            saved_hash
        )


    # Test 4: Recommendation count
    def test_recommendation_count(self):

        results = self.engine.recommend(
            self.scores,
            self.keywords
        )

        self.assertEqual(len(results), 5)


    # Test 5: Province filtering
    def test_province_filter(self):

        results = self.engine.recommend(
            self.scores,
            self.keywords,
            province="Gandaki"
        )

        self.assertEqual(len(results), 5)

        for item in results:

            self.assertEqual(
                item["province"],
                "Gandaki"
            )


    # Test 6: JSON compatibility
    def test_json_compatibility(self):

        results = self.engine.recommend(
            self.scores,
            self.keywords
        )

        json_string = json.dumps(
            results,
            allow_nan=False
        )

        decoded = json.loads(json_string)

        self.assertEqual(results, decoded)


    # Test 7: Equivalent recommendation rankings
    def test_ranking_equivalence(self):

        profiles = [
            (
                [1, 5, 0, 5, 1],
                "hiking trekking mountains",
                "All Nepal"
            ),
            (
                [5, 0, 0, 4, 5],
                "temple historical palace",
                "Bagmati"
            ),
            (
                [0, 1, 5, 3, 0],
                "wildlife national park",
                "All Nepal"
            ),
            (
                [1, 5, 2, 5, 0],
                "hiking mountains lakes trekking",
                "Gandaki"
            ),
            (
                [3, 3, 3, 3, 3],
                "",
                "All Nepal"
            ),
            (
                [3, 3, 3, 3, 3],
                "xyzunknownkeyword123",
                "All Nepal"
            )
        ]

        for scores, keywords, province in profiles:

            with self.subTest(
                scores=scores,
                province=province
            ):

                original = recommend(
                    scores=scores,
                    keywords=keywords,
                    province=province
                )

                saved = self.engine.recommend(
                    scores=scores,
                    keywords=keywords,
                    province=province
                )

                original_ids = original[
                    "destination_id"
                ].tolist()

                saved_ids = [
                    item["destination_id"]
                    for item in saved
                ]

                self.assertEqual(
                    original_ids,
                    saved_ids
                )

                np.testing.assert_allclose(
                    original["combined_score"],
                    [
                        item["combined_score"]
                        for item in saved
                    ],
                    atol=1e-6,
                    rtol=0
                )


    # Test 8: Recommendation explanations
    def test_explanation_equivalence(self):

        original = recommend(
            scores=self.scores,
            keywords=self.keywords,
            province="Gandaki"
        )

        saved = self.engine.recommend(
            scores=self.scores,
            keywords=self.keywords,
            province="Gandaki"
        )

        for (_, row), item in zip(
            original.iterrows(),
            saved
        ):

            expected = generate_explanation(
                row,
                self.scores,
                self.keywords,
                "Gandaki"
            )

            self.assertEqual(
                expected,
                item["reasons"]
            )


    # Test 9: Foreign destination exclusion
    def test_foreign_destination_exclusion(self):

        results = self.engine.recommend(
            self.scores,
            self.keywords,
            top_k=1000
        )

        ids = [
            item["destination_id"]
            for item in results
        ]

        self.assertNotIn(464, ids)
        self.assertNotIn(487, ids)


    # Test 10: Exclude ambiguous records
    def test_review_required_exclusion(self):

        results = self.engine.recommend(
            self.scores,
            top_k=1000
        )

        for item in results:

            self.assertNotEqual(
                item["verification_status"],
                "review_required"
            )


    # Test 11: Invalid interest scores
    def test_invalid_scores(self):

        invalid_profiles = [
            [0, 0, 0, 0, 0],
            [1, 6, 2, 5, 0],
            [1, -1, 2, 5, 0],
            [1, 2],
            [1, np.nan, 2, 5, 0],
            [1, np.inf, 2, 5, 0]
        ]

        for scores in invalid_profiles:

            with self.subTest(scores=scores):

                with self.assertRaises(ValueError):

                    self.engine.recommend(scores)


    # Test 12: Invalid province
    def test_invalid_province(self):

        with self.assertRaises(ValueError):

            self.engine.recommend(
                self.scores,
                province="Invalid Province"
            )


    # Test 13: Invalid recommendation count
    def test_invalid_top_k(self):

        for invalid in [0, -1, 2.5, True]:

            with self.subTest(value=invalid):

                with self.assertRaises(ValueError):

                    self.engine.recommend(
                        self.scores,
                        top_k=invalid
                    )


    # Test 14: Missing model file
    def test_missing_model(self):

        with self.assertRaises(FileNotFoundError):

            RecommendationEngine(
                Path("nonexistent_model.joblib")
            )


    # Test 15: Consistent recommendations
    def test_reproducibility(self):

        first = self.engine.recommend(
            self.scores,
            self.keywords
        )

        second = self.engine.recommend(
            self.scores,
            self.keywords
        )

        self.assertEqual(first, second)


    # Test 16: Empty keyword fallback
    def test_empty_keywords(self):

        results = self.engine.recommend(
            self.scores,
            keywords=""
        )

        for item in results:

            self.assertAlmostEqual(
                item["combined_score"],
                item["numeric_similarity"],
                places=6
            )


    # Test 17: Unknown keyword fallback
    def test_unknown_keywords(self):

        results = self.engine.recommend(
            self.scores,
            keywords="xyzunknownkeyword123"
        )

        for item in results:

            self.assertAlmostEqual(
                item["combined_score"],
                item["numeric_similarity"],
                places=6
            )


if __name__ == "__main__":

    unittest.main(verbosity=2)