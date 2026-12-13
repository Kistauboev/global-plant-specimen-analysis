# Apache Airflow setup and how to run the pipeline

The DAG `plant_specimen_pipeline` (file `airflow_dag.py` in the repository root) runs the whole project once every 24 hours:

```
scrape_data  ->  clean_data  ->  load_data  ->  verify_database
 (scraper.py)    (cleaner.py)    (loader.py)     (SQL check of data/output.db)
```

| Task | What it does | Retries |
|---|---|---|
| `scrape_data` | runs `src/scraper.py` (headless Chrome), then checks that a fresh `data/raw_data.csv` with at least 500 rows was written | 3 (5 min, exponential back-off) |
| `clean_data` | `cleaner.clean_data()` -> `data/cleaned_data.csv` (fails if < 200 records remain) | 2 |
| `load_data` | `loader.load_data()` -> `data/output.db`, duplicates skipped via `UNIQUE(barcode)` | 2 |
| `verify_database` | DB row count must match the cleaned CSV, no duplicate barcodes | 2 |

All output of the scripts is written to the Airflow task logs (`Graph -> task -> Logs`).

## 1. Requirements
* Linux, macOS or **WSL2 on Windows** (Airflow does not run on native Windows).
* Python 3.10-3.12, Google Chrome installed (Selenium Manager downloads the matching driver itself).

## 2. Installation
```bash
git clone https://github.com/Kistauboev/global-plant-specimen-analysis.git
cd global-plant-specimen-analysis
python3 -m venv .venv && source .venv/bin/activate

PYTHON_VERSION="$(python -c 'import sys; print(f"{sys.version_info.major}.{sys.version_info.minor}")')"
pip install -r requirements.txt \
  --constraint "https://raw.githubusercontent.com/apache/airflow/constraints-2.10.5/constraints-${PYTHON_VERSION}.txt"
```

## 3. Configure Airflow to use this repository
```bash
export AIRFLOW_HOME="$PWD/airflow_home"                 # database, logs and config stay inside the project
export AIRFLOW__CORE__DAGS_FOLDER="$PWD"                # Airflow reads airflow_dag.py from the repository root
export AIRFLOW__CORE__LOAD_EXAMPLES=False
airflow db migrate
airflow dags list-import-errors                          # must print "No data found"
```
(`airflow_home/` is generated locally and must not be committed - see `.gitignore` below.)

## 4. Run
Quick test without the scheduler (prints every task log in the terminal):
```bash
airflow dags test plant_specimen_pipeline 2026-12-10
```
Normal operation with web UI (http://localhost:8080, the admin password is printed on first start):
```bash
airflow standalone
```
In the UI: switch the DAG `plant_specimen_pipeline` **on**, press **Trigger DAG**, open the *Grid* / *Graph* view - all five squares must turn dark green (`success`). Take a screenshot of the successful run for the defense. After this the scheduler starts a new run every 24 hours automatically (`schedule=timedelta(hours=24)`, `catchup=False`).

## 5. Required small change in `src/scraper.py` (Person A)
On a server there is no display, so Chrome must run headless, and the scraper must return a non-zero exit code on errors (it currently prints the error and exits with code 0, so Airflow cannot see the failure). Apply `docs/scraper_headless.patch`:
```bash
git apply docs/scraper_headless.patch
```
The patch does not change the scraping logic: with the environment variable `SCRAPER_HEADLESS=1` (set by the DAG) Chrome starts headless; without it the scraper behaves as before.

## 6. Suggested `.gitignore`
```
airflow_home/
.venv/
__pycache__/
```

## 7. Troubleshooting
* `DAG not found` -> check `AIRFLOW__CORE__DAGS_FOLDER` and run `airflow dags list-import-errors`.
* `raw_data.csv was not updated` -> the scraper hit a loading error; read the `[scraper]` lines in the `scrape_data` log, the task is retried automatically.
* Chrome/driver errors in WSL2 -> install Chrome inside WSL (`sudo apt install ./google-chrome-stable_current_amd64.deb`).
