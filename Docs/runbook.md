# FleetSense – Operations Runbook

**Project:** FleetSense – Data Foundation and Operations Analytics  
**Repository:** thornbridge-transit-pipeline  
**Phase:** Phase 1  
**Document:** Operations Runbook  
**Version:** Draft 0.2  
**Date:** 30 November 2026

---

## 1. Project Overview

FleetSense is a data foundation and operations analytics project developed as part of the LogicVeda Data Science & Analytics internship programme.

The project processes NYC Yellow Taxi trip records for the 2024 reporting period using Python, Parquet and DuckDB.

The pipeline supports:

- Monthly taxi trip data ingestion.
- Data validation and quarantine.
- DuckDB-based analytical storage.
- Trip and zone analysis.
- Reproducible data processing.

### 1.1 Repository Location

The local project repository is:

`C:\Users\HP\OneDrive\Desktop\FleetSense_Github\thornbridge-transit-pipeline`

### 1.2 Technology Stack

- Python 3.13 (local environment; project requires Python >= 3.11)
- DuckDB
- Polars
- Pandera
- HTTPX
- Streamlit
- Parquet
- pytest
- Ruff
- PowerShell

**Dependency note:** Pandas is not declared as a direct project dependency in `pyproject.toml`. Parquet is the data file format used by the project, not a Python package.

### 1.3 Database Locations

The project currently maintains two separate DuckDB database files.

| Database | Location | Purpose |
|---|---|---|
| Raw/Warehouse Database | `data/fleetsense.duckdb` | Raw trip ingestion and zone reference data |
| Processed Database | `data/processed/fleetsense.duckdb` | Processed trips, quarantine records and zone data |

**Important:** These databases are separate files and are not automatically synchronized.

---

## 2. System Requirements and Environment Setup

### 2.1 System Requirements

The project requires the following software and tools:

| Requirement | Version / Details |
|---|---|
| Python | 3.11 or higher |
| Operating System | Windows (local development environment) |
| Database | DuckDB |
| Package Manager | pip |
| Version Control | Git |
| Terminal | PowerShell |

### 2.2 Python Virtual Environment

The project uses a Python virtual environment located at:

`.venv/`

On Windows PowerShell, use the virtual environment's Python executable directly:

```powershell
.\.venv\Scripts\python.exe --version
```

### 2.3 Install Project Dependencies

Install the project and development dependencies using:

```powershell
.\.venv\Scripts\python.exe -m pip install -e ".[dev]"
```

### 2.4 Verify Installed Packages

Check the installed packages with:

```powershell
.\.venv\Scripts\python.exe -m pip list
```

The project declares the following runtime dependencies in `pyproject.toml`:

- DuckDB
- Polars
- Pandera
- HTTPX
- Streamlit

The development dependencies are:

- Pytest
- Ruff

Pandas is not listed as a direct dependency in the project's `pyproject.toml`. The `pip list` command displays packages installed in the local environment, including any transitive or separately installed packages.

**Verified local environment:** Python 3.13.0. The project configuration requires Python 3.11 or higher.

---

## 3. Project Directory Structure

The repository contains the following main directories:

| Directory | Purpose |
|---|---|
| `.github/` | GitHub Actions and CI configuration |
| `dashboard/` | Reserved for dashboard-related files; currently empty |
| `data/` | Raw data, processed data and DuckDB databases |
| `docs/` | Project documentation and decision logs |
| `notebooks/` | Reserved for analysis notebooks; currently empty |
| `reports/` | Generated analytical reports |
| `sql/` | Reserved for SQL scripts; currently empty |
| `src/` | Python ingestion, validation and processing scripts |
| `tests/` | Automated tests |
| `.venv/` | Python virtual environment |

### 3.1 Important Pipeline Scripts

| Script | Purpose |
|---|---|
| `src/ingest.py` | Downloads and ingests monthly taxi trip data into the raw DuckDB database |
| `src/ingest_12_months.py` | Downloads the 12 monthly 2024 datasets and taxi zone lookup CSV |
| `src/validate.py` | Performs data validation |
| `src/validate_data.py` | Inspects and reports data quality |
| `src/quarantine_data.py` | Identifies and stores quarantined records |
| `src/process_trips.py` | Creates the processed trips table |
| `src/init_database.py` | Initializes the processed DuckDB database |
| `src/get_month_url.py` | Generates monthly TLC data URLs |
| `src/create_seasonality_charts.py` | Generates seasonality and zone analysis reports |

**Note:** The scripts use different database paths and processing rules. Follow the individual script instructions and verify the target database before running any data-changing operation.

---

## 4. Database Information

The project maintains two separate DuckDB databases.

### 4.1 Raw/Warehouse Database

Location:

`data/fleetsense.duckdb`

Main tables:

| Table | Purpose | Verified Rows |
|---|---|---:|
| `raw_trips` | Raw taxi trip records | 41,169,720 |
| `dim_zones` | Taxi zone reference data | 265 |
| `ingestion_log` | Monthly ingestion history | 12 |

### 4.2 Processed Database

Location:

`data/processed/fleetsense.duckdb`

Main tables:

| Table | Purpose | Verified Rows |
|---|---|---:|
| `trips` | Processed trip records | 41,168,145 |
| `quarantine_trips` | Invalid or quarantined records | 1,575 |
| `taxi_zones` | Taxi zone reference data | 265 |

**Important:** These row counts are based on the database inspection performed on 30 November 2026. They may change after future processing.

---

## 5. Backup and Recovery

### 5.1 Create a Database Backup

Before copying database files, stop running scripts or applications that have open connections to the databases.

Create a timestamped backup directory:

```powershell
$timestamp = Get-Date -Format "yyyyMMdd_HHmmss"
$backupDir = ".\data\backups\$timestamp"

New-Item -ItemType Directory -Path $backupDir -Force | Out-Null
```

Copy both database files:

```powershell
Copy-Item ".\data\fleetsense.duckdb" "$backupDir\fleetsense_raw.duckdb"

Copy-Item ".\data\processed\fleetsense.duckdb" "$backupDir\fleetsense_processed.duckdb"
```

### 5.2 Verify Backup Integrity

Compare the SHA256 hashes of the original and backup files:

```powershell
Get-FileHash ".\data\fleetsense.duckdb" -Algorithm SHA256

Get-FileHash "$backupDir\fleetsense_raw.duckdb" -Algorithm SHA256

Get-FileHash ".\data\processed\fleetsense.duckdb" -Algorithm SHA256

Get-FileHash "$backupDir\fleetsense_processed.duckdb" -Algorithm SHA256
```

Matching SHA256 hash values for each original and backup pair indicate that the backup copies are identical to the original files.

### 5.3 Recovery Precautions

- Keep backup copies before running destructive processing scripts.
- Verify the backup files before replacing any database.
- Do not overwrite the original database without confirming the backup.
- Preserve both raw and processed databases.
- Avoid copying database files while another process is actively writing to them.

**Verification note:** Backup copies were created and their hashes and database readability were checked on 30 November 2026. A complete disaster-recovery exercise has not been documented.

---

## 6. Git Version Control and Rollback

### 6.1 Check Repository Status

```powershell
git status
```

### 6.2 View Recent Commits

```powershell
git log --oneline -5
```

### 6.3 Roll Back a Commit Safely

Use `git revert` to reverse a previously committed change:

```powershell
git revert <commit-hash>
```

Replace `<commit-hash>` with the actual commit ID.

This creates a new commit that reverses the selected change without rewriting shared Git history.

**Important precautions:**

- Check `git status` before rollback.
- Protect uncommitted changes.
- Coordinate with team members before reverting shared commits.
- Avoid `git reset --hard` on shared project branches.

---

## 7. Testing and Code Quality

### 7.1 Run Automated Tests

```powershell
.\.venv\Scripts\python.exe -m pytest
```

### 7.2 Run Ruff Checks

```powershell
.\.venv\Scripts\ruff.exe check .
```

### 7.3 Verify Python Version

```powershell
.\.venv\Scripts\python.exe --version
```

Review test and lint outputs before committing changes.

---

## 8. Troubleshooting

| Issue | Possible Cause | Recommended Action |
|---|---|---|
| Python command not found | Virtual environment path issue | Use `.\.venv\Scripts\python.exe` |
| Database file not found | Incorrect database path | Verify the database location |
| Missing Parquet file | Data not downloaded | Check `data/raw/` |
| Package import error | Dependency not installed | Install project dependencies |
| Git push rejected | Remote branch has new commits | Fetch and integrate remote changes carefully |
| Database processing failure | Schema or data issue | Inspect input files and database tables |

---

## 9. Operational Precautions

- Always verify the database path before executing scripts.
- Keep database backups before destructive operations.
- Do not run ingestion or processing scripts without checking their target database.
- Review validation and quarantine results.
- Verify output row counts after processing.
- Keep documentation updated when pipeline behaviour changes.

---

## 10. Known Limitations

- The README repository structure requires updating.
- Different processing scripts currently use different database paths and validation rules.
- A single verified end-to-end rebuild command has not yet been established.
- Future-month ingestion should be verified before production use.
- Additional automated data quality tests and operational monitoring are recommended.

---

## 11. Document Maintenance

This runbook should be updated whenever:

- Pipeline scripts change.
- Database schemas change.
- New processing procedures are introduced.
- Backup or recovery procedures change.
- New operational issues are identified.

**Document Status:** Draft – operational procedures require further verification.

---

## 12. Pipeline Execution – Data Ingestion

### 12.1 Primary Ingestion Script

The primary monthly ingestion script is:

`src/ingest.py`

The script downloads NYC Yellow Taxi monthly Parquet files and loads the records into the raw DuckDB database.

### 12.2 Data Locations

| Item | Location |
|---|---|
| Python Script | `src/ingest.py` |
| Raw Data Directory | `data/raw/` |
| DuckDB Database | `data/fleetsense.duckdb` |
| Zone Lookup File | `data/raw/taxi_zone_lookup.csv` |

### 12.3 Run Default 12-Month Ingestion

Run the following command from the project root directory:

```powershell
.\.venv\Scripts\python.exe .\src\ingest.py
```

By default, the script processes January through December 2024.

### 12.4 Ingest a Specific Month

To ingest a specific month, use the `--months` argument.

Example:

```powershell
.\.venv\Scripts\python.exe .\src\ingest.py --months 2024-01
```

To ingest multiple months:

```powershell
.\.venv\Scripts\python.exe .\src\ingest.py --months 2024-01 2024-02
```

Use the `YYYY-MM` format for month values.

### 12.5 Idempotent Ingestion

The ingestion script uses an `ingestion_log` table to track previously loaded months.

- Previously loaded months are skipped when their recorded and actual row counts match.
- New months are downloaded and inserted into DuckDB.
- Monthly inserts use database transactions.
- Failed monthly inserts trigger a rollback.
- Existing rows without a corresponding ingestion log require manual inspection.

### 12.6 Verify Ingestion Results

After execution, review the terminal output for:

- Number of months processed.
- Number of new rows added.
- Monthly row-count verification.
- Whether existing monthly counts remain unchanged.

The script prints an ingestion summary and monthly row counts.

### 12.7 Operational Precautions

- Confirm that the project root directory is the current working directory.
- Ensure an internet connection is available.
- Back up the raw DuckDB database before making changes.
- Check available disk space before downloading large Parquet files.
- Do not manually delete ingestion records without inspecting the corresponding trip data.
- Verify that the requested TLC monthly file is available before attempting to add a new reporting month.

**Important:** This script loads raw records into `data/fleetsense.duckdb`. It does not automatically run the separate validation, quarantine or processed-trip scripts.

### 12.8 Alternative Monthly File Download Script

The additional download script is:

`src/ingest_12_months.py`

Unlike `src/ingest.py`, this script downloads files into `data/raw/` but does not load records into DuckDB.

It downloads:

- Twelve monthly Yellow Taxi 2024 Parquet files.
- The NYC Taxi Zone Lookup CSV file.

**Execution:**

```powershell
.\.venv\Scripts\python.exe .\src\ingest_12_months.py
```

**Download behaviour:**

- Creates `data/raw/` if the directory does not exist.
- Skips a file if it already exists and has a non-zero size.
- Downloads missing files.
- Uses a temporary `.part` file during downloading.
- Removes the temporary file if a download fails.
- Displays downloaded and skipped file counts.

**Important:** A non-zero file size is the script's existing-file check. It does not perform a complete Parquet integrity or content validation. This script does not populate either DuckDB database.

### 12.9 Monthly TLC URL Helper

The helper script is:

`src/get_month_url.py`

It validates a month in `YYYY-MM` format and generates the corresponding NYC TLC Yellow Taxi Parquet URL.

**Execution example:**

```powershell
.\.venv\Scripts\python.exe .\src\get_month_url.py 2024-01
```

Expected output format:

```text
Month: 2024-01
File Name: yellow_tripdata_2024-01.parquet
File URL: https://d37ci6vzurychx.cloudfront.net/trip-data/yellow_tripdata_2024-01.parquet
```

If no month argument is supplied, the script uses `2024-01` by default.

**Important:** This helper generates a URL only. It does not download the file or load data into DuckDB.

---

## 13. Data Validation

### 13.1 Validation Script

The data validation script is:

`src/validate.py`

This script validates raw trip records month by month and separates clean records from records that fail the configured quality checks.

### 13.2 Database and Tables

| Item | Location / Table |
|---|---|
| Python Script | `src/validate.py` |
| Database | `data/fleetsense.duckdb` |
| Input Table | `raw_trips` |
| Zone Reference Table | `dim_zones` |
| Clean Output Table | `clean_trips` |
| Quarantine Output Table | `quarantined_trips` |

### 13.3 Validation Rules

The script checks the following conditions:

| Condition | Quarantine Reason |
|---|---|
| Drop-off time is earlier than or equal to pickup time | `INVALID_TIMESTAMPS` |
| Fare amount is negative | `NEGATIVE_FARE` |
| Trip distance is zero or negative | `NON_POSITIVE_DISTANCE` |
| Pickup or drop-off location ID is not found in the zone reference table | `UNKNOWN_ZONE_ID` |

The script assigns the first matching quarantine reason to each record.

### 13.4 Run Validation for a Specific Month

Run the following command from the project root directory:

```powershell
.\.venv\Scripts\python.exe .\src\validate.py --months 2024-01
```

### 13.5 Run Validation for Multiple Months

Example for January and February 2024:

```powershell
.\.venv\Scripts\python.exe .\src\validate.py --months 2024-01 2024-02
```

The `--months` argument is required. Specify the months using the `YYYY-MM` format.

### 13.6 Validation Output

The script creates or updates two tables:

**Clean Records – `clean_trips`**

Contains records that pass all configured validation conditions.

**Quarantined Records – `quarantined_trips`**

Contains records that fail one or more configured validation conditions, together with their quarantine reason.

### 13.7 Re-run and Idempotency

The validation script replaces the selected month's records in both output tables before inserting the latest validation results.

This prevents duplicate month partitions when the same month is validated again.

Other months are not intentionally deleted by this month-specific operation.

### 13.8 Validation Summary

After execution, review the terminal output for:

- Total input records.
- Number of clean records.
- Number of quarantined records.
- Quarantine reasons, where required.

The script prints a monthly summary containing input, clean and quarantined row counts.

### 13.9 Operational Precautions

- Confirm that the raw database exists before running validation.
- Ensure the requested month is available in `raw_trips`.
- Confirm that the `dim_zones` reference table is populated.
- Back up the database before running validation.
- Review the monthly validation counts after execution.
- Do not manually delete clean or quarantined records without checking their source month.

**Important:** This script writes to `data/fleetsense.duckdb`. It is separate from the ingestion script and does not automatically execute the processed-trip or reporting workflows.

**Implementation Note:** The current script does not explicitly define a separate validation rule for null pickup or drop-off timestamps. Its validation conditions should be reviewed before treating it as a complete null-timestamp check.

---

## 14. Quarantine Processing

### 14.1 Quarantine Script

The quarantine processing script is:

`src/quarantine_data.py`

This script identifies invalid trip records from the 2024 Yellow Taxi Parquet files and stores them in a separate quarantine table.

### 14.2 Data Locations

| Item | Location |
|---|---|
| Python Script | `src/quarantine_data.py` |
| Input Data | `data/raw/yellow_tripdata_2024-*.parquet` |
| Database | `data/processed/fleetsense.duckdb` |
| Output Table | `quarantine_trips` |

### 14.3 Quarantine Rules

The script identifies the following invalid conditions:

| Condition | Quarantine Reason |
|---|---|
| Pickup timestamp is missing | Missing pickup timestamp |
| Drop-off timestamp is missing | Missing dropoff timestamp |
| Drop-off timestamp is earlier than pickup timestamp | Invalid trip timestamp |
| Trip distance is negative | Negative trip distance |

Each quarantined record receives a reason describing the first matching condition.

### 14.4 Execute Quarantine Processing

Run the following command from the project root directory:

```powershell
.\.venv\Scripts\python.exe .\src\quarantine_data.py
```

The script processes the matching 2024 monthly Parquet files.

### 14.5 Review Quarantine Results

After execution, review the terminal output for:

- Quarantine processing completion message.
- Total number of quarantined records.
- Sample quarantined records.
- Quarantine reason summary.
- Database connection closed message.

### 14.6 Database Output

The script creates or replaces the following table:

`quarantine_trips`

The table contains the original trip columns and an additional `quarantine_reason` column.

### 14.7 Operational Precautions

- Confirm that the 2024 raw Parquet files are available.
- Ensure the processed database directory exists.
- Back up `data/processed/fleetsense.duckdb` before execution.
- Review the quarantine count and reason summary after processing.
- Preserve the original raw Parquet files for audit purposes.

**Important:** The script uses `CREATE OR REPLACE TABLE`. Running it again replaces the existing `quarantine_trips` table. It is not a month-partitioned incremental operation.

**Implementation Note:** This script uses `data/processed/fleetsense.duckdb`, whereas `src/validate.py` uses `data/fleetsense.duckdb`. Their quarantine rules and output table names are different. They should not be treated as one unified validation workflow.

---

## 15. Trip Processing

### 15.1 Processing Script

The trip processing script is:

`src/process_trips.py`

This script creates the main processed trips table using the 12 monthly Yellow Taxi 2024 Parquet files.

### 15.2 Data Locations

| Item | Location |
|---|---|
| Python Script | `src/process_trips.py` |
| Input Data | `data/raw/yellow_tripdata_2024-*.parquet` |
| Database | `data/processed/fleetsense.duckdb` |
| Required Table | `quarantine_trips` |
| Output Table | `trips` |

### 15.3 Prerequisites

Before running the script:

- All 12 monthly 2024 Parquet files must be available in `data/raw/`.
- The processed DuckDB database must be accessible.
- The `quarantine_trips` table must already exist.

The script stops if it does not find exactly 12 matching Parquet files or if the quarantine table is missing.

### 15.4 Processing Rules

The script creates the `trips` table using the following conditions:

| Condition | Processing Behaviour |
|---|---|
| Pickup timestamp is not NULL | Required |
| Drop-off timestamp is not NULL | Required |
| Drop-off timestamp is greater than or equal to pickup timestamp | Required |
| Trip distance is greater than or equal to zero | Accepted |
| Trip distance is NULL | Accepted |

Records that do not satisfy these conditions are excluded from the main `trips` table.

### 15.5 Execute Trip Processing

Run the following command from the project root directory:

```powershell
.\.venv\Scripts\python.exe .\src\process_trips.py
```

The script processes all 12 matching 2024 Parquet files.

### 15.6 Processing Summary

After execution, review the terminal output for:

- Total source records.
- Number of quarantined records.
- Number of valid trip records.
- Total processed records.
- Data verification result.
- Database connection closed message.

The script compares the total source count against the sum of valid and quarantined record counts.

### 15.7 Database Output

The script creates or replaces:

`trips`

The table contains the records that satisfy the configured processing conditions.

The existing `quarantine_trips` table is read for its record count and is not modified by this script.

### 15.8 Operational Precautions

- Verify that all 12 source Parquet files are present before execution.
- Confirm that quarantine processing has been completed.
- Back up `data/processed/fleetsense.duckdb` before execution.
- Review the processing summary after execution.
- Investigate any record-count mismatch warning.
- Do not assume that a successful script execution guarantees count reconciliation.

**Important:** The script uses `CREATE OR REPLACE TABLE trips`. Running it again replaces the existing trips table. It is a full 12-month processing operation, not a month-specific incremental update.

**Implementation Note:** The processing rules are not identical to every rule in `src/validate.py`. In particular, this script permits zero trip distance and NULL trip distance, and accepts equal pickup and drop-off timestamps. Review validation and quarantine rules together before treating the scripts as one unified pipeline.

---

## 16. Database Initialization

### 16.1 Initialization Script

The database initialization script is:

`src/init_database.py`

This script creates the processed database directory if it does not exist and initializes or connects to the FleetSense DuckDB database.

### 16.2 Database Location

| Item | Location |
|---|---|
| Python Script | `src/init_database.py` |
| Database Directory | `data/processed/` |
| Database File | `data/processed/fleetsense.duckdb` |
| Database Engine | DuckDB |

### 16.3 Execute Database Initialization

Run the following command from the project root directory:

```powershell
.\.venv\Scripts\python.exe .\src\init_database.py
```

### 16.4 Expected Output

The script displays:

- Database initialization success message.
- Database file location.
- Database connection closed after initialization.

### 16.5 Operational Notes

- The script creates the `data/processed/` directory if it does not exist.
- It connects to the processed DuckDB database.
- If the database file does not exist, DuckDB creates it.
- If the database already exists, the script connects to the existing database.
- The script does not create, modify or delete database tables.

**Important:** This script only initializes or connects to the processed database. It does not ingest data, validate records, create quarantine tables or process trips.

---

## 17. Data Quality Validation Audit

### 17.1 Validation Audit Script

The data quality audit script is:

`src/validate_data.py`

This script performs data quality checks on the 2024 Yellow Taxi Parquet datasets and displays validation results and sample invalid records.

### 17.2 Data Locations

| Item | Location |
|---|---|
| Python Script | `src/validate_data.py` |
| Input Data | `data/raw/yellow_tripdata_2024-*.parquet` |
| Database Connection | `data/processed/fleetsense.duckdb` |
| Output | Terminal validation report |

### 17.3 Data Quality Checks

The script checks the following conditions:

| Metric | Description |
|---|---|
| Total Records | Total number of source trip records |
| Missing Pickup | Records with NULL pickup timestamps |
| Missing Drop-off | Records with NULL drop-off timestamps |
| Missing Passenger Count | Records with NULL passenger counts |
| Negative Trip Distance | Records with negative trip distances |
| Negative Fare Amount | Records with negative fare amounts |
| Invalid Trip Time | Records where drop-off is earlier than pickup |

### 17.4 Execute Data Quality Audit

Run the following command from the project root directory:

```powershell
.\.venv\Scripts\python.exe .\src\validate_data.py
```

The script analyses all matching 2024 Parquet files.

### 17.5 Sample Record Investigation

The script displays sample records for:

- Invalid trip timestamps (up to 20 records).
- Missing passenger counts (up to 10 records).
- Negative fare amounts (up to 10 records).

These samples help investigate data quality issues.

### 17.6 Review the Results

After execution, review:

- Number of matching Parquet files found.
- Overall validation summary.
- Missing timestamp counts.
- Missing passenger count.
- Negative distance and fare counts.
- Invalid trip timestamp count.
- Sample records for identified issues.

### 17.7 Operational Notes

- Confirm that the 2024 Parquet files are available in `data/raw/`.
- Ensure the processed database directory is accessible.
- Review validation results before making data quality decisions.
- Preserve source Parquet files for audit and investigation.
- Investigate unexpected increases in invalid records.

**Important:** This script performs validation and investigation only. It does not create clean or quarantine tables and does not modify the source Parquet files.

**Implementation Note:** The script checks drop-off timestamps earlier than pickup timestamps, but does not classify equal timestamps as invalid. Its checks are not identical to those in `src/validate.py`, `src/quarantine_data.py` or `src/process_trips.py`.

---

## 18. Analytics and Visualization Reports

### 18.1 Analytics Script

The analytics and visualization script is:

`src/create_seasonality_charts.py`

This script analyses processed trip records and generates interactive HTML charts using the Altair visualization library.

### 18.2 Database and Output Locations

| Item | Location |
|---|---|
| Python Script | `src/create_seasonality_charts.py` |
| Database | `data/processed/fleetsense.duckdb` |
| Input Table | `trips` |
| Output Directory | `reports/` |
| Visualization Library | Altair |
| Output Format | HTML |

### 18.3 Analytics Reports Generated

The script generates seven HTML reports.

| No. | Report | Output File |
|---|---|---|
| 1 | Hourly Pickup Seasonality | `hourly_seasonality.html` |
| 2 | Weekday Pickup Seasonality | `weekday_seasonality.html` |
| 3 | Monthly Pickup Seasonality | `monthly_seasonality.html` |
| 4 | Top 10 Pickup Zones | `top_pickup_zones.html` |
| 5 | Bottom 10 Pickup Zones | `bottom_pickup_zones.html` |
| 6 | Top 10 Drop-off Zones | `top_dropoff_zones.html` |
| 7 | Bottom 10 Drop-off Zones | `bottom_dropoff_zones.html` |

### 18.4 Analytics Dimensions

The script analyses:

- Pickup trips by hour.
- Pickup trips by weekday.
- Pickup trips by month.
- Top 10 pickup locations.
- Bottom 10 pickup locations.
- Top 10 drop-off locations.
- Bottom 10 drop-off locations.

The monthly chart groups trips by month name. It combines records from all available years in the `trips` table.

### 18.5 Generate Analytics Reports

Run the following command from the project root directory:

```powershell
.\.venv\Scripts\python.exe .\src\create_seasonality_charts.py
```

The script connects to the processed DuckDB database in read-only mode and generates all seven HTML charts.

### 18.6 Review Generated Reports

After execution:

1. Open the project `reports/` directory.
2. Confirm that all seven HTML files exist.
3. Open the HTML files in a web browser.
4. Check that the charts display the expected analytics.
5. Review the terminal output for successful report generation.

### 18.7 Operational Precautions

- Confirm that `data/processed/fleetsense.duckdb` exists.
- Ensure that the `trips` table is available.
- Confirm that the Python environment has Altair installed.
- Ensure that the `reports/` directory is writable.
- Review the generated charts before using them in presentations.
- Existing HTML files with the same names may be overwritten.

**Important:** The script reads the database in read-only mode. It does not modify the processed trip records or database tables. However, it writes HTML report files to the `reports/` directory.

---

## 19. Additional Data Analysis and Inspection Scripts

### 19.1 Overview

The `src/` directory contains additional Python scripts used for raw dataset inspection, schema verification, and data quality investigations.

These scripts support exploratory analysis of extreme trip distances, negative total amounts, and zero-distance records.

The scripts use DuckDB to query Parquet files or the processed FleetSense database.

### 19.2 Raw Dataset Inspection

#### Script: `src/inspect_data.py`

**Purpose:** Inspect the January 2024 Yellow Taxi dataset.

**Input:**

`data/raw/yellow_tripdata_2024-01.parquet`

**Operations:**

- Reads the January 2024 Parquet dataset.
- Displays the first five records.
- Calculates the total row count.
- Displays the column names.
- Uses a temporary in-memory DuckDB connection.

**Execution:**

```powershell
.\.venv\Scripts\python.exe .\src\inspect_data.py
```

**Precaution:** The January 2024 Parquet file must exist before running this script.

### 19.3 Dataset Schema Inspection

#### Script: `src/check_schema.py`

**Purpose:** Inspect the schema of the 2024 Yellow Taxi dataset.

**Input:**

`data/raw/yellow_tripdata_2024-*.parquet`

**Operations:**

- Reads matching 2024 Parquet files.
- Uses DuckDB `DESCRIBE` to inspect the dataset.
- Displays column names and data types.
- Uses an in-memory DuckDB connection.

**Execution:**

```powershell
.\.venv\Scripts\python.exe .\src\check_schema.py
```

**Precaution:** The required 2024 Parquet files must exist in `data/raw/`.

### 19.4 Extreme Trip Distance Analysis

#### Script: `src/analyze_all_extreme_distances.py`

**Purpose:** Analyse all trips with extreme distances.

**Database:** `data/processed/fleetsense.duckdb`

**Input Table:** `trips`

**Filter Condition:**

`trip_distance > 100`

**Analysis includes:**

- Total number of extreme-distance records.
- Minimum, maximum, and average trip distance.
- VendorID distribution.
- Payment type distribution.
- Top 20 records ordered by trip distance.

**Execution:**

```powershell
.\.venv\Scripts\python.exe .\src\analyze_all_extreme_distances.py
```

#### Script: `src/analyze_extreme_distances.py`

**Purpose:** Investigate trips with both negative total amounts and extreme distances.

**Database:** `data/processed/fleetsense.duckdb`

**Input Table:** `trips`

**Filter Conditions:**

- `total_amount < 0`
- `trip_distance > 100`

**Analysis includes:**

- Overall distance statistics.
- VendorID distribution.
- Payment type distribution.
- Top 20 extreme-distance records.

**Execution:**

```powershell
.\.venv\Scripts\python.exe .\src\analyze_extreme_distances.py
```

### 19.5 Negative Total Amount Analysis

#### Script: `src/analyze_negative_amounts.py`

**Purpose:** Investigate records with negative total amounts.

**Database:** `data/processed/fleetsense.duckdb`

**Input Table:** `trips`

**Filter Condition:**

`total_amount < 0`

**Analysis includes:**

- Negative amount records by VendorID.
- Negative amount records by payment type.
- Minimum, maximum, and average trip distance.
- Minimum, maximum, and average negative total amount.

**Execution:**

```powershell
.\.venv\Scripts\python.exe .\src\analyze_negative_amounts.py
```

### 19.6 Zero-Distance Trip Analysis

#### Script: `src/analyze_zero_distance_amounts.py`

**Purpose:** Analyse total amount categories for zero-distance trips.

**Filter Condition:**

`trip_distance = 0`

**Analysis includes:**

- Total zero-distance records.
- Negative total amount records.
- Zero total amount records.
- Positive total amount records.
- NULL total amount records.

**Execution:**

```powershell
.\.venv\Scripts\python.exe .\src\analyze_zero_distance_amounts.py
```

#### Script: `src/analyze_zero_distance_details.py`

**Purpose:** Examine the characteristics of zero-distance trips.

**Analysis includes:**

- VendorID distribution.
- Passenger count distribution.
- Payment type distribution.

**Execution:**

```powershell
.\.venv\Scripts\python.exe .\src\analyze_zero_distance_details.py
```

#### Script: `src/analyze_zero_distance_duration.py`

**Purpose:** Analyse trip duration for zero-distance records.

**Analysis includes:**

- Total zero-distance records.
- Positive-duration records.
- Zero-duration records.
- Negative-duration records.

**Execution:**

```powershell
.\.venv\Scripts\python.exe .\src\analyze_zero_distance_duration.py
```

### 19.7 Database and Execution Requirements

The following requirements apply to the six database analysis scripts:

| Item | Requirement |
|---|---|
| Python Environment | Project virtual environment |
| Database | `data/processed/fleetsense.duckdb` |
| Input Table | `trips` |
| Database Engine | DuckDB |
| Access Mode | Read-only |
| Output | Terminal / console |
| Required Python Package | DuckDB |

The raw dataset inspection scripts use temporary in-memory DuckDB connections instead of the processed database.

### 19.8 Operational Precautions

- Confirm that the required database or Parquet input files exist.
- Confirm that the `trips` table is available for database analysis scripts.
- Run commands from the project root directory.
- Ensure that the project virtual environment has the required dependencies.
- Review terminal output before using analysis results in reports.
- These scripts are intended for inspection and analysis, not for modifying the processed database.
- The analysis scripts do not create or export separate report files.

**Important:** The six database analysis scripts connect to the processed DuckDB database in read-only mode. The two dataset inspection scripts use in-memory DuckDB connections. These scripts do not modify the source database or Parquet files.

---

## 20. Automated Testing and Test Validation

### 20.1 Test File

The project contains the following automated test file:

- File: `tests/test_pipeline.py`
- Testing framework: Pytest
- Supporting libraries: DuckDB and Polars

### 20.2 Test 1 – Invalid Timestamp Detection

Test function:

`test_quarantine_logic_catches_bad_rows()`

**Purpose:**

- Tests detection of invalid trip timestamps.
- Compares pickup and drop-off timestamps.
- Identifies records where drop-off time is less than or equal to pickup time.

**Expected result:**

- Two sample records are created.
- One record is identified as having an invalid timestamp.

**Note:** Although the sample includes a negative fare amount, this test does not explicitly validate negative fare detection. Despite the function name, this is not a complete test of the production quarantine pipeline.

### 20.3 Test 2 – Twelve-Month Ingestion Idempotency

Test function:

`test_twelve_month_ingestion_is_idempotent()`

**Purpose:**

- Creates temporary sample data for all 12 months.
- Tests the ingestion process using a temporary DuckDB database.
- Verifies that repeated ingestion does not insert duplicate records.

**Validation checks:**

- First ingestion adds 12 rows.
- Second ingestion adds 0 new rows.
- Monthly row counts remain unchanged.
- All 12 months are recorded in `ingestion_log`.
- Total records in `raw_trips` remain 12.

The test uses temporary files and a temporary database, leaving the main project database unchanged.

### 20.4 Running Automated Tests

From the project root directory, execute:

```powershell
.\.venv\Scripts\python.exe -m pytest -v
```

Latest verified test result (30 November 2026):

- Total tests: 2
- Passed: 2
- Failed: 0
- Execution time: 3.42 seconds

### 20.5 Operational Notes

- Run automated tests after modifying ingestion or validation logic.
- Review test failures before committing code changes.
- These tests use synthetic sample data.
- They do not represent a complete test of every production pipeline component.

---

**End of Operations Runbook**

**Document Status:** Draft – review and operational verification required.