from pathlib import Path
import pandas as pd

# Project root directory
BASE_DIR = Path(__file__).resolve().parent.parent

# Input and output paths
INPUT_PATH = (
    BASE_DIR / "datasets" / "raw"
    / "nepal_destinations_kaggle_raw.xlsx"
)

OUTPUT_PATH = (
    BASE_DIR / "datasets" / "processed"
    / "nepal_destinations_processed.csv"
)

# Load original dataset
df = pd.read_excel(INPUT_PATH)

original_count = len(df)

print("=" * 60)
print("GANTAVYA360 - DATA PREPROCESSING")
print("=" * 60)

# Rename columns
df = df.rename(columns={
    "pID": "destination_id",
    "pName": "destination_name",
    "province": "province_code"
})

# Clean destination names
df["destination_name"] = (
    df["destination_name"].str.strip()
)

# Standardize tags
df["tags"] = df["tags"].apply(
    lambda value: ", ".join(
        tag.strip().lower()
        for tag in str(value).split(",")
        if tag.strip()
    )
)

# Map province codes to province names
province_mapping = {
    1: "Koshi",
    2: "Madhesh",
    3: "Bagmati",
    4: "Gandaki",
    5: "Lumbini",
    6: "Karnali",
    7: "Sudurpashchim"
}

df["province_name"] = df["province_code"].map(
    province_mapping
)

# Define ML interest features
features = [
    "culture",
    "adventure",
    "wildlife",
    "sightseeing",
    "history"
]

# Validate interest scores
for feature in features:
    df[feature] = pd.to_numeric(
        df[feature], errors="coerce"
    )

    if not df[feature].between(0, 5).all():
        raise ValueError(
            f"Invalid scores found in {feature}"
        )

# Check province mapping
if df["province_name"].isna().any():
    raise ValueError("Invalid province codes found")

# Remove identical duplicate rows
df = df.drop_duplicates()

# Check destination IDs
if df["destination_id"].duplicated().any():
    raise ValueError("Duplicate destination IDs found")

# Check missing values
if df.isnull().any().any():
    raise ValueError("Missing values detected")

# Create output directory
OUTPUT_PATH.parent.mkdir(
    parents=True, exist_ok=True
)

# Save processed dataset
df.to_csv(
    OUTPUT_PATH,
    index=False,
    encoding="utf-8"
)

# Display preprocessing results
print("\nOriginal records:", original_count)
print("Processed records:", len(df))
print("Total columns:", len(df.columns))
print("Missing values:", df.isnull().sum().sum())
print("Duplicate IDs:", df["destination_id"].duplicated().sum())

print("\nDESTINATIONS BY PROVINCE")
print(df["province_name"].value_counts())

print("\nPROCESSED DATA PREVIEW")
print(df.head().to_string(index=False))

print("\nSaved to:")
print(OUTPUT_PATH)

print("\n" + "=" * 60)
print("PREPROCESSING COMPLETED SUCCESSFULLY")
print("=" * 60)
