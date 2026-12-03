from pathlib import Path

import numpy as np
import pandas as pd

from sklearn.base import clone

from sklearn.ensemble import (
    RandomForestRegressor,
    GradientBoostingRegressor
)

from sklearn.pipeline import Pipeline

from sklearn.model_selection import LeaveOneGroupOut

from sklearn.metrics import mean_absolute_error

from machine_learning.price_prediction.evaluate_baselines import (
    MAIN_PATH,
    SENSITIVITY_PATH,
    FEATURES,
    TARGET,
    GROUP_COLUMN,
    load_dataset,
    create_preprocessor,
    create_models,
    predict_duration_median,
    calculate_metrics
)


# ==========================================================
# 1. EXPERIMENT CONFIGURATION
# ==========================================================

BASE_DIR = Path(__file__).resolve().parents[2]

OUTPUT_DIR = (
    BASE_DIR / "datasets" / "processed"
    / "price_evaluation"
)

RANDOM_STATE = 42


# ==========================================================
# 2. CREATE TREE-BASED MODELS
# ==========================================================

def create_tree_models():

    return {

        "Random Forest": Pipeline([

            (
                "preprocessor",
                create_preprocessor()
            ),

            (
                "regressor",

                RandomForestRegressor(

                    n_estimators=300,

                    max_depth=6,

                    min_samples_leaf=3,

                    max_features=1.0,

                    random_state=RANDOM_STATE,

                    n_jobs=-1

                )
            )

        ]),

        "Gradient Boosting": Pipeline([

            (
                "preprocessor",
                create_preprocessor()
            ),

            (
                "regressor",

                GradientBoostingRegressor(

                    n_estimators=100,

                    learning_rate=0.05,

                    max_depth=2,

                    min_samples_leaf=3,

                    random_state=RANDOM_STATE

                )
            )

        ])

    }


# ==========================================================
# 3. COMBINED MODEL EVALUATION
# ==========================================================

def evaluate_models(df, dataset_name):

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

    # Combine previous and new models

    models = create_models()

    models.update(
        create_tree_models()
    )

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

    logo = LeaveOneGroupOut()


    # ======================================================
    # 4. LEAVE-ONE-GROUP-OUT CROSS-VALIDATION
    # ======================================================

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

        if not train_groups.isdisjoint(test_groups):

            raise ValueError(
                "Route-family data leakage detected."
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


        # --------------------------------------------------
        # Global median baseline
        # --------------------------------------------------

        fold_predictions["Global Median"] = (

            np.full(

                len(test_idx),

                float(y_train.median())

            )

        )


        # --------------------------------------------------
        # Duration-based median baseline
        # --------------------------------------------------

        fold_predictions[
            "Duration-Based Median"
        ] = predict_duration_median(

            X_train,

            y_train,

            X_test

        )


        # --------------------------------------------------
        # Train regression models
        # --------------------------------------------------

        for name, model in models.items():

            fitted_model = clone(model)

            fitted_model.fit(

                X_train,

                y_train

            )

            fold_predictions[name] = (

                fitted_model.predict(X_test)

            )


        # --------------------------------------------------
        # Store held-out predictions
        # --------------------------------------------------

        for name, predicted in (
            fold_predictions.items()
        ):

            predicted = np.maximum(
                predicted, 0
            )

            predictions[name][test_idx] = (
                predicted
            )

            mae = mean_absolute_error(

                y_test,

                predicted

            )

            fold_results.append({

                "dataset": dataset_name,

                "model": name,

                "route_family": held_out_family,

                "training_records": len(train_idx),

                "test_records": len(test_idx),

                "MAE_USD": mae

            })

            print(
                f"{name}: MAE = ${mae:.2f}"
            )


    # ======================================================
    # 5. OVERALL PERFORMANCE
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

        macro_mae = fold_df.loc[

            fold_df["model"].eq(name),

            "MAE_USD"

        ].mean()

        summary.append({

            "Model": name,

            **metrics,

            "Macro_Family_MAE": macro_mae

        })

    summary_df = pd.DataFrame(summary)

    summary_df = summary_df.sort_values(

        "MAE_USD"

    ).reset_index(drop=True)


    # ======================================================
    # 6. COMPARE WITH BASELINE MODELS
    # ======================================================

    baseline_names = [

        "Global Median",

        "Duration-Based Median",

        "Linear Regression",

        "Ridge Regression"

    ]

    best_baseline = summary_df.loc[

        summary_df["Model"].isin(
            baseline_names
        )

    ].iloc[0]

    baseline_mae = float(
        best_baseline["MAE_USD"]
    )

    if baseline_mae > 0:

        summary_df["MAE_Improvement_Percent"] = (

            (
                baseline_mae
                - summary_df["MAE_USD"]
            )

            / baseline_mae

            * 100

        )

    else:

        summary_df["MAE_Improvement_Percent"] = (
            np.nan
        )

    print("\n" + "=" * 70)

    print("OVERALL MODEL PERFORMANCE")

    print("=" * 70)

    print(

        summary_df.round(4)

        .to_string(index=False)

    )

    print("\nBEST BASELINE")

    print("Model:", best_baseline["Model"])

    print(f"MAE: ${baseline_mae:.2f}")

    print("\nBEST OVERALL MODEL")

    best = summary_df.iloc[0]

    print("Model:", best["Model"])

    print(f"MAE: ${best['MAE_USD']:.2f}")

    print(f"RMSE: ${best['RMSE_USD']:.2f}")

    print(f"R2: {best['R2']:.4f}")


    # ======================================================
    # 7. ROUTE-FAMILY PERFORMANCE
    # ======================================================

    print("\nROUTE FAMILY ERROR COMPARISON")

    print(

        fold_df.pivot(

            index="route_family",

            columns="model",

            values="MAE_USD"

        ).round(2).to_string()

    )


    # ======================================================
    # 8. SAVE HELD-OUT PREDICTIONS
    # ======================================================

    prediction_df = df[

        [

            "source_id",

            "trek_name",

            "route_family",

            "price_usd"

        ]

    ].copy()

    for name, predicted in predictions.items():

        safe_name = (

            name.lower()

            .replace(" ", "_")

            .replace("-", "_")

        )

        prediction_df[
            f"{safe_name}_prediction"
        ] = predicted

        prediction_df[
            f"{safe_name}_absolute_error"
        ] = np.abs(

            y.to_numpy() - predicted

        )

    OUTPUT_DIR.mkdir(

        parents=True,

        exist_ok=True

    )

    prefix = (

        dataset_name.lower()

        .replace(" ", "_")

    )

    summary_path = (

        OUTPUT_DIR

        / f"{prefix}_summary.csv"

    )

    fold_path = (

        OUTPUT_DIR

        / f"{prefix}_fold_results.csv"

    )

    prediction_path = (

        OUTPUT_DIR

        / f"{prefix}_predictions.csv"

    )

    summary_df.to_csv(

        summary_path,

        index=False

    )

    fold_df.to_csv(

        fold_path,

        index=False

    )

    prediction_df.to_csv(

        prediction_path,

        index=False

    )

    print("\nSaved evaluation files:")

    print(summary_path)

    print(fold_path)

    print(prediction_path)

    return summary_df


# ==========================================================
# 9. MAIN EXPERIMENT
# ==========================================================

def main():

    print("=" * 70)

    print(
        "GANTAVYA360 - TREE-BASED REGRESSION EVALUATION"
    )

    print("=" * 70)

    print("\nRandom Forest configuration:")

    print("Trees: 300")

    print("Maximum depth: 6")

    print("Minimum samples per leaf: 3")

    print("\nGradient Boosting configuration:")

    print("Trees: 100")

    print("Learning rate: 0.05")

    print("Maximum depth: 2")

    print("\nLoading main dataset...")

    main_df = load_dataset(MAIN_PATH)

    evaluate_models(

        main_df,

        "Main Experiment"

    )

    print("\nLoading sensitivity dataset...")

    sensitivity_df = load_dataset(

        SENSITIVITY_PATH

    )

    evaluate_models(

        sensitivity_df,

        "Sensitivity Experiment"

    )

    print("\n" + "=" * 70)

    print(
        "TREE-BASED REGRESSION EVALUATION COMPLETED"
    )

    print("=" * 70)


if __name__ == "__main__":

    main()