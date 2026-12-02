from pathlib import Path

import pandas as pd
import joblib

from sklearn.neighbors import NearestNeighbors

# Project root directory
BASE_DIR = Path(__file__).resolve().parents[2]

# Dataset and model paths
DATASET_PATH = (
    BASE_DIR / "datasets" / "processed"
    / "nepal_destinations_processed.csv"
)

MODEL_PATH = (
    BASE_DIR / "machine_learning" / "models"
    / "destination_knn_model.joblib"
)

# Load processed dataset
df = pd.read_csv(DATASET_PATH)

# Select recommendation features
FEATURES = [
    "culture",
    "adventure",
    "wildlife",
    "sightseeing",
    "history"
]

X = df[FEATURES] / 5.0

# Initialize KNN model
model = NearestNeighbors(
    n_neighbors=5,
    metric="cosine",
    algorithm="brute"
)

# Fit the model
model.fit(X)

# Create model directory
MODEL_PATH.parent.mkdir(
    parents=True, exist_ok=True
)

# Save model and associated information
joblib.dump({
    "model": model,
    "features": FEATURES,
    "destinations": df,
    "score_scale": 5.0
}, MODEL_PATH)

print("=" * 60)
print("GANTAVYA360 - KNN MODEL FITTING")
print("=" * 60)

print("Dataset records:", len(df))
print("Input features:", FEATURES)
print("Number of neighbors:", 5)
print("Distance metric: Cosine")

print("\nModel saved to:")
print(MODEL_PATH)

print("\nKNN MODEL FITTED SUCCESSFULLY")
print("=" * 60)