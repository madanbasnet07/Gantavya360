from pathlib import Path
import pandas as pd

# Project root
BASE_DIR = Path(__file__).resolve().parent.parent

# Processed dataset
DATASET_PATH = (
    BASE_DIR / "datasets" / "processed"
    / "nepal_destinations_processed.csv"
)

df = pd.read_csv(DATASET_PATH)

FEATURES = [
    "culture",
    "adventure",
    "wildlife",
    "sightseeing",
    "history"
]

print("=" * 60)
print("GANTAVYA360 - DESTINATION DATA QUALITY AUDIT")
print("=" * 60)

# 1. Duplicate destination names
normalized_names = (
    df["destination_name"]
    .str.strip()
    .str.casefold()
)

duplicates = df[
    normalized_names.duplicated(keep=False)
]

print("\n1. DUPLICATE DESTINATION NAMES")
print("Records found:", len(duplicates))
print(
    duplicates[
        ["destination_id", "destination_name",
         "province_name"]
    ].to_string(index=False)
)

# 2. Invalid interest scores
invalid_scores = df[
    ~df[FEATURES].apply(
        lambda column: column.between(0, 5)
    ).all(axis=1)
]

print("\n2. INVALID INTEREST SCORES")
print("Records found:", len(invalid_scores))

# 3. All-zero interest profiles
zero_profiles = df[
    (df[FEATURES] == 0).all(axis=1)
]

print("\n3. ALL-ZERO INTEREST PROFILES")
print("Records found:", len(zero_profiles))
print(
    zero_profiles[
        ["destination_name", "province_name"]
    ].to_string(index=False)
)

# 4. Identical interest profiles
profile_counts = (
    df.groupby(FEATURES)
    .size()
    .reset_index(name="count")
    .sort_values("count", ascending=False)
)

print("\n4. IDENTICAL INTEREST PROFILES")
print("Unique profiles:", len(profile_counts))
print("\nTen most repeated profiles:")
print(profile_counts.head(10).to_string(index=False))

# 5. Lowercase destination names
lowercase_names = df[
    df["destination_name"].str.islower()
]

print("\n5. LOWERCASE DESTINATION NAMES")
print("Records found:", len(lowercase_names))
print(
    lowercase_names[
        ["destination_id", "destination_name"]
    ].to_string(index=False)
)

# 6. Known geographical issue
suspected_records = df[
    df["destination_name"].str.contains(
        "askot", case=False, na=False
    )
]

print("\n6. KNOWN GEOGRAPHICAL ISSUE")
print(suspected_records.to_string(index=False))

# 7. Province distribution
print("\n7. PROVINCE DISTRIBUTION")
print(df["province_name"].value_counts())

print("\n" + "=" * 60)
print("DATA QUALITY AUDIT COMPLETED")
print("=" * 60)