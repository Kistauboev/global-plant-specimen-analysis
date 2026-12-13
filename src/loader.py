
from pathlib import Path
import sqlite3
import pandas as pd


BASE_DIR = Path(__file__).resolve().parents[1]

CSV_PATH = BASE_DIR / "data" / "cleaned_data.csv"
DB_PATH = BASE_DIR / "data" / "output.db"
SCHEMA_PATH = BASE_DIR / "src" / "schema.sql"

COLUMNS = [
    "scientific_name",
    "family",
    "object_type",
    "collection_info",
    "catalog_number",
    "barcode"
]


def load_data():

    print("=" * 50)
    print("SQLITE DATABASE LOADING")
    print("=" * 50)

    # 1. Read cleaned dataset
    df = pd.read_csv(
        CSV_PATH,
        dtype=str,
        encoding="utf-8-sig",
        keep_default_na=False
    )

    if len(df) < 200:
        raise ValueError("Dataset contains fewer than 200 records")

    if df["barcode"].duplicated().any():
        raise ValueError("Duplicate barcodes in cleaned dataset")

    print(f"CSV records: {len(df)}")

    # 2. Connect to SQLite database
    connection = sqlite3.connect(DB_PATH)

    try:

        cursor = connection.cursor()

        # 3. Create database schema
        schema = SCHEMA_PATH.read_text(encoding="utf-8")
        cursor.executescript(schema)

        print("Database schema created successfully")

        # 4. Count existing records
        cursor.execute(
            "SELECT COUNT(*) FROM plant_specimens"
        )

        before_count = cursor.fetchone()[0]

        print(f"Records before loading: {before_count}")

        # 5. Prepare SQL insertion
        insert_query = """
            INSERT INTO plant_specimens (
                scientific_name,
                family,
                object_type,
                collection_info,
                catalog_number,
                barcode
            )
            VALUES (?, ?, ?, ?, ?, ?)
            ON CONFLICT(barcode) DO NOTHING
        """

        # 6. Convert DataFrame to records
        records = list(
            df[COLUMNS].itertuples(
                index=False,
                name=None
            )
        )

        # 7. Insert records
        cursor.executemany(insert_query, records)

        # 8. Count records after loading
        cursor.execute(
            "SELECT COUNT(*) FROM plant_specimens"
        )

        after_count = cursor.fetchone()[0]

        inserted = after_count - before_count
        skipped = len(df) - inserted

        print("\nLOADING RESULTS")
        print("-" * 50)

        print(f"CSV records: {len(df)}")
        print(f"New records inserted: {inserted}")
        print(f"Duplicate records skipped: {skipped}")
        print(f"Total database records: {after_count}")

        # 9. Verify database
        verify_database(cursor, df)

        connection.commit()

        print(f"\nDatabase saved to: {DB_PATH}")
        print("Database loading completed successfully!")

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()


def verify_database(cursor, df):

    print("\nDATABASE VERIFICATION")
    print("-" * 50)

    # Test 1. Total records
    cursor.execute(
        "SELECT COUNT(*) FROM plant_specimens"
    )

    total = cursor.fetchone()[0]

    print(f"Total records: {total}")

    # Test 2. Unique barcodes
    cursor.execute("""
        SELECT COUNT(DISTINCT barcode)
        FROM plant_specimens
    """)

    unique_barcodes = cursor.fetchone()[0]

    print(f"Unique barcodes: {unique_barcodes}")

    # Test 3. Duplicate barcodes
    cursor.execute("""
        SELECT barcode, COUNT(*)
        FROM plant_specimens
        GROUP BY barcode
        HAVING COUNT(*) > 1
    """)

    duplicates = cursor.fetchall()

    print(f"Duplicate barcodes: {len(duplicates)}")

    # Test 4. Missing required values
    cursor.execute("""
        SELECT COUNT(*)
        FROM plant_specimens
        WHERE scientific_name IS NULL
           OR TRIM(scientific_name) = ''
           OR barcode IS NULL
           OR TRIM(barcode) = ''
           OR catalog_number IS NULL
           OR TRIM(catalog_number) = ''
    """)

    missing = cursor.fetchone()[0]

    print(f"Missing required values: {missing}")

    # Test 5. Unique scientific names
    cursor.execute("""
        SELECT COUNT(DISTINCT scientific_name)
        FROM plant_specimens
    """)

    unique_names = cursor.fetchone()[0]

    print(f"Unique scientific names: {unique_names}")

    # Test 6. Records grouped by family
    cursor.execute("""
        SELECT family, COUNT(*)
        FROM plant_specimens
        GROUP BY family
    """)

    print("\nRecords by family:")

    for family, count in cursor.fetchall():
        print(f"{family}: {count}")

    # Test 7. Records grouped by object type
    cursor.execute("""
        SELECT object_type, COUNT(*)
        FROM plant_specimens
        GROUP BY object_type
    """)

    print("\nRecords by object type:")

    for object_type, count in cursor.fetchall():
        print(f"{object_type}: {count}")

    # Test 8. Verify CSV barcodes exist in database
    cursor.execute("SELECT barcode FROM plant_specimens")

    database_barcodes = {
        row[0] for row in cursor.fetchall()
    }

    missing_barcodes = (
        set(df["barcode"]) - database_barcodes
    )

    # Test 9. Database integrity
    cursor.execute("PRAGMA integrity_check")

    integrity = cursor.fetchone()[0]

    print(f"\nDatabase integrity: {integrity}")

    # Test 10. Sample records
    cursor.execute("""
        SELECT id, scientific_name, barcode
        FROM plant_specimens
        ORDER BY id
        LIMIT 5
    """)

    print("\nFirst 5 database records:")

    for row in cursor.fetchall():
        print(row)

    # Final validation
    tests = {
        "Minimum 200 records": total >= 200,
        "Unique barcodes": total == unique_barcodes,
        "No duplicate barcodes": len(duplicates) == 0,
        "No missing required values": missing == 0,
        "All CSV barcodes loaded": len(missing_barcodes) == 0,
        "Database integrity": integrity == "ok"
    }

    print("\nTEST RESULTS")
    print("-" * 50)

    for test, passed in tests.items():
        status = "PASSED" if passed else "FAILED"
        print(f"{test}: {status}")

    if not all(tests.values()):
        raise ValueError("Database verification failed")

    print("\nALL DATABASE TESTS PASSED!")


if __name__ == "__main__":
    load_data()
