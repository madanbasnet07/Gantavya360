from pathlib import Path

import joblib
import numpy as np

from sklearn.metrics.pairwise import cosine_similarity


# ==========================================================
# 1. MODEL CONFIGURATION
# ==========================================================

BASE_DIR = Path(__file__).resolve().parents[2]

MODEL_PATH = (
    BASE_DIR / "machine_learning" / "models"
    / "combined_recommender_model.joblib"
)


# ==========================================================
# 2. RECOMMENDATION ENGINE
# ==========================================================

class RecommendationEngine:

    def __init__(self, model_path=MODEL_PATH):

        model_path = Path(model_path)

        if not model_path.is_file():
            raise FileNotFoundError(
                f"Saved model not found: {model_path}"
            )

        # Load trusted locally generated model
        self.bundle = joblib.load(model_path)

        self.model_version = self.bundle["model_version"]

        self.df = self.bundle["destinations"]

        self.features = self.bundle["features"]
        self.provinces = self.bundle["provinces"]

        self.numeric_features = self.bundle[
            "numeric_features"
        ]

        self.text_features = self.bundle[
            "text_features"
        ]

        self.vectorizer = self.bundle["vectorizer"]

        self.numeric_weight = self.bundle[
            "numeric_weight"
        ]

        self.text_weight = self.bundle[
            "text_weight"
        ]

        # Validate loaded model dimensions
        if len(self.df) != self.numeric_features.shape[0]:
            raise ValueError(
                "Invalid numerical feature dimensions."
            )

        if len(self.df) != self.text_features.shape[0]:
            raise ValueError(
                "Invalid text feature dimensions."
            )

        if self.numeric_features.shape[1] != len(self.features):
            raise ValueError(
                "Numerical feature count mismatch."
            )

        if self.text_features.shape[1] != len(
            self.vectorizer.vocabulary_
        ):
            raise ValueError(
                "TF-IDF feature count mismatch."
            )


    # ======================================================
    # 3. VALIDATE USER INPUT
    # ======================================================

    def validate_preferences(
        self,
        scores,
        keywords,
        province,
        top_k
    ):

        scores = np.asarray(scores, dtype=float)

        if scores.shape != (len(self.features),):
            raise ValueError(
                "Exactly five interest scores are required."
            )

        if not np.isfinite(scores).all():
            raise ValueError(
                "Interest scores must be finite."
            )

        if np.any((scores < 0) | (scores > 5)):
            raise ValueError(
                "Interest scores must be between 0 and 5."
            )

        if np.all(scores == 0):
            raise ValueError(
                "Select at least one interest."
            )

        if not isinstance(keywords, str):
            raise ValueError(
                "Keywords must be text."
            )

        if province not in self.provinces:
            raise ValueError("Invalid province.")

        if (
            isinstance(top_k, bool)
            or not isinstance(top_k, int)
            or top_k < 1
        ):
            raise ValueError(
                "top_k must be a positive integer."
            )

        return scores


    # ======================================================
    # 4. GENERATE EXPLANATIONS
    # ======================================================

    def generate_explanation(
        self,
        row,
        scores,
        keywords,
        province
    ):

        reasons = []

        for feature, user_score in zip(
            self.features,
            scores
        ):

            destination_score = float(row[feature])

            if user_score >= 4 and destination_score >= 4:

                reasons.append(
                    f"Strong match for your "
                    f"{feature} interest "
                    f"({destination_score:g}/5)"
                )

        analyzer = self.vectorizer.build_analyzer()

        user_terms = set(analyzer(keywords))

        destination_terms = set(
            analyzer(str(row["tags"]))
        )

        matched_terms = sorted(
            user_terms
            .intersection(destination_terms)
            .intersection(self.vectorizer.vocabulary_)
        )

        if matched_terms:

            reasons.append(
                "Matching keywords: "
                + ", ".join(matched_terms)
            )

        if not reasons:

            reasons.append(
                "Ranked based on your overall "
                "interest profile"
            )

        if province != "All Nepal":

            reasons.append(
                f"Matches your preferred province: "
                f"{province}"
            )

        return reasons


    # ======================================================
    # 5. GENERATE RECOMMENDATIONS
    # ======================================================

    def recommend(
        self,
        scores,
        keywords="",
        province="All Nepal",
        top_k=5
    ):

        scores = self.validate_preferences(
            scores,
            keywords,
            province,
            top_k
        )

        # Numerical similarity
        user_vector = scores.reshape(1, -1) / 5.0

        numeric_similarity = cosine_similarity(
            user_vector,
            self.numeric_features
        ).flatten()

        # Textual similarity
        user_text = self.vectorizer.transform(
            [keywords]
        )

        text_similarity = cosine_similarity(
            user_text,
            self.text_features
        ).flatten()

        # Combined similarity
        if user_text.nnz > 0:

            combined_score = (
                self.numeric_weight * numeric_similarity
                + self.text_weight * text_similarity
            )

        else:

            combined_score = numeric_similarity

        # Prepare ranked results
        results = self.df.copy()

        results["numeric_similarity"] = numeric_similarity
        results["text_similarity"] = text_similarity
        results["combined_score"] = combined_score

        # Province filtering
        if province != "All Nepal":

            results = results[
                results["province_name"] == province
            ]

        results = results.sort_values(
            ["combined_score", "destination_id"],
            ascending=[False, True]
        ).head(top_k)

        # Convert results into JSON-compatible dictionaries
        recommendations = []

        for rank, (_, row) in enumerate(
            results.iterrows(),
            start=1
        ):

            recommendation = {

                "rank": rank,

                "destination_id": int(
                    row["destination_id"]
                ),

                "destination_name": str(
                    row["destination_name"]
                ),

                "province": str(
                    row["province_name"]
                ),

                "tags": str(row["tags"]),

                "numeric_similarity": round(
                    float(row["numeric_similarity"]),
                    6
                ),

                "text_similarity": round(
                    float(row["text_similarity"]),
                    6
                ),

                "combined_score": round(
                    float(row["combined_score"]),
                    6
                ),

                "match_percentage": round(
                    float(
                        np.clip(
                            row["combined_score"], 0, 1
                        )
                    ) * 100,
                    2
                ),

                "interest_profile": {
                    feature: float(row[feature])
                    for feature in self.features
                },

                "reasons": self.generate_explanation(
                    row,
                    scores,
                    keywords,
                    province
                ),

                "verification_status": str(
                    row["verification_status"]
                )
            }

            recommendations.append(recommendation)

        return recommendations


    # ======================================================
    # 6. MODEL INFORMATION
    # ======================================================

    def get_model_info(self):

        return {

            "model_version": self.model_version,

            "destination_count": len(self.df),

            "numerical_features": len(self.features),

            "tfidf_features": len(
                self.vectorizer.vocabulary_
            ),

            "numeric_weight": self.numeric_weight,

            "text_weight": self.text_weight,

            "created_at": self.bundle["created_at"],

            "dataset_hash": self.bundle["dataset_hash"]
        }


# ==========================================================
# 7. INITIAL SAVED-MODEL TEST
# ==========================================================

def main():

    engine = RecommendationEngine()

    print("=" * 60)
    print("GANTAVYA360 - SAVED MODEL ENGINE")
    print("=" * 60)

    print("\nMODEL INFORMATION")

    for key, value in engine.get_model_info().items():

        print(f"{key}: {value}")

    # Test traveller profile
    scores = [1, 5, 2, 5, 0]

    keywords = "hiking mountains lakes trekking"

    province = "Gandaki"

    results = engine.recommend(
        scores=scores,
        keywords=keywords,
        province=province,
        top_k=5
    )

    print("\nTOP 5 RECOMMENDATIONS")

    for destination in results:

        print("\n" + "-" * 60)

        print(
            f"{destination['rank']}. "
            f"{destination['destination_name']}"
        )

        print(
            "Province:",
            destination["province"]
        )

        print(
            "Match score:",
            f"{destination['match_percentage']:.2f}%"
        )

        print("Why recommended:")

        for reason in destination["reasons"]:

            print(f"  - {reason}")

        print(
            "Verification status:",
            destination["verification_status"]
        )

    print("\n" + "=" * 60)
    print("SAVED MODEL RECOMMENDATION COMPLETED")
    print("=" * 60)


if __name__ == "__main__":

    main()