import numpy as np
import pandas as pd

from sklearn.metrics.pairwise import cosine_similarity

from machine_learning.recommender.combined_recommender import (
    df,
    numeric_features,
    text_features,
    vectorizer
)


# ==========================================================
# 1. EXPERIMENT CONFIGURATION
# ==========================================================

WEIGHT_CONFIGURATIONS = [
    (1.00, 0.00),
    (0.90, 0.10),
    (0.80, 0.20),
    (0.70, 0.30),
    (0.60, 0.40),
    (0.50, 0.50),
    (0.00, 1.00)
]


# ==========================================================
# 2. TRAVELLER TEST PROFILES
# ==========================================================

TEST_PROFILES = [
    {
        "name": "Adventure Traveller",
        "scores": [1, 5, 0, 5, 1],
        "keywords": "hiking trekking mountains"
    },
    {
        "name": "Cultural Traveller",
        "scores": [5, 0, 0, 4, 5],
        "keywords": "temple historical palace"
    },
    {
        "name": "Wildlife Traveller",
        "scores": [0, 1, 5, 3, 0],
        "keywords": "wildlife national park forest"
    },
    {
        "name": "Nature Traveller",
        "scores": [1, 3, 3, 5, 0],
        "keywords": "lake waterfall hills"
    }
]


# ==========================================================
# 3. COMPARE FEATURE WEIGHTS
# ==========================================================

def compare_weights(profile):

    scores = np.asarray(
        profile["scores"],
        dtype=float
    ).reshape(1, -1) / 5.0

    user_text = vectorizer.transform(
        [profile["keywords"]]
    )

    if user_text.nnz == 0:
        print("No recognizable keywords.")
        return []

    numeric_similarity = cosine_similarity(
        scores,
        numeric_features
    ).flatten()

    text_similarity = cosine_similarity(
        user_text,
        text_features
    ).flatten()

    summary = []

    print("\n" + "=" * 60)
    print(profile["name"].upper())
    print("=" * 60)

    print("Interest scores:", profile["scores"])
    print("Keywords:", profile["keywords"])

    for numeric_weight, text_weight in WEIGHT_CONFIGURATIONS:

        combined_score = (
            numeric_weight * numeric_similarity
            + text_weight * text_similarity
        )

        results = df.copy()

        results["numeric_similarity"] = numeric_similarity
        results["text_similarity"] = text_similarity
        results["combined_score"] = combined_score

        results = results.sort_values(
            ["combined_score", "destination_id"],
            ascending=[False, True]
        ).head(5)

        print("\n" + "-" * 60)

        print(
            f"Numerical: {numeric_weight:.0%} | "
            f"Textual: {text_weight:.0%}"
        )

        for rank, (_, row) in enumerate(
            results.iterrows(),
            start=1
        ):

            print(
                f"{rank}. {row['destination_name']} "
                f"- {row['combined_score']:.4f}"
            )

        mean_numeric = results[
            "numeric_similarity"
        ].mean()

        mean_text = results[
            "text_similarity"
        ].mean()

        print(
            "Mean numerical similarity:",
            round(mean_numeric, 4)
        )

        print(
            "Mean text similarity:",
            round(mean_text, 4)
        )

        summary.append({
            "traveller": profile["name"],
            "numeric_weight": numeric_weight,
            "text_weight": text_weight,
            "mean_numeric": mean_numeric,
            "mean_text": mean_text,
            "top_destination": results.iloc[0][
                "destination_name"
            ]
        })

    return summary


# ==========================================================
# 4. MAIN EXPERIMENT
# ==========================================================

def main():

    print("=" * 60)
    print("GANTAVYA360 - FEATURE WEIGHT COMPARISON")
    print("=" * 60)

    print("Available destinations:", len(df))
    print("Weight configurations:", len(WEIGHT_CONFIGURATIONS))
    print("Traveller profiles:", len(TEST_PROFILES))

    all_results = []

    for profile in TEST_PROFILES:

        all_results.extend(
            compare_weights(profile)
        )

    if all_results:

        summary_df = pd.DataFrame(all_results)

        overall_summary = summary_df.groupby(
            ["numeric_weight", "text_weight"]
        )[
            ["mean_numeric", "mean_text"]
        ].mean().reset_index()

        print("\n" + "=" * 60)
        print("OVERALL FEATURE WEIGHT SUMMARY")
        print("=" * 60)

        print(
            overall_summary.round(4).to_string(
                index=False
            )
        )

    print("\n" + "=" * 60)
    print("FEATURE WEIGHT COMPARISON COMPLETED")
    print("=" * 60)


if __name__ == "__main__":

    main()