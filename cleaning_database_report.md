# Data Cleaning and Database Report

**Project:** Global Plant Specimen Analysis  
**University:** Kazakh-British Technical University (KBTU)  
**Course:** Data Collection and Preparation  
**Team Member:** Aizhan Mukhametzhan  
**Roles:** Data Cleaning & Preprocessing, Database & Testing

## 1. Data Cleaning and Preprocessing

The raw dataset was collected from the Smithsonian Botany Collections website. It contains 500 plant specimen records from the Rosaceae family.

Python and Pandas were used to inspect, clean, normalize, and validate the dataset.

### Cleaning Operations

- Inspection of the raw dataset.
- Normalization of column names.
- Removal of unnecessary whitespace.
- Handling missing and inconsistent values.
- Removal of duplicate records.
- Validation of catalog numbers and barcodes.
- Conversion of columns to string data types.
- Validation of the minimum dataset size.

Catalog numbers and barcodes were stored as strings to preserve leading zeros.

### Cleaning Results

| Metric | Result |
|---|---:|
| Raw records | 500 |
| Cleaned records | 500 |
| Number of columns | 6 |
| Duplicate barcodes after cleaning | 0 |
| Missing required values after cleaning | 0 |
| Minimum required records | 200 |
| Final dataset validation | PASSED |

The cleaned dataset was saved to `data/cleaned_data.csv`.

## 2. Database Implementation

SQLite3 was used to create a relational database for storing the cleaned plant specimen records.

The database contains a table named `plant_specimens`.

### Database Schema

| Column | Data Type | Constraint |
|---|---|---|
| id | INTEGER | PRIMARY KEY, AUTOINCREMENT |
| scientific_name | TEXT | NOT NULL |
| family | TEXT | NOT NULL |
| object_type | TEXT | NOT NULL |
| collection_info | TEXT | NOT NULL |
| catalog_number | TEXT | NOT NULL |
| barcode | TEXT | NOT NULL, UNIQUE |

Indexes were created for scientific names and plant families.

Duplicate prevention was implemented using the UNIQUE constraint and ON CONFLICT DO NOTHING.

## 3. Database Testing

| Test | Result |
|---|---|
| Minimum 200 records | PASSED |
| Unique barcodes | PASSED |
| No duplicate barcodes | PASSED |
| No missing required values | PASSED |
| All CSV barcodes loaded | PASSED |
| Database integrity | PASSED |
| Repeated data loading | PASSED |

### Idempotency Test

The database loader was executed repeatedly using the same cleaned dataset.

| Metric | Repeated execution |
|---|---:|
| CSV records | 500 |
| New records inserted | 0 |
| Duplicate records skipped | 500 |
| Total database records | 500 |

The results demonstrate that repeated execution does not create duplicate specimen records.

## 4. How to Run

Install the required dependency:

```bash
python -m pip install pandas
```

Run data cleaning:

```bash
python src/cleaner.py
```

Run database loading and verification:

```bash
python src/loader.py
```

Repeat the database loading command to test duplicate prevention.

## 5. Responsible Files

- `src/cleaner.py`
- `src/loader.py`
- `src/schema.sql`
- `data/cleaned_data.csv`
- `data/output.db`

## 6. Conclusion

The data cleaning and database loading stages were successfully implemented and tested. The final SQLite database contains 500 unique plant specimen records. All six automated database validation checks and the repeated loading test passed successfully.

The cleaning and loading scripts are ready for integration into the Apache Airflow pipeline. Full pipeline execution will be verified during the integration stage.