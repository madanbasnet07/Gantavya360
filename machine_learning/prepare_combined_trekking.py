from pathlib import Path
import re
import pandas as pd

# ==========================================================
# CONFIGURATION
# ==========================================================

BASE_DIR = Path(__file__).resolve().parents[1]

DATA_DIR = BASE_DIR / "datasets" / "processed"

KAGGLE_PATH = DATA_DIR / "nepal_trekking_deduplicated.csv"

TOURRADAR_PATH = DATA_DIR / "nepal_trekking_tourradar_cleaned.csv"

OUTPUT_PATH = DATA_DIR / "nepal_trekking_combined_candidates.csv"


# ==========================================================
# NORMALIZE TEXT
# ==========================================================

def normalize_text(value):

    value = str(value).lower().strip()

    value = re.sub(r"[^a-z0-9]+", " ", value)

    return " ".join(value.split())


# ==========================================================
# IDENTIFY TREKKING REGIONS
# ==========================================================

def classify_region(name):

    name = normalize_text(name)

    regions = {
        "Everest": [
            "everest", "gokyo", "kalapathar",
            "pikey peak"
        ],

        "Annapurna-Manaslu": [
            "annapurna", "mardi himal",
            "poon hill", "ghorepani",
            "manaslu", "tsum valley",
            "khopra", "kopra",
            "nar phu", "royal trek"
        ],

        "Langtang-Helambu": [
            "langtang", "lantang", "helambu",
            "tamang heritage", "gosaikunda",
            "gosainkunda", "gosainkund"
        ],

        "Mustang": ["mustang"],

        "Kanchenjunga": ["kanchenjunga"],

        "Makalu": ["makalu"],

        "Rara": ["rara"],

        "Kathmandu Valley": [
            "chisapani", "nagarkot",
            "dhulikhel", "banthali",
            "kathmandu rim"
        ]
    }

    matches = [
        region
        for region, keywords in regions.items()
        if any(keyword in name for keyword in keywords)
    ]

    if len(matches) > 1:
        return "Multiple regions"

    if len(matches) == 1:
        return matches[0]

    return "Unknown"


# ==========================================================
# CHECK PACKAGE SCOPE
# ==========================================================

def check_scope(name, region):

    name = normalize_text(name)

    excluded = [
        "tibet",
        "kangshung",
        "marathon",
        "nepal experience tour",
        "nepal trekking and everest himalaya heli tour",
        "nepal hiking and culture tour",
        "nepal soft adventure tour"
    ]

    if any(term in name for term in excluded):
        return "out_of_scope"

    if region in ["Unknown", "Multiple regions"]:
        return "review_required"

    if "heritage tour" in name:
        return "review_required"

    return "candidate"


# ==========================================================
# DERIVE FEATURES FROM PACKAGE NAME
# ==========================================================

def add_features(df):

    names = df["trek_name"].apply(normalize_text)

    df["route_family"] = df["trek_name"].apply(
        classify_region
    )

    df["heli_mentioned"] = names.str.contains(
        r"\b(?:heli|helicopter)\b",
        regex=True
    ).astype(int)

    df["luxury_mentioned"] = names.str.contains(
        r"\bluxury\b",
        regex=True
    ).astype(int)

    df["scope_status"] = [
        check_scope(name, region)
        for name, region in zip(
            df["trek_name"],
            df["route_family"]
        )
    ]

    df["agency_normalized"] = df["agency"].apply(
        normalize_text
    )

    return df


# ==========================================================
# MAIN PREPARATION
# ==========================================================

def prepare_dataset():

    print("=" * 65)
    print("GANTAVYA360 - COMBINED TREKKING PREPARATION")
    print("=" * 65)

    kaggle = pd.read_csv(KAGGLE_PATH)

    tourradar = pd.read_csv(TOURRADAR_PATH)

    print("\nKaggle records:", len(kaggle))
    print("TourRadar records:", len(tourradar))

    # Source tracking

    kaggle["package_id"] = (
        "KG-" + kaggle["source_id"].astype(str)
    )

    tourradar["package_id"] = (
        "TR-" + tourradar["tour_id"].astype(str)
    )

    kaggle["source"] = "Kaggle"

    tourradar["source"] = "TourRadar"

    kaggle["reuse_permission"] = "not_verified"

    kaggle["source_url"] = (
        "https://www.kaggle.com/datasets/"
        "bibekrai44/nepal-treking-dataset"
    )

    kaggle["price_basis_raw"] = "Not specified"

    kaggle["price_type"] = "catalogue_price"

    kaggle["price_unit"] = "Not verified"

    kaggle["currency_basis"] = "USD in source"

    tourradar["price_verification_status"] = (
        tourradar["verification_status"]
    )

    # Standardized columns

    columns = [
        "package_id",
        "trek_name",
        "agency",
        "duration_days",
        "price_usd",
        "max_altitude_m",
        "difficulty",
        "accommodation",
        "best_season",
        "source",
        "source_url",
        "price_basis_raw",
        "price_type",
        "price_unit",
        "currency_basis",
        "price_verification_status",
        "reuse_permission"
    ]

    combined = pd.concat(
        [
            kaggle[columns],
            tourradar[columns]
        ],
        ignore_index=True
    )

    # Validate required features

    combined["price_usd"] = pd.to_numeric(
        combined["price_usd"],
        errors="raise"
    )

    combined["duration_days"] = pd.to_numeric(
        combined["duration_days"],
        errors="raise"
    )

    required = [
        "package_id",
        "trek_name",
        "agency",
        "price_usd",
        "duration_days"
    ]

    if combined[required].isna().any().any():
        raise ValueError("Missing required values.")

    if combined["package_id"].duplicated().any():
        raise ValueError("Duplicate package IDs.")

    if (
        (combined["price_usd"] <= 0).any()
        or (combined["duration_days"] <= 0).any()
    ):
        raise ValueError("Invalid price or duration.")

    # Region and derived features

    combined = add_features(combined)

    # Identify potential cross-source overlaps

    combined["cross_source_review"] = False

    match_columns = [
        "agency_normalized",
        "route_family",
        "duration_days"
    ]

    for _, group in combined.groupby(match_columns):

        if group["source"].nunique() > 1:

            combined.loc[
                group.index,
                "cross_source_review"
            ] = True

    # Preliminary eligibility for further quality review

    combined["quality_candidate"] = (
        combined["scope_status"].eq("candidate")
        & combined["price_verification_status"].ne(
            "review_required"
        )
        & ~combined["cross_source_review"]
    )

    # Prices and permissions require final verification.

    combined["training_ready"] = False

    combined.to_csv(
        OUTPUT_PATH,
        index=False,
        encoding="utf-8-sig"
    )

    # ======================================================
    # SUMMARY
    # ======================================================

    print("\n" + "=" * 65)
    print("COMBINED DATASET SUMMARY")
    print("=" * 65)

    print("\nTotal records:", len(combined))

    print("\nRecords by source:")

    print(combined["source"].value_counts())

    print("\nRecords by trekking region:")

    print(combined["route_family"].value_counts())

    print("\nPackage scope:")

    print(combined["scope_status"].value_counts())

    print("\nPrice verification status:")

    print(
        combined["price_verification_status"].value_counts()
    )

    print("\nPossible cross-source overlaps:")

    overlaps = combined[
        combined["cross_source_review"]
    ]

    print(
        overlaps[
            [
                "trek_name",
                "agency",
                "duration_days",
                "price_usd",
                "source"
            ]
        ].to_string(index=False)
    )

    print("\nPackages requiring scope review:")

    print(
        combined.loc[
            combined["scope_status"] != "candidate",
            [
                "trek_name",
                "source",
                "scope_status"
            ]
        ].to_string(index=False)
    )

    print("\nPreliminary quality candidates:")

    print(
        combined.groupby("source")[
            "quality_candidate"
        ].sum()
    )

    print(
        "\nTotal quality candidates:",
        combined["quality_candidate"].sum()
    )

    print("\nMissing values:")

    print(combined.isna().sum())

    print("\nSaved:", OUTPUT_PATH)

    print("\n" + "=" * 65)
    print("COMBINED DATASET PREPARATION COMPLETED")
    print("=" * 65)


if __name__ == "__main__":

    prepare_dataset()