# Global Plant Specimen Analysis

## Project Overview
An automated data pipeline "from website to database". Botanical specimen records are scraped from a
JavaScript-rendered website with Selenium, cleaned with Pandas, stored in a SQLite3 database and the whole
workflow is orchestrated by Apache Airflow (one run every 24 hours, with logging and retries).

## Data Source
- Website: Smithsonian National Museum of Natural History - Botany Collections
- URL: https://collections.nmnh.si.edu/search/botany/ (query: `fm rosaceae`)
- The specimen list is rendered by JavaScript and the next records appear only after clicking the paging button,
  so a real browser (Selenium) is required.
- Each record: scientific name, family, object type, collection information, catalog number, barcode.
- Target dataset: 500 records.

## Technologies
Python 3.12, Selenium, Pandas, SQLite3, Apache Airflow 2.10.5, Git & GitHub

## Data Pipeline
scrape_data -> clean_data -> load_data -> verify_database

## Project Structure
```
├── README.md
├── requirements.txt
├── airflow_dag.py          # Airflow DAG
├── .airflowignore
├── src/
│   ├── scraper.py          # Selenium scraper -> data/raw_data.csv
│   ├── cleaner.py          # Pandas cleaning  -> data/cleaned_data.csv
│   ├── loader.py           # SQLite loading   -> data/output.db
│   └── schema.sql          # table schema
├── data/
│   ├── raw_data.csv
│   ├── cleaned_data.csv
│   └── output.db
└── docs/
    ├── airflow_setup.md
    └── scraper_headless.patch
```

## Database Schema
Table `plant_specimens` (see `src/schema.sql`): id (PK), scientific_name, family, object_type,
collection_info, catalog_number, barcode (UNIQUE). Duplicates are skipped with `ON CONFLICT DO NOTHING`.

## Installation
Google Chrome must be installed. Airflow requires Linux, macOS, WSL2 or GitHub Codespaces (Python 3.12).
```bash
pip install uv
uv venv --python 3.12 .venv
source .venv/bin/activate
uv pip install -r requirements.txt --constraint https://raw.githubusercontent.com/apache/airflow/constraints-2.10.5/constraints-3.12.txt
```

## How to Run
Step by step:
```bash
python src/scraper.py   # -> data/raw_data.csv (500 records)
python src/cleaner.py   # -> data/cleaned_data.csv
python src/loader.py    # -> data/output.db
```
With Apache Airflow:
```bash
export AIRFLOW_HOME="$HOME/airflow_home"
export AIRFLOW__CORE__DAGS_FOLDER="$PWD"
export AIRFLOW__CORE__LOAD_EXAMPLES=False
airflow db migrate
airflow standalone
```
Open http://localhost:8080 (login `admin`, password in `~/airflow_home/standalone_admin_password.txt`),
enable the DAG `plant_specimen_pipeline` and press Trigger DAG. Details: `docs/airflow_setup.md`.

## Expected Output
- `data/raw_data.csv`: 500 scraped records
- `data/cleaned_data.csv`: 500 cleaned records, no duplicates, no missing required values
- `data/output.db`: table `plant_specimens` with 500 unique barcodes
- Airflow: all 4 tasks of `plant_specimen_pipeline` finish with status `success`;
  the log of `verify_database` ends with "Pipeline verification passed"

## Team Members
- Shingiskhan Usmanov - web scraping
- Aizhan Mukhametzhan - data cleaning database and testing
- Aynara Askhatova - database and testing
- Alimzhan Amangeldi - Apache Airflow and integration

## Project Status
Completed

## University
Kazakh-British Technical University (KBTU), course "Data Collection and Preparation"
