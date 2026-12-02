from pathlib import Path
import pandas as pd

# Locate the project root directory
BASE_DIR = Path(__file__).resolve().parent.parent

# Define the dataset location
DATASET_PATH = (
    BASE_DIR
    / "datasets"
    / "raw"
    / "nepal_destinations_kaggle_raw.xlsx"
)

# Load the dataset
df = pd.read_excel(DATASET_PATH)

print("=" * 60)
print("GANTAVYA360 - DESTINATION DATASET ANALYSIS")
print("=" * 60)

# Dataset dimensions
print("\n1. DATASET DIMENSIONS")
print("Total rows:", df.shape[0])
print("Total columns:", df.shape[1])

# Column names
print("\n2. COLUMN NAMES")
print(df.columns.tolist())

# Preview first five records
print("\n3. FIRST FIVE RECORDS")
print(df.head().to_string(index=False))

# Data types
print("\n4. DATA TYPES")
print(df.dtypes)

# Missing values
print("\n5. MISSING VALUES")
print(df.isnull().sum())

# Duplicate records
print("\n6. DUPLICATE RECORDS")
print(df.duplicated().sum())

# Statistical summary
print("\n7. STATISTICAL SUMMARY")
print(df.describe().to_string())

print("\n" + "=" * 60)
print("DATASET INSPECTION COMPLETED")
print("=" * 60)