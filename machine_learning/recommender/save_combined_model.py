from pathlib import Path
from datetime import datetime, timezone
import hashlib

import joblib
import sklearn
import pandas as pd
import numpy as np

from machine_learning.recommender.combined_recommender import (
    df,
    FEATURES,
    PROVINCES,
    numeric_features,
    text_features,
    vectorizer,
    NUMERIC_WEIGHT,
    TEXT_WEIGHT,
    DATASET_PATH
)


# ==========================================================
# 1. MODEL CONFIGURATION
# ==========================================================

BASE_DIR = Path(__file__).resolve().parents[2]

MODEL_PATH = (
    BASE_DIR / "machine_learning" / "models"
    / "combined_recommender_model.joblib"
)

MODEL_VERSION = "1.0.0"


# ==========================================================
# 2. SAVE COMBINED MODEL
# ==========================================================

def save_model():

    MODEL_PATH.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    # Dataset fingerprint for reproducibility
    dataset_hash = hashlib.sha256(
        DATASET_PATH.read_bytes()
    ).hexdigest()

    # Store fitted components and configuration
    model_bundle = {
        "model_version": MODEL_VERSION,

        "created_at": datetime.now(
            timezone.utc
        ).isoformat(),

        "destinations": df,
        "features": FEATURES,
        "provinces": PROVINCES,

        "numeric_features": numeric_features,
        "text_features": text_features,
        "vectorizer": vectorizer,

        "numeric_weight": NUMERIC_WEIGHT,
        "text_weight": TEXT_WEIGHT,

        "dataset_hash": dataset_hash,
        "destination_count": len(df),

        "library_versions": {
            "scikit_learn": sklearn.__version__,
            "pandas": pd.__version__,
            "numpy": np.__version__,
            "joblib": joblib.__version__
        }
    }

    # Save model locally
    joblib.dump(
        model_bundle,
        MODEL_PATH,
        compress=3
    )

    print("=" * 60)
    print("GANTAVYA360 - COMBINED MODEL SERIALIZATION")
    print("=" * 60)

    print("Model version:", MODEL_VERSION)

    print("Destination records:", len(df))

    print(
        "Numerical features:",
        len(FEATURES)
    )

    print(
        "TF-IDF features:",
        len(vectorizer.vocabulary_)
    )

    print(
        "Numerical feature shape:",
        numeric_features.shape
    )

    print(
        "Text feature shape:",
        text_features.shape
    )

    print(
        "Numerical weight:",
        NUMERIC_WEIGHT
    )

    print(
        "Textual weight:",
        TEXT_WEIGHT
    )

    print("\nDataset SHA-256:")
    print(dataset_hash)

    print("\nLibrary versions:")

    for library, version in model_bundle[
        "library_versions"
    ].items():

        print(f"{library}: {version}")

    print("\nModel saved to:")
    print(MODEL_PATH)

    file_size = MODEL_PATH.stat().st_size / 1024

    print(f"\nModel file size: {file_size:.2f} KB")

    print("\n" + "=" * 60)
    print("COMBINED MODEL SAVED SUCCESSFULLY")
    print("=" * 60)


if __name__ == "__main__":

    save_model()