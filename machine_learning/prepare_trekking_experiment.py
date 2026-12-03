from pathlib import Path

import pandas as pd


# ==========================================================
# 1. DATASET CONFIGURATION
# ==========================================================

BASE_DIR = Path(__file__).resolve().parents[1]

DATASET_PATH = (
    BASE_DIR / "datasets" / "processed"
    / "nepal_trekking_deduplicated.csv"
)

OUTPUT_PATH = (
    BASE_DIR / "datasets" / "processed"
    / "nepal_trekking_experiment.csv"
)

SENSITIVITY_PATH = (
    BASE_DIR / "datasets" / "processed"
    / "nepal_trekking_sensitivity.csv"
)


# ==========================================================
# 2. ROUTE FAMILY GROUPING
# ==========================================================

def assign_route_family(trek_name):

    name = str(trek_name).casefold().strip()

    # Conservative grouping of overlapping routes

    if any(word in name for word in [
        "annapurna",
        "manaslu",
        "tsum",
        "mardi",
        "poon hill",
        "khopra",
        "nar phu",
        "royal trek"
    ]):

        return "Annapurna-Manaslu"

    if any(word in name for word in [
        "everest",
        "gokyo",
        "kalapathar"
    ]):

        return "Everest"

    if any(word in name for word in [
        "langtang",
        "helambu",
        "gosaikunda",
        "gosainkunda",
        "tamang"
    ]):

        return "Langtang-Helambu"

    if "mustang" in name:

        return "Mustang"

    if "kanchenjunga" in name:

        return "Kanchenjunga"

    if "makalu" in name:

        return "Makalu"

    if "rara" in name:

        return "Rara"

    return "Unassigned"


# ==========================================================
# 3. PACKAGE ELIGIBILITY
# ==========================================================

def identify_scope_issue(trek_name):

    name = str(trek_name).casefold().strip()

    if "marathon" in name:

        return "Non-trekking event"

    if name in [
        "nepal experience tour",
        "nepal hiking and culture tour",
        "nepal trekking and everest himalaya heli tour"
    ]:

        return "Mixed or general tour"

    if any(word in name for word in [
        "tibet",
        "kangshung"
    ]):

        return "Geographical scope review"

    return ""


# ==========================================================
# 4. ADD PACKAGE CHARACTERISTICS
# ==========================================================

def add_package_features(df):

    df = df.copy()

    names = df["trek_name"].str.casefold()

    df["heli_mentioned"] = (
        names.str.contains(
            r"\b(?:heli|helicopter)\b",
            regex=True
        ).astype(int)
    )

    df["luxury_mentioned"] = (
        names.str.contains(
            r"\bluxury\b",
            regex=True
        ).astype(int)
    )

    return df


# ==========================================================
# 5. PREPARE EXPERIMENT
# ==========================================================

def prepare_experiment():

    df = pd.read_csv(DATASET_PATH)

    print("=" * 70)
    print("GANTAVYA360 - TREKKING EXPERIMENT PREPARATION")
    print("=" * 70)

    print("\nOriginal deduplicated records:", len(df))

    df["route_family"] = df[
        "trek_name"
    ].apply(assign_route_family)

    df["scope_issue"] = df[
        "trek_name"
    ].apply(identify_scope_issue)

    df = add_package_features(df)

    # Exclude unsuitable or unresolved records

    excluded_mask = (

        df["scope_issue"].ne("")

        | df["route_family"].eq("Unassigned")

    )

    excluded = df.loc[excluded_mask].copy()

    print("\n1. EXCLUDED OR UNRESOLVED PACKAGES")

    print("Total:", len(excluded))

    if not excluded.empty:

        print(

            excluded[
                [
                    "trek_name",
                    "price_usd",
                    "route_family",
                    "scope_issue"
                ]
            ].to_string(index=False)

        )

    experimental_df = df.loc[
        ~excluded_mask
    ].copy()


    # ======================================================
    # 6. PREPARE SENSITIVITY DATASET
    # ======================================================

    # Remove questionable price records only for
    # a separate sensitivity experiment

    sensitivity_df = experimental_df.loc[

        experimental_df[
            "price_verification_status"
        ].ne("review_required")

    ].copy()


    # ======================================================
    # 7. ROUTE FAMILY DISTRIBUTION
    # ======================================================

    print("\n2. ROUTE FAMILY DISTRIBUTION")

    family_counts = pd.DataFrame({

        "main_experiment":

            experimental_df[
                "route_family"
            ].value_counts(),

        "sensitivity_experiment":

            sensitivity_df[
                "route_family"
            ].value_counts()

    })

    print(

        family_counts
        .fillna(0)
        .astype(int)
        .to_string()

    )

    print("\n3. PACKAGE CHARACTERISTICS")

    print(
        "Helicopter mentioned:",
        experimental_df[
            "heli_mentioned"
        ].sum()
    )

    print(
        "Luxury mentioned:",
        experimental_df[
            "luxury_mentioned"
        ].sum()
    )


    # ======================================================
    # 8. FAMILY-WISE PRICE STATISTICS
    # ======================================================

    print("\n4. FAMILY-WISE PRICE STATISTICS")

    print(

        experimental_df
        .groupby("route_family")["price_usd"]
        .agg(
            ["count", "min", "median", "mean", "max"]
        )
        .round(2)
        .to_string()

    )

    print("\n5. ALL EXPERIMENTAL ROUTE ASSIGNMENTS")

    print(

        experimental_df[
            [
                "trek_name",
                "route_family",
                "agency",
                "price_usd",
                "price_verification_status"
            ]
        ].sort_values(
            ["route_family", "trek_name"]
        ).to_string(index=False)

    )


    # ======================================================
    # 9. DATASET SUMMARY
    # ======================================================

    for label, dataset in [
        ("Main experiment", experimental_df),
        ("Sensitivity experiment", sensitivity_df)
    ]:

        print("\n" + "-" * 70)

        print(label.upper())

        print("Records:", len(dataset))

        print(
            "Unique trek names:",
            dataset["trek_group"].nunique()
        )

        print(
            "Route families:",
            dataset["route_family"].nunique()
        )

        print(
            "Agencies:",
            dataset["agency"].nunique()
        )

        print(
            "Questionable price records:",
            dataset["price_verification_status"]
            .eq("review_required").sum()
        )

        print("\nPrice statistics:")

        print(
            dataset["price_usd"]
            .describe()
            .round(2)
            .to_string()
        )


    # ======================================================
    # 10. SAVE EXPERIMENTAL DATASETS
    # ======================================================

    OUTPUT_PATH.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    experimental_df.to_csv(
        OUTPUT_PATH,
        index=False,
        encoding="utf-8"
    )

    sensitivity_df.to_csv(
        SENSITIVITY_PATH,
        index=False,
        encoding="utf-8"
    )

    print("\nMain experiment dataset:")
    print(OUTPUT_PATH)

    print("\nSensitivity experiment dataset:")
    print(SENSITIVITY_PATH)

    print("\n" + "=" * 70)
    print("TREKKING EXPERIMENT PREPARATION COMPLETED")
    print("=" * 70)


if __name__ == "__main__":

    prepare_experiment()