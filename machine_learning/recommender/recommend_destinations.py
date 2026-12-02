from pathlib import Path
import math

import pandas as pd
import joblib

# Project root directory
BASE_DIR = Path(__file__).resolve().parents[2]

# Saved model location
MODEL_PATH = (
    BASE_DIR / "machine_learning" / "models"
    / "destination_knn_model.joblib"
)

# Load our locally generated model
bundle = joblib.load(MODEL_PATH)

model = bundle["model"]
features = bundle["features"]
destinations = bundle["destinations"]
score_scale = bundle["score_scale"]


# Validate user input
def get_score(feature):
    while True:
        try:
            score = float(
                input(f"{feature.capitalize()} (0-5): ")
            )

            if math.isfinite(score) and 0 <= score <= 5:
                return score

            print("Please enter a number between 0 and 5.")

        except ValueError:
            print("Invalid input. Please enter a number.")


# Collect travel preferences
print("=" * 60)
print("GANTAVYA360 - PERSONALIZED RECOMMENDATIONS")
print("=" * 60)

print("\nRate your travel interests from 0 to 5.")
print("0 = Not interested")
print("5 = Highly interested\n")

preferences = {}

for feature in features:
    preferences[feature] = get_score(feature)

# Reject an empty interest profile
if all(score == 0 for score in preferences.values()):
    print("\nPlease select at least one travel interest.")
    raise SystemExit

# Prepare user feature vector
user_vector = pd.DataFrame(
    [preferences],
    columns=features
) / score_scale

# Find five nearest destinations
distances, indices = model.kneighbors(user_vector)

# Display recommendations
print("\n" + "=" * 60)
print("YOUR TOP 5 RECOMMENDED DESTINATIONS")
print("=" * 60)

for rank, (distance, index) in enumerate(
    zip(distances[0], indices[0]), start=1
):
    destination = destinations.iloc[index]

    similarity = max(0, min(1, 1 - distance)) * 100

    print(f"\n{rank}. {destination['destination_name']}")
    print(f"Province: {destination['province_name']}")
    print(f"Similarity score: {similarity:.2f}%")
    print(f"Tags: {destination['tags']}")

    print("Interest profile:")

    for feature in features:
        print(
            f"  {feature.capitalize()}: "
            f"{destination[feature]}/5"
        )

print("\n" + "=" * 60)
print("RECOMMENDATION COMPLETED")
print("=" * 60)