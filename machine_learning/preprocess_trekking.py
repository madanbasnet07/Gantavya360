from pathlib import Path

import re
import pandas as pd


# ==========================================================
# 1. DATASET CONFIGURATION
# ==========================================================

BASE_DIR = Path(__file__).resolve().parents[1]

RAW_PATH = (
    BASE_DIR / "datasets" / "raw"
    / "nepal_trekking_kaggle_raw.csv"
)

OUTPUT_PATH = (
    BASE_DIR / "datasets" / "processed"
    / "nepal_trekking_processed.csv"
)


# ==========================================================
# 2. VALUE CLEANING FUNCTIONS
# ==========================================================

def normalize_text(value):

    if pd.isna(value):
        return None

    text = str(value).replace("\\n", " ")

    return re.sub(r"\s+", " ", text).strip()


def clean_price(value):

    text = normalize_text(value)

    if not text:
        return None

    text = text.replace(",", "")

    match = re.fullmatch(
        r"\$\s*(\d+(?:\.\d+)?)\s*USD",
        text,
        flags=re.IGNORECASE
    )

    if not match:
        return None

    return float(match.group(1))


def clean_duration(value):

    text = normalize_text(value)

    if not text:
        return None

    match = re.fullmatch(
        r"(\d+)\s*days?",
        text,
        flags=re.IGNORECASE
    )

    if not match:
        return None

    return int(match.group(1))


def clean_altitude(value):

    text = normalize_text(value)

    if not text:
        return None

    text = text.replace(",", "")

    match = re.fullmatch(
        r"(\d+(?:\.\d+)?)\s*m",
        text,
        flags=re.IGNORECASE
    )

    if not match:
        return None

    return float(match.group(1))


# ==========================================================
# 3. CATEGORICAL STANDARDIZATION
# ==========================================================

def clean_difficulty(value):

    text = normalize_text(value)

    if not text:
        return None

    text = text.lower()

    mapping = {
        "easy": "Easy",
        "moderate": "Moderate",
        "demanding": "Demanding",
        "strenuous": "Strenuous",
        "challenging": "Challenging",

        "easy to moderate": "Easy to Moderate",
        "easy-moderate": "Easy to Moderate",

        "moderate+demanding": "Moderate to Demanding",
        "moderate-hard": "Moderate to Hard",

        "demanding+challenging": (
            "Demanding to Challenging"
        ),

        "light+moderate": "Light to Moderate"
    }

    return mapping.get(text, text.title())


def clean_accommodation(value):

    text = normalize_text(value)

    if not text:
        return None

    text = text.lower()

    mapping = {

        "hotel/guesthouse": "Hotel/Guesthouse",
        "hotel/guesthouses": "Hotel/Guesthouse",
        "hotel/guest houses": "Hotel/Guesthouse",

        "hotel/teahouse": "Hotel/Teahouse",
        "hotel/teahouses": "Hotel/Teahouse",

        "hotel/lodges": "Hotel/Lodges",

        "hotel/luxury lodges": "Hotel/Luxury Lodges",

        "teahouses/lodges": "Teahouse/Lodges"
    }

    return mapping.get(text, text.title())


def clean_season(value):

    text = normalize_text(value)

    if not text:
        return None

    text = text.lower()

    text = text.replace("setpt", "sept")
    text = text.replace(".", "")

    text = re.sub(
        r"\bsept\b",
        "september",
        text
    )

    text = re.sub(
        r"\bjan\b",
        "january",
        text
    )

    text = re.sub(
        r"\bdec\b",
        "december",
        text
    )

    text = re.sub(
        r"\bnov\b",
        "november",
        text
    )

    text = re.sub(
        r"\s*-\s*",
        " - ",
        text
    )

    text = re.sub(
        r"\s*&\s*",
        " & ",
        text
    )

    return text.title()


def clean_agency(value):

    text = normalize_text(value)

    if not text:
        return None

    text = text.lower()

    mapping = {

        "https://www.himalayanglacier.com":
            "Himalayan Glacier",

        "https://www.nepalhikingteam.com":
            "Nepal Hiking Team",

        "https://www.adventurehimalayacircuit.com":
            "Adventure Himalaya Circuit"
    }

    return mapping.get(
        text.rstrip("/"),
        text
    )


# ==========================================================
# 4. MAIN PREPROCESSING FUNCTION
# ==========================================================

def preprocess_dataset():

    if not RAW_PATH.is_file():

        raise FileNotFoundError(
            f"Dataset not found: {RAW_PATH}"
        )

    raw_df = pd.read_csv(RAW_PATH)

    print("=" * 70)
    print("GANTAVYA360 - TREKKING DATA PREPROCESSING")
    print("=" * 70)

    print("\nOriginal records:", len(raw_df))

    df = raw_df.rename(columns={

        "Unnamed: 0": "source_id",
        "Trek": "trek_name",
        "Cost": "price_usd",
        "Time": "duration_days",
        "Trip Grade": "difficulty",
        "Max Altitude": "max_altitude_m",
        "Accomodation": "accommodation",
        "Best Travel Time": "best_season",
        "Contact or Book your Trip": "agency_url"

    }).copy()

    # Preserve original row identifier for auditing

    df["trek_name"] = df[
        "trek_name"
    ].apply(normalize_text)

    df["price_usd"] = df[
        "price_usd"
    ].apply(clean_price)

    df["duration_days"] = df[
        "duration_days"
    ].apply(clean_duration)

    df["max_altitude_m"] = df[
        "max_altitude_m"
    ].apply(clean_altitude)

    df["difficulty"] = df[
        "difficulty"
    ].apply(clean_difficulty)

    df["accommodation"] = df[
        "accommodation"
    ].apply(clean_accommodation)

    df["best_season"] = df[
        "best_season"
    ].apply(clean_season)

    df["agency_url"] = df[
        "agency_url"
    ].apply(normalize_text)

    df["agency"] = df[
        "agency_url"
    ].apply(clean_agency)

    # Group identifier for future train/test splitting

    df["trek_group"] = (
        df["trek_name"]
        .str.casefold()
        .str.strip()
    )


    # ======================================================
    # 5. DATA VALIDATION
    # ======================================================

    print("\nMISSING OR UNPARSED VALUES")

    print(df.isna().sum().to_string())

    invalid_mask = (

        df.isna().any(axis=1)

        | df["price_usd"].le(0)

        | df["duration_days"].le(0)

        | df["max_altitude_m"].le(0)

    )

    invalid_records = df[invalid_mask]

    print(
        "\nInvalid records:",
        len(invalid_records)
    )

    if not invalid_records.empty:

        print("\nOriginal invalid records:")

        print(
            raw_df.loc[invalid_mask]
            .to_string(index=False)
        )

    df = df.loc[~invalid_mask].copy()


    # ======================================================
    # 6. IDENTIFY NORMALIZED DUPLICATES
    # ======================================================

    duplicate_columns = [

        "trek_group",
        "price_usd",
        "duration_days",
        "difficulty",
        "max_altitude_m",
        "accommodation",
        "best_season",
        "agency"

    ]

    duplicate_mask = df.duplicated(
        subset=duplicate_columns,
        keep=False
    )

    print("\nNORMALIZED DUPLICATE AUDIT")

    print(
        "Records involved in duplicate groups:",
        duplicate_mask.sum()
    )

    duplicate_rows = df.loc[
        duplicate_mask
    ].sort_values(
        ["trek_group", "agency", "price_usd"]
    )

    if not duplicate_rows.empty:

        print(
            duplicate_rows[
                [
                    "source_id",
                    "trek_name",
                    "price_usd",
                    "duration_days",
                    "agency"
                ]
            ].head(30).to_string(index=False)
        )

    # Keep potential duplicates for manual review

    df["duplicate_review_required"] = (
        duplicate_mask
    )


    # ======================================================
    # 7. PRICE DISTRIBUTION
    # ======================================================

    print("\nPRICE STATISTICS (USD)")

    print(
        df["price_usd"]
        .describe()
        .round(2)
        .to_string()
    )

    print("\nTOP 10 MOST FREQUENT PRICES")

    print(
        df["price_usd"]
        .value_counts()
        .head(10)
        .to_string()
    )

    print("\nPRICE DISTRIBUTION BY AGENCY")

    print(

        df.groupby("agency")["price_usd"]
        .agg(
            ["count", "min", "median", "mean", "max"]
        )
        .round(2)
        .to_string()

    )

    print("\n$1499 PRICE RECORDS BY AGENCY")

    print(

        df.loc[
            df["price_usd"].eq(1499),
            "agency"
        ]
        .value_counts()
        .to_string()

    )


    # ======================================================
    # 8. NUMERICAL FEATURE STATISTICS
    # ======================================================

    print("\nNUMERICAL FEATURE STATISTICS")

    print(

        df[
            [
                "price_usd",
                "duration_days",
                "max_altitude_m"
            ]
        ]
        .describe()
        .round(2)
        .to_string()

    )

    print("\nSTANDARDIZED DIFFICULTY")

    print(
        df["difficulty"]
        .value_counts()
        .to_string()
    )

    print("\nSTANDARDIZED ACCOMMODATION")

    print(
        df["accommodation"]
        .value_counts()
        .to_string()
    )

    print("\nSTANDARDIZED SEASONS")

    print(
        df["best_season"]
        .value_counts()
        .to_string()
    )


    # ======================================================
    # 9. SAVE PROCESSED DATASET
    # ======================================================

    df["duration_days"] = (
        df["duration_days"].astype(int)
    )

    OUTPUT_PATH.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    df.to_csv(
        OUTPUT_PATH,
        index=False,
        encoding="utf-8"
    )

    print("\nFINAL PREPROCESSING SUMMARY")

    print("Original records:", len(raw_df))

    print(
        "Invalid records excluded:",
        len(invalid_records)
    )

    print("Processed records:", len(df))

    print(
        "Unique trek groups:",
        df["trek_group"].nunique()
    )

    print(
        "Unique agencies:",
        df["agency"].nunique()
    )

    print(
        "Potential duplicate records:",
        df["duplicate_review_required"].sum()
    )

    print("\nFIRST FIVE PROCESSED RECORDS")

    print(df.head().to_string(index=False))

    print("\nSaved to:")
    print(OUTPUT_PATH)

    print("\n" + "=" * 70)
    print("TREKKING DATA PREPROCESSING COMPLETED")
    print("=" * 70)


if __name__ == "__main__":

    preprocess_dataset()