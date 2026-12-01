# Thornbridge Transit Pipeline

A 12-month data ingestion, validation, data quality, and DuckDB dimensional modeling pipeline for **Thornbridge Patient Transit**.

## Overview

This project transforms raw Yellow Taxi trip data and taxi zone lookup data into an analytics-ready dataset using DuckDB.

The pipeline includes:

- Automated data downloading and ingestion.
- Data quality validation.
- Clean and quarantined trip records.
- Exact and possible duplicate reporting.
- DuckDB warehouse and dimensional modeling.
- Automated tests and code quality checks.

The project also implements Thornbridge's **04:00 AM service-day billing cut-off**. Trips occurring between `00:00` and `03:59` are attributed to the previous calendar day.

## thornbridge-transit-pipeline/
    .github/
    dashboard/
    docs/
    notebooks/
    reports/
        quality/
    src/
        ingest.py
        validate.py
        build_warehouse.py
        warehouse.sql
    tests/
    data/ (ignored by Git)
    pyproject.toml
    README.md
```

## Core Business Rule: Service Day

Daily billing totals run from **04:00 AM to 03:59 AM** the following morning.

The service date is calculated by subtracting four hours from the pickup timestamp:

```sql
CAST(pickup_datetime - INTERVAL '4 hours' AS DATE) AS service_date
```

## Setup Instructions

### Requirements

- Python 3.11 or above
- Git
- Internet connection for downloading source data

### 1. Clone the Repository

```bash
git clone https://github.com/qlimberk/thornbridge-transit-pipeline.git
cd thornbridge-transit-pipeline
```

### 2. Create a Virtual Environment

```bash
python -m venv .venv
```

### 3. Install Dependencies

For Windows PowerShell:

```powershell
.\.venv\Scripts\python.exe -m pip install -e ".[dev]"
```

### 4. Run Code Quality Checks

```powershell
.\.venv\Scripts\python.exe -m ruff check .
```

### 5. Run Tests

```powershell
.\.venv\Scripts\python.exe -m pytest .\tests\test_pipeline.py -v
```

## Data Requirements

Raw data files are excluded from the Git repository through `.gitignore`.

The ingestion script automatically downloads the required source files from the NYC Taxi & Limousine Commission (TLC) data source.

Required data:

- Yellow Taxi trip data for January–December 2024.
- Taxi zone lookup CSV.

Downloaded files are stored in:

```text
data/raw/
```

The DuckDB database is created at:

```text
data/fleetsense.duckdb
```

Existing downloaded files are reused. Previously ingested months are skipped after ingestion-log and row-count verification.

## Data Validation

The validation script checks trip records for issues including:

- Missing pickup or drop-off timestamps.
- Invalid timestamps.
- Trip duration exceeding 24 hours.
- Missing or negative fare amounts.
- Missing or negative total amounts.
- Missing or negative trip distances.
- Invalid pickup and drop-off zone IDs.

Records are separated into:

- `clean_trips` — records that pass validation.
- `quarantined_trips` — records that fail validation, with quarantine reasons.

Validation replaces only the relevant month's clean and quarantine partitions.

## Duplicate Reporting

The pipeline generates two duplicate reports:

- `reports/quality/exact_duplicates.csv`
- `reports/quality/possible_duplicates.csv`

Duplicate records are reported for analysis. They are not automatically deleted or quarantined.

## Testing

The project includes automated tests for:

- Quarantine logic.
- Warehouse star schema and CR-1 workflow.
- Validation business rules.

Run the tests using:

```powershell
.\.venv\Scripts\python.exe -m pytest .\tests\test_pipeline.py -v
```