from pathlib import Path

import pandas as pd
from sklearn.neighbors import NearestNeighbors

# Project root
BASE_DIR = Path(__file__).resolve().parents[2]

DATASET_PATH = (
    BASE_DIR / "datasets" / "processed"
    / "nepal_destinations_cleaned.csv"
)

# Load cleaned dataset
df = pd.read_csv(DATASET_PATH)

# Exclude ambiguous records from this experiment
df = df[
    df["verification_status"] != "review_required"
].reset_index(drop=True)

FEATURES = [
    "culture",
    "adventure",
    "wildlife",
    "sightseeing",
    "history"
]

# Normalize interest scores
X = df[FEATURES] / 5.0

# Create both KNN models
cosine_model = NearestNeighbors(
    n_neighbors=5,
    metric="cosine",
    algorithm="brute"
)

euclidean_model = NearestNeighbors(
    n_neighbors=5,
    metric="euclidean",
    algorithm="brute"
)

cosine_model.fit(X)
euclidean_model.fit(X)

# Traveller test profiles
test_profiles = {
    "Adventure Traveller": [1, 5, 0, 5, 1],
    "History Traveller": [2, 0, 0, 2, 5],
    "Wildlife Traveller": [0, 1, 5, 3, 0],
    "Balanced Traveller": [3, 3, 3, 3, 3]
}


def display_results(model, user_vector, metric):

    distances, indices = model.kneighbors(
        user_vector
    )

    print(f"\n{metric.upper()} RESULTS")

    for rank, (distance, index) in enumerate(
        zip(distances[0], indices[0]), start=1
    ):
        destination = df.iloc[index]

        print(
            f"{rank}. "
            f"{destination['destination_name']} "
            f"({destination['province_name']})"
        )

        print(f"   Distance: {distance:.4f}")

        print(
            "   Interest profile:",
            destination[FEATURES].tolist()
        )


print("=" * 60)
print("GANTAVYA360 - DISTANCE METRIC COMPARISON")
print("=" * 60)

print("Available destination records:", len(df))

# Compare both models using identical inputs
for profile_name, scores in test_profiles.items():

    print("\n" + "=" * 60)
    print(profile_name.upper())
    print("User preferences:", scores)
    print("=" * 60)

    user_vector = pd.DataFrame(
        [scores], columns=FEATURES
    ) / 5.0

    display_results(
        cosine_model,
        user_vector,
        "Cosine"
    )

    display_results(
        euclidean_model,
        user_vector,
        "Euclidean"
    )

print("\n" + "=" * 60)
print("DISTANCE METRIC COMPARISON COMPLETED")
print("=" * 60)