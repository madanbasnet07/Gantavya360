from pathlib import Path

import pandas as pd


# ==========================================================
# 1. DATASET CONFIGURATION
# ==========================================================

BASE_DIR = Path(__file__).resolve().parents[1]

DATASET_PATH = (
    BASE_DIR / "datasets" / "processed"
    / "nepal_trekking_processed.csv"
)

OUTPUT_PATH = (
    BASE_DIR / "datasets" / "processed"
    / "nepal_trekking_deduplicated.csv"
)

DUPLICATE_COLUMNS = [
    "trek_group",
    "price_usd",
    "duration_days",
    "difficulty",
    "max_altitude_m",
    "accommodation",
    "best_season",
    "agency"
]


# ==========================================================
# 2. ADVANCED DATASET AUDIT
# ==========================================================

def audit_dataset():

    df = pd.read_csv(DATASET_PATH)

    print("=" * 70)
    print("GANTAVYA360 - ADVANCED TREKKING DATA AUDIT")
    print("=" * 70)

    print("\n1. ORIGINAL PROCESSED DATASET")

    print("Records:", len(df))

    print(
        "Unique trek groups:",
        df["trek_group"].nunique()
    )

    # Identify repeated normalized package descriptions

    duplicate_groups = (
        df.groupby(
            DUPLICATE_COLUMNS,
            dropna=False
        )
        .size()
        .reset_index(name="repeat_count")
    )

    print("\n2. DUPLICATE GROUP DISTRIBUTION")

    print(
        duplicate_groups["repeat_count"]
        .value_counts()
        .sort_index()
        .to_string()
    )

    print("\nLargest repeated package groups:")

    print(
        duplicate_groups.sort_values(
            "repeat_count",
            ascending=False
        )[
            [
                "trek_group",
                "agency",
                "price_usd",
                "repeat_count"
            ]
        ].head(20).to_string(index=False)
    )


    # ======================================================
    # 3. CREATE DEDUPLICATED EXPERIMENTAL DATASET
    # ======================================================

    df = df.sort_values("source_id").copy()

    df["source_repeat_count"] = (

        df.groupby(
            DUPLICATE_COLUMNS,
            dropna=False
        )["source_id"]

        .transform("size")

    )

    clean_df = df.drop_duplicates(
        subset=DUPLICATE_COLUMNS,
        keep="first"
    ).copy()

    removed_count = len(df) - len(clean_df)

    clean_df = clean_df.reset_index(drop=True)

    clean_df["price_verification_status"] = (
        "unverified"
    )

    clean_df.loc[
        clean_df["agency"].eq("Himalayan Glacier")
        & clean_df["price_usd"].eq(1499),
        "price_verification_status"
    ] = "review_required"

    print("\n3. DEDUPLICATION SUMMARY")

    print("Original records:", len(df))

    print("Repeated rows removed:", removed_count)

    print("Remaining records:", len(clean_df))

    print(
        "Reduction percentage:",
        round(removed_count / len(df) * 100, 2)
    )

    print(
        "Unique trek groups:",
        clean_df["trek_group"].nunique()
    )

    print(
        "Remaining normalized duplicates:",
        clean_df.duplicated(
            subset=DUPLICATE_COLUMNS
        ).sum()
    )


    # ======================================================
    # 4. AGENCY DISTRIBUTION
    # ======================================================

    print("\n4. RECORD COUNTS BY AGENCY")

    agency_comparison = pd.DataFrame({

        "before": df["agency"].value_counts(),

        "after": clean_df["agency"].value_counts()

    })

    print(
        agency_comparison
        .fillna(0)
        .astype(int)
        .to_string()
    )


    # ======================================================
    # 5. PRICE DISTRIBUTION
    # ======================================================

    print("\n5. DEDUPLICATED PRICE STATISTICS")

    print(
        clean_df["price_usd"]
        .describe()
        .round(2)
        .to_string()
    )

    print("\nPRICE STATISTICS BY AGENCY")

    print(
        clean_df.groupby("agency")["price_usd"]
        .agg(
            ["count", "min", "median", "mean", "max"]
        )
        .round(2)
        .to_string()
    )

    print("\nTOP 10 MOST FREQUENT PRICES")

    print(
        clean_df["price_usd"]
        .value_counts()
        .head(10)
        .to_string()
    )

    print("\nPRICE VERIFICATION STATUS")

    print(
        clean_df["price_verification_status"]
        .value_counts()
        .to_string()
    )


    # ======================================================
    # 6. FEATURE CORRELATIONS
    # ======================================================

    print("\n6. NUMERICAL FEATURE CORRELATIONS")

    numeric_columns = [
        "price_usd",
        "duration_days",
        "max_altitude_m"
    ]

    print(

        clean_df[numeric_columns]
        .corr()
        .round(4)
        .to_string()

    )


    # ======================================================
    # 7. TREK GROUP ANALYSIS
    # ======================================================

    print("\n7. ALL UNIQUE TREK GROUPS")

    groups = (
        clean_df.groupby("trek_group")
        .agg(
            package_count=("source_id", "count"),
            agency_count=("agency", "nunique"),
            min_price=("price_usd", "min"),
            max_price=("price_usd", "max")
        )
        .reset_index()
    )

    print(groups.to_string(index=False))

    print("\nTREK GROUP SIZE DISTRIBUTION")

    print(
        groups["package_count"]
        .value_counts()
        .sort_index()
        .to_string()
    )


    # ======================================================
    # 8. CONFLICTING PRICES
    # ======================================================

    print("\n8. SAME AGENCY AND FEATURES, DIFFERENT PRICES")

    feature_columns = [

        column for column in DUPLICATE_COLUMNS

        if column != "price_usd"

    ]

    conflicts = (
        clean_df.groupby(feature_columns)["price_usd"]
        .agg(["count", "nunique", "min", "max"])
        .reset_index()
    )

    conflicts = conflicts[
        conflicts["nunique"] > 1
    ]

    print("Conflicting groups:", len(conflicts))

    if not conflicts.empty:

        print(
            conflicts.to_string(index=False)
        )


    # ======================================================
    # 9. SAVE DEDUPLICATED DATASET
    # ======================================================

    OUTPUT_PATH.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    clean_df.to_csv(
        OUTPUT_PATH,
        index=False,
        encoding="utf-8"
    )

    print("\n9. FINAL AUDIT SUMMARY")

    print("Original records:", len(df))

    print("Repeated rows removed:", removed_count)

    print("Remaining records:", len(clean_df))

    print(
        "Unique trek groups:",
        clean_df["trek_group"].nunique()
    )

    print(
        "Price records requiring review:",
        clean_df["price_verification_status"]
        .eq("review_required").sum()
    )

    print("\nSaved to:")
    print(OUTPUT_PATH)

    print("\n" + "=" * 70)
    print("ADVANCED TREKKING DATA AUDIT COMPLETED")
    print("=" * 70)


if __name__ == "__main__":

    audit_dataset()