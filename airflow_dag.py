"""
Airflow DAG: Global Plant Specimen Analysis pipeline.

    scrape_data -> clean_data -> load_data -> verify_database

* scrape_data        runs src/scraper.py (Selenium, Smithsonian Botany Collections)
                     After the scraper process ends, the task checks that a fresh data/raw_data.csv with enough rows
                     was written (scraper.py catches its own exceptions, so Airflow would not notice a failure otherwise;
                     failing inside this task makes Airflow retry the scraping itself)
* clean_data         src/cleaner.py  -> data/cleaned_data.csv
* load_data          src/loader.py   -> data/output.db (SQLite, duplicates skipped by UNIQUE barcode)
* verify_database    checks that the database matches the cleaned CSV

Runs once every 24 hours; every task is retried on failure and writes to the Airflow task log.
"""
import logging
import os
import sqlite3
import subprocess
import sys
from datetime import datetime, timedelta
from pathlib import Path

import pandas as pd
from airflow import DAG
from airflow.operators.python import PythonOperator

log = logging.getLogger("airflow.task")

# ----------------------------------------------------------------------------- paths / settings
PROJECT_DIR = Path(os.environ.get("PLANT_PROJECT_DIR", Path(__file__).resolve().parent))
SRC_DIR = PROJECT_DIR / "src"
DATA_DIR = PROJECT_DIR / "data"
RAW_CSV = DATA_DIR / "raw_data.csv"
CLEANED_CSV = DATA_DIR / "cleaned_data.csv"
DB_PATH = DATA_DIR / "output.db"

MIN_RAW_RECORDS = 500          # scraper target (project requirement: 500-1000 records)
MIN_CLEAN_RECORDS = 200        # project requirement after cleaning
SCRAPER_TIMEOUT_SEC = 60 * 30  # a scraping run may not take longer than 30 minutes

default_args = {
    "owner": "person_d",
    "depends_on_past": False,
    "email_on_failure": False,
    "retries": 2,                                  # retry a failed task two more times
    "retry_delay": timedelta(minutes=5),
    "retry_exponential_backoff": True,             # 5 min, then ~10 min
    "max_retry_delay": timedelta(minutes=30),
}


# ----------------------------------------------------------------------------- task functions
def run_scraper(**context):
    """Run src/scraper.py in a subprocess and stream its output into the Airflow log."""
    started = datetime.now().timestamp()
    cmd = [sys.executable, "-u", str(SRC_DIR / "scraper.py")]
    log.info("Starting scraper: %s (cwd=%s)", " ".join(cmd), PROJECT_DIR)
    env = {**os.environ, "SCRAPER_HEADLESS": "1"}      # no display on a server: Chrome must run headless

    proc = subprocess.Popen(cmd, cwd=PROJECT_DIR, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    try:
        for line in proc.stdout:
            log.info("[scraper] %s", line.rstrip())
        proc.wait(timeout=SCRAPER_TIMEOUT_SEC)
    except subprocess.TimeoutExpired:
        proc.kill()
        raise RuntimeError(f"Scraper exceeded {SCRAPER_TIMEOUT_SEC} seconds and was stopped")

    if proc.returncode != 0:
        raise RuntimeError(f"Scraper exited with code {proc.returncode}")
    log.info("Scraper process finished, validating the result")
    validate_raw_data(started)


def validate_raw_data(started):
    """Raise if the scraper silently failed (exit code 0 but no fresh data) - Airflow then retries the task."""
    if not RAW_CSV.exists():
        raise FileNotFoundError(f"{RAW_CSV} was not created")
    if started and RAW_CSV.stat().st_mtime < started:
        raise RuntimeError("raw_data.csv was not updated by this run - the scraper probably hit a loading error")

    df = pd.read_csv(RAW_CSV, dtype=str, encoding="utf-8-sig")
    log.info("raw_data.csv: %d rows, columns=%s", len(df), list(df.columns))
    if len(df) < MIN_RAW_RECORDS:
        raise ValueError(f"Only {len(df)} raw records, expected at least {MIN_RAW_RECORDS}")
    if df["barcode"].isna().all():
        raise ValueError("barcode column is empty")
    log.info("Raw data validation passed")


def run_cleaner(**context):
    sys.path.insert(0, str(SRC_DIR))
    from cleaner import clean_data           # imported here so the DAG file parses without side effects
    df = clean_data()
    log.info("Cleaning finished: %d records", len(df))
    return len(df)


def run_loader(**context):
    sys.path.insert(0, str(SRC_DIR))
    from loader import load_data
    load_data()
    log.info("Loading finished: %s", DB_PATH)


def verify_database(**context):
    """Final end-to-end check: database content must match data/cleaned_data.csv."""
    csv_rows = len(pd.read_csv(CLEANED_CSV, dtype=str, encoding="utf-8-sig", keep_default_na=False))
    with sqlite3.connect(DB_PATH) as conn:
        total = conn.execute("SELECT COUNT(*) FROM plant_specimens").fetchone()[0]
        unique = conn.execute("SELECT COUNT(DISTINCT barcode) FROM plant_specimens").fetchone()[0]
    log.info("cleaned CSV rows=%d | DB rows=%d | unique barcodes=%d", csv_rows, total, unique)

    if total < MIN_CLEAN_RECORDS:
        raise ValueError(f"Database has {total} records, expected at least {MIN_CLEAN_RECORDS}")
    if total != unique:
        raise ValueError("Duplicate barcodes found in the database")
    if total < csv_rows:
        raise ValueError(f"Database ({total}) has fewer rows than the cleaned CSV ({csv_rows})")
    log.info("Pipeline verification passed")


# ----------------------------------------------------------------------------- DAG
with DAG(
    dag_id="plant_specimen_pipeline",
    description="Smithsonian botany scraping -> cleaning -> SQLite loading",
    default_args=default_args,
    start_date=datetime(2026, 12, 1),
    schedule=timedelta(hours=24),        # once every 24 hours
    catchup=False,                       # do not backfill missed runs
    max_active_runs=1,                   # never run two scrapes at the same time
    dagrun_timeout=timedelta(hours=2),
    tags=["kbtu", "scraping", "etl"],
) as dag:

    scrape_data = PythonOperator(
        task_id="scrape_data",
        python_callable=run_scraper,
        retries=3,                                   # the website can be slow, so more retries here
        execution_timeout=timedelta(minutes=35),
    )

    clean_task = PythonOperator(task_id="clean_data", python_callable=run_cleaner, retries=1)

    load_task = PythonOperator(task_id="load_data", python_callable=run_loader, retries=1)

    verify_task = PythonOperator(task_id="verify_database", python_callable=verify_database, retries=0)

    scrape_data >> clean_task >> load_task >> verify_task
