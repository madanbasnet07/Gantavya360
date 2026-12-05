from pathlib import Path
import argparse

import numpy as np
import pandas as pd

from sklearn.compose import ColumnTransformer
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.pipeline import Pipeline
from sklearn.model_selection import LeaveOneGroupOut
from sklearn.linear_model import LinearRegression, Ridge
from sklearn.ensemble import (
    RandomForestRegressor,
    GradientBoostingRegressor
)
from sklearn.metrics import (
    mean_absolute_error,
    mean_squared_error,
    r2_score
)

BASE_DIR = Path(__file__).resolve().parents[2]

DATA_PATH = (
    BASE_DIR / "datasets" / "processed"
    / "nepal_trekking_combined_candidates.csv"
)

OUTPUT_DIR = (
    BASE_DIR / "datasets" / "processed"
    / "combined_price_evaluation"
)

NUMERIC_FEATURES = [
    "duration_days",
    "heli_mentioned",
    "luxury_mentioned"
]

CATEGORICAL_FEATURES = [
    "agency_normalized"
]

FEATURES = NUMERIC_FEATURES + CATEGORICAL_FEATURES

TARGET = "price_usd"


def create_models():

    return {
        "Linear Regression": LinearRegression(),

        "Ridge Regression": Ridge(alpha=1.0),

        "Random Forest": RandomForestRegressor(
            n_estimators=300,
            max_depth=6,
            min_samples_leaf=3,
            random_state=42,
            n_jobs=-1
        ),

        "Gradient Boosting": GradientBoostingRegressor(
            n_estimators=100,
            learning_rate=0.05,
            max_depth=2,
            min_samples_leaf=3,
            random_state=42
        )
    }


def create_pipeline(model):

    preprocessing = ColumnTransformer(
        transformers=[
            (
                "numeric",
                StandardScaler(),
                NUMERIC_FEATURES
            ),
            (
                "categorical",
                OneHotEncoder(
                    handle_unknown="ignore",
                    sparse_output=False
                ),
                CATEGORICAL_FEATURES
            )
        ]
    )

    return Pipeline([
        ("preprocessing", preprocessing),
        ("model", model)
    ])


def duration_band(days):

    if days <= 7:
        return "1-7"

    if days <= 14:
        return "8-14"

    if days <= 21:
        return "15-21"

    return "22+"


def duration_median_predict(train, test):

    train = train.copy()

    train["duration_band"] = (
        train["duration_days"].apply(duration_band)
    )

    medians = train.groupby(
        "duration_band"
    )[TARGET].median()

    fallback = train[TARGET].median()

    return np.array([
        medians.get(duration_band(days), fallback)
        for days in test["duration_days"]
    ])


def calculate_metrics(actual, predicted):

    return {
        "MAE": mean_absolute_error(
            actual, predicted
        ),

        "RMSE": np.sqrt(
            mean_squared_error(actual, predicted)
        ),

        "R2": r2_score(
            actual, predicted
        )
    }


def evaluate_dataset(df, experiment_name):

    df = df.reset_index(drop=True)

    print("\n" + "=" * 65)
    print("EXPERIMENT:", experiment_name)
    print("=" * 65)

    print("\nRecords:", len(df))

    print("\nSources:")
    print(df["source"].value_counts())

    print("\nRoute families:")
    print(df["route_family"].value_counts())

    if df["route_family"].nunique() < 3:

        raise ValueError(
            "Insufficient route families for evaluation."
        )

    required = FEATURES + [
        TARGET,
        "route_family"
    ]

    if df[required].isna().any().any():

        raise ValueError(
            "Missing required model features."
        )

    groups = df["route_family"]

    logo = LeaveOneGroupOut()

    prediction_rows = []
    fold_rows = []

    for train_idx, test_idx in logo.split(
        df[FEATURES],
        df[TARGET],
        groups
    ):

        train = df.iloc[train_idx].copy()
        test = df.iloc[test_idx].copy()

        region = test["route_family"].iloc[0]

        actual = test[TARGET].to_numpy()

        print(
            "\nTesting region:", region,
            "| Training:", len(train),
            "| Testing:", len(test)
        )

        predictions = {}

        # Baseline 1: Global median

        predictions["Global Median"] = np.full(
            len(test),
            train[TARGET].median()
        )

        # Baseline 2: Duration-based median

        predictions["Duration Median"] = (
            duration_median_predict(train, test)
        )

        # Train and evaluate four ML algorithms

        for model_name, model in create_models().items():

            pipeline = create_pipeline(model)

            pipeline.fit(
                train[FEATURES],
                train[TARGET]
            )

            predicted = pipeline.predict(
                test[FEATURES]
            )

            predictions[model_name] = np.maximum(
                predicted,
                0
            )

        # Store results

        for model_name, predicted in predictions.items():

            fold_mae = mean_absolute_error(
                actual,
                predicted
            )

            print(
                f"{model_name:22s}"
                f" MAE: ${fold_mae:,.2f}"
            )

            fold_rows.append({
                "model": model_name,
                "route_family": region,
                "train_count": len(train),
                "test_count": len(test),
                "MAE": fold_mae
            })

            for position, (_, row) in enumerate(
                test.iterrows()
            ):

                prediction_rows.append({
                    "package_id": row["package_id"],
                    "trek_name": row["trek_name"],
                    "source": row["source"],
                    "route_family": region,
                    "model": model_name,
                    "actual_price": actual[position],
                    "predicted_price": predicted[position]
                })

    predictions_df = pd.DataFrame(prediction_rows)

    folds_df = pd.DataFrame(fold_rows)

    summary_rows = []

    for model_name, results in predictions_df.groupby(
        "model"
    ):

        metrics = calculate_metrics(
            results["actual_price"],
            results["predicted_price"]
        )

        macro_mae = folds_df.loc[
            folds_df["model"] == model_name,
            "MAE"
        ].mean()

        summary_rows.append({
            "model": model_name,
            **metrics,
            "macro_family_MAE": macro_mae
        })

    summary = pd.DataFrame(
        summary_rows
    ).sort_values("MAE")

    print("\n" + "=" * 65)
    print("FINAL MODEL COMPARISON")
    print("=" * 65)

    print(
        summary.round(4).to_string(index=False)
    )

    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    summary.to_csv(
        OUTPUT_DIR / f"{experiment_name}_summary.csv",
        index=False
    )

    folds_df.to_csv(
        OUTPUT_DIR / f"{experiment_name}_folds.csv",
        index=False
    )

    predictions_df.to_csv(
        OUTPUT_DIR / f"{experiment_name}_predictions.csv",
        index=False
    )

    print("\nResults saved:", OUTPUT_DIR)

    print(
        "\nBest model by MAE:",
        summary.iloc[0]["model"]
    )

    print(
        "\nExploratory evaluation only."
    )


def main():

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--include-kaggle",
        action="store_true",
        help="Include Kaggle after confirming reuse rights."
    )

    args = parser.parse_args()

    df = pd.read_csv(DATA_PATH)

    candidates = df.loc[
        df["quality_candidate"] == True
    ].copy()

    authorized = candidates.loc[
        candidates["source"].eq("TourRadar")
        & candidates["reuse_permission"].eq("authorized")
    ].copy()

    evaluate_dataset(
        authorized,
        "tourradar_only"
    )

    if args.include_kaggle:

        combined = candidates.loc[
            candidates["source"].eq("Kaggle")
            | (
                candidates["source"].eq("TourRadar")
                & candidates["reuse_permission"].eq("authorized")
            )
        ].copy()

        evaluate_dataset(
            combined,
            "combined_candidates"
        )


if __name__ == "__main__":

    main()