from pathlib import Path

import numpy as np
import pandas as pd

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity


# ==========================================================
# 1. PROJECT CONFIGURATION
# ==========================================================

BASE_DIR = Path(__file__).resolve().parents[2]

DATASET_PATH = (
    BASE_DIR / "datasets" / "processed"
    / "nepal_destinations_cleaned.csv"
)

FEATURES = [
    "culture",
    "adventure",
    "wildlife",
    "sightseeing",
    "history"
]

PROVINCES = [
    "All Nepal",
    "Koshi",
    "Madhesh",
    "Bagmati",
    "Gandaki",
    "Lumbini",
    "Karnali",
    "Sudurpashchim"
]

NUMERIC_WEIGHT = 0.70
TEXT_WEIGHT = 0.30


# ==========================================================
# 2. LOAD AND PREPARE DATASET
# ==========================================================

df = pd.read_csv(DATASET_PATH)

# Exclude records requiring additional review
df = df[
    df["verification_status"] != "review_required"
].reset_index(drop=True)

# Prepare numerical features
numeric_features = df[FEATURES].to_numpy() / 5.0

# Prepare textual features
vectorizer = TfidfVectorizer(
    lowercase=True,
    ngram_range=(1, 2)
)

text_features = vectorizer.fit_transform(
    df["tags"].fillna("")
)


# ==========================================================
# 3. COMBINED RECOMMENDATION ENGINE
# ==========================================================

def recommend(scores, keywords="", top_k=5,
              province="All Nepal"):

    scores = np.asarray(scores, dtype=float)

    # Validate interest scores
    if scores.shape != (5,):
        raise ValueError(
            "Exactly five scores are required."
        )

    if not np.isfinite(scores).all():
        raise ValueError(
            "Scores must be finite numbers."
        )

    if np.any((scores < 0) | (scores > 5)):
        raise ValueError(
            "Scores must be between 0 and 5."
        )

    if np.all(scores == 0):
        raise ValueError(
            "Select at least one interest."
        )

    if province not in PROVINCES:
        raise ValueError("Invalid province.")

    if not isinstance(top_k, int) or top_k < 1:
        raise ValueError(
            "Number of recommendations must be "
            "a positive integer."
        )

    if not isinstance(keywords, str):
        raise ValueError("Keywords must be text.")

    # Numerical preference similarity
    user_vector = scores.reshape(1, -1) / 5.0

    numeric_similarity = cosine_similarity(
        user_vector,
        numeric_features
    ).flatten()

    # Text preference similarity
    user_text = vectorizer.transform([keywords])

    text_similarity = cosine_similarity(
        user_text,
        text_features
    ).flatten()

    # Combine numerical and textual similarities
    if user_text.nnz > 0:

        combined_score = (
            NUMERIC_WEIGHT * numeric_similarity
            + TEXT_WEIGHT * text_similarity
        )

    else:

        # Fall back to numerical similarity
        # when no recognizable keywords are provided
        combined_score = numeric_similarity

    # Prepare recommendation results
    results = df.copy()

    results["numeric_similarity"] = numeric_similarity
    results["text_similarity"] = text_similarity
    results["combined_score"] = combined_score

    # Apply province filter
    if province != "All Nepal":

        results = results[
            results["province_name"] == province
        ]

    # Rank destinations
    results = results.sort_values(
        ["combined_score", "destination_id"],
        ascending=[False, True]
    )

    return results.head(top_k).reset_index(drop=True)


# ==========================================================
# 4. GENERATE RECOMMENDATION EXPLANATIONS
# ==========================================================

def generate_explanation(
    row,
    scores,
    keywords,
    selected_province
):

    reasons = []

    # Explain strong numerical interest matches
    for feature, user_score in zip(FEATURES, scores):

        destination_score = float(row[feature])

        if user_score >= 4 and destination_score >= 4:

            reasons.append(
                f"Strong match for your "
                f"{feature} interest "
                f"({destination_score:g}/5)"
            )

    # Identify matching text preferences
    analyzer = vectorizer.build_analyzer()

    user_terms = set(analyzer(keywords))

    destination_terms = set(
        analyzer(str(row["tags"]))
    )

    matched_terms = sorted(
        user_terms.intersection(destination_terms)
        .intersection(vectorizer.vocabulary_)
    )

    if matched_terms:

        reasons.append(
            "Matching keywords: "
            + ", ".join(matched_terms)
        )

    # Fallback interest explanation
    if not reasons:

        reasons.append(
            "Ranked based on your overall "
            "interest profile"
        )

    # Explain province preference
    if selected_province != "All Nepal":

        if row["province_name"] == selected_province:

            reasons.append(
                f"Matches your preferred province: "
                f"{selected_province}"
            )

    return reasons


# ==========================================================
# 5. COLLECT USER INTERESTS
# ==========================================================

def collect_preferences():

    print("\nRate each interest from 0 to 5.")
    print("0 = Not interested")
    print("5 = Highly interested\n")

    scores = []

    for feature in FEATURES:

        while True:

            try:

                value = float(
                    input(
                        f"{feature.capitalize()} (0-5): "
                    )
                )

                if np.isfinite(value) and 0 <= value <= 5:

                    scores.append(value)
                    break

                print("Enter a number between 0 and 5.")

            except ValueError:

                print("Invalid input. Enter a number.")

    return scores


# ==========================================================
# 6. COLLECT PROVINCE PREFERENCE
# ==========================================================

def collect_province():

    print("\nSELECT PREFERRED PROVINCE")

    for index, province in enumerate(PROVINCES):

        print(f"{index}. {province}")

    while True:

        try:

            choice = int(
                input("Enter province number: ")
            )

            if 0 <= choice < len(PROVINCES):

                return PROVINCES[choice]

            print("Invalid province number.")

        except ValueError:

            print("Enter a valid number.")


# ==========================================================
# 7. DISPLAY RECOMMENDATION RESULTS
# ==========================================================

def display_results(
    results,
    scores,
    keywords,
    selected_province
):

    print("\n" + "=" * 60)
    print("GANTAVYA360 - COMBINED RECOMMENDER")
    print("=" * 60)

    print("Available records:", len(df))

    print(
        "TF-IDF features:",
        len(vectorizer.vocabulary_)
    )

    print("User interest scores:", scores)

    print(
        "Preferred activities:",
        keywords if keywords else "Not specified"
    )

    print("Selected province:", selected_province)

    print(
        f"Feature weights: "
        f"{NUMERIC_WEIGHT:.0%} numerical, "
        f"{TEXT_WEIGHT:.0%} textual "
        f"(when keywords are recognized)"
    )

    # Notify user when numerical fallback is used
    if keywords and vectorizer.transform([keywords]).nnz == 0:

        print(
            "\nNote: No recognizable keywords found. "
            "Using numerical interests only."
        )

    # Handle empty results
    if results.empty:

        print("\nNo matching destinations found.")
        print("Try selecting another province.")

        return

    print(
        f"\nTOP {len(results)} RECOMMENDATIONS"
    )

    for rank, (_, row) in enumerate(
        results.iterrows(),
        start=1
    ):

        print("\n" + "-" * 60)

        print(
            f"{rank}. {row['destination_name']}"
        )

        print("Province:", row["province_name"])

        print("Tags:", row["tags"])

        print(
            f"Numerical similarity: "
            f"{row['numeric_similarity']:.4f}"
        )

        print(
            f"Text similarity: "
            f"{row['text_similarity']:.4f}"
        )

        print(
            f"Combined score: "
            f"{row['combined_score']:.4f}"
        )

        print(
            f"Preference match score: "
            f"{row['combined_score'] * 100:.2f}%"
        )

        # Display interest profile
        print("\nDestination interest profile:")

        for feature in FEATURES:

            print(
                f"  {feature.capitalize()}: "
                f"{row[feature]:g}/5"
            )

        # Generate explanations
        print("\nWhy recommended:")

        reasons = generate_explanation(
            row,
            scores,
            keywords,
            selected_province
        )

        for reason in reasons:

            print(f"  - {reason}")

        # Display dataset verification status
        print(
            "\nVerification status:",
            row["verification_status"]
        )

    print("\n" + "=" * 60)
    print("COMBINED RECOMMENDATION COMPLETED")
    print("=" * 60)


# ==========================================================
# 8. MAIN PROGRAM
# ==========================================================

def main():

    print("=" * 60)
    print("GANTAVYA360 - TRAVEL PREFERENCES")
    print("=" * 60)

    # Collect numerical preferences
    scores = collect_preferences()

    if all(score == 0 for score in scores):

        print("\nSelect at least one interest.")

        return

    # Collect textual preferences
    print(
        "\nExamples: hiking, temples, lakes, wildlife"
    )

    keywords = input(
        "Preferred activities (optional): "
    ).strip()

    # Collect province
    selected_province = collect_province()

    # Generate recommendations
    results = recommend(
        scores=scores,
        keywords=keywords,
        top_k=5,
        province=selected_province
    )

    # Display results
    display_results(
        results,
        scores,
        keywords,
        selected_province
    )


# ==========================================================
# 9. PROGRAM ENTRY POINT
# ==========================================================

if __name__ == "__main__":

    main()