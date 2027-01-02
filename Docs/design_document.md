# FleetSense – Design Document

## 1. Project Overview

FleetSense is a data analytics project based on NYC TLC Yellow Taxi trip records. The project aims to build a reliable data pipeline and analytical warehouse to understand taxi trip activity, revenue, demand patterns and operational trends.

The project will process at least 12 consecutive months of Yellow Taxi data for January to December 2025.

## 2. Data Sources and Ingestion

The project uses the following datasets:

1. **NYC TLC Yellow Taxi Trip Records:** Contains trip-level information such as pickup time, drop-off time, pickup and drop-off zones, trip distance, fares, surcharges and total amounts.
2. **NYC TLC Taxi Zone Lookup:** Contains taxi zone IDs, boroughs, zone names and service zones.

### Data Storage

- Raw datasets are stored in the local project `raw/` directory.
- Processed and validated datasets are stored in `data/processed/`.
- Raw datasets will not be committed to the GitHub repository.
- The pipeline processes 12 monthly Yellow Taxi Parquet files for January–December 2025.
- Processing is designed to be repeatable.

## 3. Proposed Warehouse Model

The analytical warehouse is planned to be built using DuckDB.

### Fact Table: fact_trips

Stores individual taxi trip records, including:

- Pickup and drop-off timestamps.
- Pickup and drop-off location IDs.
- Trip distance.
- Fare amount.
- Extra charges, tolls and surcharges.
- Total amount.

### Dimension Table: dim_zones

Stores taxi zone information, including:

- Location ID.
- Borough.
- Zone name.
- Service zone.

### Dimension Table: dim_calendar

Stores calendar information, including:

- Date.
- Day.
- Weekday.
- Month.
- Year.

### Analytical Table: hourly_demand_by_zone

Stores hourly trip demand grouped by pickup zone and pickup time.

**Note:** This is the proposed warehouse design. Tables will be marked as implemented only after their creation and validation.

## 4. Metric Definitions

The following metrics are used consistently throughout the project. Monthly metrics are calculated using valid taxi trip records from January to December 2025.

- **Total Trips:** Count of valid taxi trip records after applying data validation rules.
- **Total Revenue:** Sum of `total_amount` for all valid trips. This includes the fare and additional charges recorded in the total amount.
- **Average Fare:** Mean of `fare_amount` across all valid trips.
- **Average Trip Duration:** Mean difference between drop-off and pickup timestamps, measured in minutes.
- **Hourly Demand:** Number of valid trips grouped by pickup hour and pickup zone.
- **Aggregate Trip Activity Proxy:** Total valid trip-duration minutes divided by the total calendar minutes in the month, multiplied by 100.

### Utilisation Proxy Limitation

The aggregate trip activity proxy measures total trip activity relative to the calendar time in a month. It can exceed 100% because multiple taxis can operate simultaneously.

This metric does not represent actual fleet utilisation. Actual fleet utilisation requires information about the number of available vehicles and their available operating time.

Monthly metric results are saved in `reports/metrics_2025.csv`. An annual summary is also generated.

## 5. Data Quality and Validation

The pipeline performs the following validation checks:

- Required columns and data types.
- Missing or invalid values.
- Drop-off timestamp must be after pickup timestamp.
- Trip duration must be greater than zero and no more than 24 hours.
- Fare and total amounts must be non-negative.
- Duplicate trip records.
- Valid pickup and drop-off zone IDs, where zone lookup validation is implemented.

Invalid records are separated into quarantine files with appropriate reason codes.

Processing logs
