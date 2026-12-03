from pathlib import Path

import numpy as np
import pandas as pd

from sklearn.base import clone
from sklearn.compose import ColumnTransformer
from sklearn.preprocessing import (
    OneHotEncoder,
    StandardScaler
)
from sklearn.pipeline import Pipeline
from sklearn.linear_model import LinearRegression, Ridge
from sklearn.model_selection import LeaveOneGroupOut
from sklearn.metrics import (
    mean_absolute_error,
    mean_squared_error,
    r2_score
)


# ==========================================================
# 1. DATASET CONFIGURATION
# ==========================================================

BASE_DIR = Path(__file__).resolve().parents[2]

DATASET_DIR = BASE_DIR / "datasets" / "processed"

MAIN_PATH = (
    DATASET_DIR / "nepal_trekking_experiment.csv"
)

SENSITIVITY_PATH = (
    DATASET_DIR / "nepal_trekking_sensitivity.csv"
)

NUMERICAL_FEATURES = [
    "duration_days",
    "max_altitude_m",
    "heli_mentioned",
    "luxury_mentioned"
]

CATEGORICAL_FEATURES = [
    "difficulty",
    "accommodation",
    "best_season",
    "agency"
]

FEATURES = (
    NUMERICAL_FEATURES + CATEGORICAL_FEATURES
)

TARGET = "price_usd"

GROUP_COLUMN = "route_family"


# ==========================================================
# 2. LOAD EXPERIMENTAL DATA
# ==========================================================

def load_dataset(path):

    df = pd.read_csv(path)

    # Exclude the package covering two route families
    # to reduce potential cross-family leakage.

    cross_family_mask = (
        df["trek_name"]
        .str.casefold()
        .str.contains("annapurna", regex=False)
        &
        df["trek_name"]
        .str.casefold()
        .str.contains("everest", regex=False)
    )

    excluded_count = int(cross_family_mask.sum())

    df = df.loc[
        ~cross_family_mask
    ].reset_index(drop=True)

    required_columns = (
        FEATURES + [TARGET, GROUP_COLUMN]
    )

    if df[required_columns].isna().any().any():

        raise ValueError(
            "Missing values in experimental data."
        )

    if df[GROUP_COLUMN].nunique() < 2:

        raise ValueError(
            "At least two route families are required."
        )

    print(
        "Cross-family packages excluded:",
        excluded_count
    )

    return df


# ==========================================================
# 3. PREPROCESSING PIPELINE
# ==========================================================

def create_preprocessor():

    return ColumnTransformer(

        transformers=[

            (
                "numerical",
                StandardScaler(),
                NUMERICAL_FEATURES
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


def create_models():

    return {

        "Linear Regression": Pipeline([

            (
                "preprocessor",
                create_preprocessor()
            ),

            (
                "regressor",
                LinearRegression()
            )

        ]),

        "Ridge Regression": Pipeline([

            (
                "preprocessor",
                create_preprocessor()
            ),

            (
                "regressor",
                Ridge(alpha=1.0)
            )

        ])

    }


# ==========================================================
# 4. DURATION-BASED MEDIAN BASELINE
# ==========================================================

def duration_band(days):

    if days <= 7:
        return "1-7 days"

    if days <= 14:
        return "8-14 days"

    if days <= 21:
        return "15-21 days"

    return "22+ days"


def predict_duration_median(
    X_train,
    y_train,
    X_test
):

    training_data = pd.DataFrame({

        "duration_band": X_train[
            "duration_days"
        ].apply(duration_band).to_numpy(),

        "price": y_train.to_numpy()

    })

    medians = (

        training_data
        .groupby("duration_band")["price"]
        .median()

    )

    global_median = float(y_train.median())

    test_bands = X_test[
        "duration_days"
    ].apply(duration_band)

    predictions = (

        test_bands
        .map(medians)
        .fillna(global_median)
        .to_numpy()

    )

    return predictions


# ==========================================================
# 5. EVALUATION METRICS
# ==========================================================

def calculate_metrics(actual, predicted):

    return {

        "MAE_USD": mean_absolute_error(
            actual,
            predicted
        ),

        "RMSE_USD": np.sqrt(
            mean_squared_error(
                actual,
                predicted
            )
        ),

        "R2": r2_score(
            actual,
            predicted
        )

    }


# ==========================================================
# 6. GROUPED CROSS-VALIDATION
# ==========================================================

def evaluate_dataset(df, dataset_name):

    print("\n" + "=" * 70)
    print(dataset_name.upper())
    print("=" * 70)

    print("Records:", len(df))

    print(
        "Route families:",
        df[GROUP_COLUMN].nunique()
    )

    X = df[FEATURES].copy()

    y = df[TARGET].copy()

    groups = df[GROUP_COLUMN].copy()

    logo = LeaveOneGroupOut()

    models = create_models()

    model_names = [

        "Global Median",

        "Duration-Based Median",

        *models.keys()

    ]

    predictions = {

        name: np.full(len(df), np.nan)

        for name in model_names

    }

    fold_results = []

    # Every route family is held out once

    for fold, (train_idx, test_idx) in enumerate(

        logo.split(X, y, groups),

        start=1

    ):

        X_train = X.iloc[train_idx]
        X_test = X.iloc[test_idx]

        y_train = y.iloc[train_idx]
        y_test = y.iloc[test_idx]

        train_groups = set(
            groups.iloc[train_idx]
        )

        test_groups = set(
            groups.iloc[test_idx]
        )

        # Ensure no route family overlap

        assert train_groups.isdisjoint(
            test_groups
        )

        held_out_family = ", ".join(
            sorted(test_groups)
        )

        print("\n" + "-" * 70)

        print(
            f"Fold {fold}: "
            f"{held_out_family}"
        )

        print(
            f"Training: {len(train_idx)} | "
            f"Testing: {len(test_idx)}"
        )

        fold_predictions = {}

        # Baseline 1: Global median

        fold_predictions["Global Median"] = (
            np.full(
                len(test_idx),
                float(y_train.median())
            )
        )

        # Baseline 2: Duration-based median

        fold_predictions[
            "Duration-Based Median"
        ] = predict_duration_median(
            X_train,
            y_train,
            X_test
        )

        # Baselines 3 and 4:
        # Linear Regression and Ridge Regression

        for name, model in models.items():

            fitted_model = clone(model)

            fitted_model.fit(
                X_train,
                y_train
            )

            fold_predictions[name] = (
                fitted_model.predict(X_test)
            )

        # Save held-out predictions

        for name, predicted in (
            fold_predictions.items()
        ):

            predicted = np.maximum(
                predicted, 0
            )

            predictions[name][test_idx] = (
                predicted
            )

            fold_mae = mean_absolute_error(
                y_test,
                predicted
            )

            fold_results.append({

                "model": name,

                "route_family": held_out_family,

                "test_records": len(test_idx),

                "MAE_USD": fold_mae

            })

            print(
                f"{name}: "
                f"MAE = ${fold_mae:.2f}"
            )


    # ======================================================
    # 7. OVERALL OUT-OF-FOLD PERFORMANCE
    # ======================================================

    fold_df = pd.DataFrame(fold_results)

    summary = []

    for name, predicted in predictions.items():

        if not np.isfinite(predicted).all():

            raise ValueError(
                f"Incomplete predictions for {name}"
            )

        metrics = calculate_metrics(
            y,
            predicted
        )

        family_mae = fold_df.loc[
            fold_df["model"].eq(name),
            "MAE_USD"
        ].mean()

        summary.append({

            "Model": name,

            **metrics,

            "Macro_Family_MAE": family_mae

        })

    summary_df = pd.DataFrame(summary)

    summary_df = summary_df.sort_values(
        "MAE_USD"
    )

    print("\n" + "=" * 70)

    print("OVERALL BASELINE PERFORMANCE")

    print("=" * 70)

    print(

        summary_df.round(4)
        .to_string(index=False)

    )

    print("\nROUTE FAMILY ERROR COMPARISON")

    print(

        fold_df.pivot(

            index="route_family",

            columns="model",

            values="MAE_USD"

        ).round(2).to_string()

    )

    print("\nLowest overall MAE:")

    best = summary_df.iloc[0]

    print("Model:", best["Model"])

    print(
        f"MAE: ${best['MAE_USD']:.2f}"
    )

    return summary_df


# ==========================================================
# 8. MAIN EXPERIMENT
# ==========================================================

def main():

    print("=" * 70)

    print(
        "GANTAVYA360 - BASELINE REGRESSION EVALUATION"
    )

    print("=" * 70)

    print("\nNumerical features:")

    for feature in NUMERICAL_FEATURES:

        print("-", feature)

    print("\nCategorical features:")

    for feature in CATEGORICAL_FEATURES:

        print("-", feature)

    print("\nLoading main dataset...")

    main_df = load_dataset(MAIN_PATH)

    evaluate_dataset(

        main_df,

        "Main Experiment"

    )

    print("\nLoading sensitivity dataset...")

    sensitivity_df = load_dataset(
        SENSITIVITY_PATH
    )

    evaluate_dataset(

        sensitivity_df,

        "Sensitivity Experiment"

    )

    print("\n" + "=" * 70)

    print(
        "BASELINE REGRESSION EVALUATION COMPLETED"
    )

    print("=" * 70)


if __name__ == "__main__":

    main()