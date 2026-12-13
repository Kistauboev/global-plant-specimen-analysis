import pandas as pd

df = pd.read_csv("data/raw_data.csv", dtype=str)

print("Dataset shape:", df.shape)

print("\nFirst 5 records:")
print(df.head().to_string(index=False))

print("\nMissing values:")
print(df.isnull().sum())

print("\nDuplicate rows:", df.duplicated().sum())

print("Duplicate barcodes:", df["barcode"].duplicated().sum())

print("\nUnique scientific names:", df["scientific_name"].nunique())

print("\nDataset columns:")
print(df.columns.tolist())