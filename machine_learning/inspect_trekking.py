from pathlib import Path

import pandas as pd


# ==========================================================
# 1. DATASET CONFIGURATION
# ==========================================================

BASE_DIR = Path(__file__).resolve().parents[1]

DATASET_PATH = (
    BASE_DIR / "datasets" / "raw"
    / "nepal_trekking_kaggle_raw.csv"
)


# ==========================================================
# 2. DATASET INSPECTION
# ==========================================================

def inspect_dataset():

    if not DATASET_PATH.is_file():

        raise FileNotFoundError(
            f"Dataset not found: {DATASET_PATH}"
        )

    df = pd.read_csv(DATASET_PATH)

    pd.set_option("display.max_columns", None)
    pd.set_option("display.width", 200)
    pd.set_option("display.max_colwidth", 80)

    print("=" * 70)
    print("GANTAVYA360 - TREKKING DATASET INSPECTION")
    print("=" * 70)

    # Basic information
    print("\n1. DATASET SHAPE")

    print("Total records:", df.shape[0])
    print("Total columns:", df.shape[1])

    # Column names
    print("\n2. COLUMN NAMES")

    for index, column in enumerate(
        df.columns,
        start=1
    ):

        print(f"{index}. {column}")

    # First five records
    print("\n3. FIRST FIVE RECORDS")

    print(df.head().to_string(index=False))

    # Data types
    print("\n4. DATA TYPES")

    print(df.dtypes.to_string())

    # Missing values
    print("\n5. MISSING VALUES")

    missing_summary = pd.DataFrame({
        "missing_count": df.isna().sum(),
        "missing_percentage": (
            df.isna().mean() * 100
        ).round(2)
    })

    print(missing_summary.to_string())

    # Duplicate rows
    print("\n6. EXACT DUPLICATE RECORDS")

    print(
        "Duplicate rows:",
        df.duplicated().sum()
    )

    # Unique values
    print("\n7. UNIQUE VALUE COUNTS")

    print(
        df.nunique(dropna=True).to_string()
    )

    # Numerical statistics
    print("\n8. NUMERICAL STATISTICS")

    numeric_df = df.select_dtypes(
        include="number"
    )

    if not numeric_df.empty:

        print(
            numeric_df.describe()
            .round(2)
            .to_string()
        )

    else:

        print("No numerical columns detected.")

    # Categorical statistics
    print("\n9. CATEGORICAL VALUE DISTRIBUTIONS")

    categorical_columns = df.select_dtypes(
        exclude="number"
    ).columns

    for column in categorical_columns:

        print("\n" + "-" * 70)

        print("Column:", column)

        print(
            "Unique values:",
            df[column].nunique()
        )

        print("Top 10 most frequent values:")

        print(
            df[column]
            .value_counts(dropna=False)
            .head(10)
            .to_string()
        )

    # Price-related columns
    print("\n10. POTENTIAL PRICE COLUMNS")

    price_columns = [

        column for column in df.columns

        if any(
            word in column.lower()
            for word in [
                "price",
                "cost",
                "usd",
                "amount"
            ]
        )
    ]

    if price_columns:

        for column in price_columns:

            print("\nColumn:", column)

            print(
                df[column]
                .head(15)
                .to_string(index=False)
            )

    else:

        print(
            "No obvious price column detected."
        )

    print("\n" + "=" * 70)
    print("TREKKING DATASET INSPECTION COMPLETED")
    print("=" * 70)


if __name__ == "__main__":

    inspect_dataset()