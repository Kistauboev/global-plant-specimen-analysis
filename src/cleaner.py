
from pathlib import Path
import pandas as pd


BASE_DIR = Path(__file__).resolve().parents[1]

INPUT_PATH = BASE_DIR / "data" / "raw_data.csv"
OUTPUT_PATH = BASE_DIR / "data" / "cleaned_data.csv"

COLUMNS = [
    "scientific_name",
    "family",
    "object_type",
    "collection_info",
    "catalog_number",
    "barcode"
]

REQUIRED_COLUMNS = [
    "scientific_name",
    "catalog_number",
    "barcode"
]

MIN_RECORDS = 200


def clean_data():

    # 1. Load raw dataset
    df = pd.read_csv(
        INPUT_PATH,
        dtype="string",
        encoding="utf-8-sig"
    )

    initial_count = len(df)

    print("=" * 50)
    print("DATA CLEANING AND PREPROCESSING")
    print("=" * 50)

    print(f"Initial records: {initial_count}")
    print(f"Initial columns: {len(df.columns)}")

    print("\nMissing values before cleaning:")
    print(df.isna().sum())

    # 2. Normalize column names
    df.columns = (
        df.columns.str.strip()
        .str.lower()
        .str.replace(" ", "_")
    )

    missing_columns = set(COLUMNS) - set(df.columns)

    if missing_columns:
        raise ValueError(
            f"Missing columns: {missing_columns}"
        )

    df = df[COLUMNS].copy()

    # 3. Normalize text fields
    for column in COLUMNS:
        df[column] = (
            df[column]
            .str.strip()
            .str.replace(r"\s+", " ", regex=True)
        )

        # Handle inconsistent missing values
        missing = df[column].str.lower().isin(
            ["", "none", "null", "nan", "n/a", "unknown"]
        )

        df.loc[missing, column] = pd.NA

    # 4. Normalize categorical values
    df["family"] = df["family"].str.capitalize()
    df["object_type"] = df["object_type"].str.capitalize()

    # 5. Handle missing required values
    before = len(df)

    df = df.dropna(subset=REQUIRED_COLUMNS)

    removed_missing = before - len(df)

    # 6. Validate catalog numbers and barcodes
    before = len(df)

    valid_catalog = df["catalog_number"].str.fullmatch(
        r"[0-9]+", na=False
    )

    valid_barcode = df["barcode"].str.fullmatch(
        r"[0-9]+", na=False
    )

    df = df[valid_catalog & valid_barcode].copy()

    removed_invalid = before - len(df)

    # 7. Handle optional missing values
    optional_columns = [
        "family",
        "object_type",
        "collection_info"
    ]

    df[optional_columns] = (
        df[optional_columns].fillna("Unknown")
    )

    # 8. Remove exact duplicate rows
    before = len(df)

    df = df.drop_duplicates()

    removed_duplicates = before - len(df)

    # 9. Remove duplicate specimen barcodes
    before = len(df)

    df = df.drop_duplicates(
        subset=["barcode"],
        keep="first"
    )

    removed_barcodes = before - len(df)

    # 10. Ensure correct data types
    for column in COLUMNS:
        df[column] = df[column].astype("string")

    df = df.reset_index(drop=True)

    # 11. Validate minimum record count
    if len(df) < MIN_RECORDS:
        raise ValueError(
            f"Expected at least {MIN_RECORDS} records, "
            f"but received {len(df)}"
        )

    # 12. Save cleaned dataset
    df.to_csv(
        OUTPUT_PATH,
        index=False,
        encoding="utf-8-sig"
    )

    # 13. Cleaning report
    print("\nCLEANING RESULTS")
    print("-" * 50)

    print(f"Initial records: {initial_count}")
    print(f"Removed missing records: {removed_missing}")
    print(f"Removed invalid records: {removed_invalid}")
    print(f"Removed duplicate rows: {removed_duplicates}")
    print(f"Removed duplicate barcodes: {removed_barcodes}")
    print(f"Final records: {len(df)}")
    print(f"Total removed: {initial_count - len(df)}")

    print("\nMissing values after cleaning:")
    print(df.isna().sum())

    print("\nFinal data types:")
    print(df.dtypes)

    print(f"\nUnique barcodes: {df['barcode'].nunique()}")
    print(f"Unique scientific names: {df['scientific_name'].nunique()}")

    print("\nFirst 5 cleaned records:")
    print(df.head().to_string(index=False))

    print(f"\nCleaned dataset saved to: {OUTPUT_PATH}")
    print("Data cleaning completed successfully!")

    return df


if __name__ == "__main__":
    clean_data()
