from pathlib import Path
import pandas as pd

# Project root
BASE_DIR = Path(__file__).resolve().parent.parent

INPUT_PATH = (
    BASE_DIR / "datasets" / "processed"
    / "nepal_destinations_processed.csv"
)

OUTPUT_PATH = (
    BASE_DIR / "datasets" / "processed"
    / "nepal_destinations_cleaned.csv"
)

df = pd.read_csv(INPUT_PATH)

original_count = len(df)

print("=" * 60)
print("GANTAVYA360 - DESTINATION DATA CLEANING")
print("=" * 60)

# Exclude confirmed foreign destination
# Confirmed foreign destinations
# ID 487: Askot Sanctuary, India
excluded_ids = [487]

# Katarniaghat Wildlife Sanctuary, India
# Source:
# https://bahraich.nic.in/tourist-place/katarniaghat-wildlife-sanctuary/

foreign_records = df[
    df["destination_name"]
    .str.strip()
    .str.casefold()
    .eq("katarniaghat wildlife sanctuary, bahraich")
]

excluded_ids.extend(
    foreign_records["destination_id"].tolist()
)

excluded_ids = sorted(set(excluded_ids))

excluded = df[
    df["destination_id"].isin(excluded_ids)
]

print("\nEXCLUDED RECORDS")
print(excluded[
    ["destination_id", "destination_name"]
].to_string(index=False))

df = df[
    ~df["destination_id"].isin(excluded_ids)
].copy()

# Correct known capitalization issues
name_corrections = {
    46: "Kerabar, Morang",
    52: "Khumjung",
    450: "Mugu",
    484: "Jauljibi, Dharchula",
    485: "Kali River",
    486: "Om Parbat",
    491: "Saipal Base Camp",
    496: "Khaptad Region"
}

for destination_id, corrected_name in name_corrections.items():
    df.loc[
        df["destination_id"] == destination_id,
        "destination_name"
    ] = corrected_name

# Add geographical verification status
df["verification_status"] = "unverified"

# Flag suspicious or ambiguous records
review_ids = [156, 199, 227, 288, 484, 485, 486]

df.loc[
    df["destination_id"].isin(review_ids),
    "verification_status"
] = "review_required"

# Save cleaned dataset
df.to_csv(
    OUTPUT_PATH,
    index=False,
    encoding="utf-8"
)

print("\nCLEANING SUMMARY")
print("Original records:", original_count)
print("Excluded records:", len(excluded))
print("Remaining records:", len(df))
print("Name corrections:", len(name_corrections))

print("\nVERIFICATION STATUS")
print(df["verification_status"].value_counts())

print("\nSaved to:")
print(OUTPUT_PATH)

print("\nDATA CLEANING COMPLETED")
print("=" * 60)
