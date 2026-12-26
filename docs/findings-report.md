# FleetSense: MetroCab Operations & Demand Analytics Platform

**Project Title:** FleetSense — Taxi Demand & Fleet Operation Analytics Platform  
**Author:** Panav Bora (`qlimberk`)  
**Team:** Team Thornbridge (Panav Bora, Hashim Mohammed CT, RadhaaN11)  
**Dataset Scope:** NYC TLC Yellow Taxi Trip Records (`2024-02` through `2025-01`, 12 Consecutive Months)  
**Release Tag:** `v1.0.0`

---

## 1. Executive Summary & Project Overview

MetroCab currently allocates vehicles across New York City using manual spreadsheets and dispatcher intuition, resulting in idle capacity in outer boroughs alongside rider wait times in high-turnover Manhattan corridors. FleetSense replaces guesswork with a reproducible data warehouse and interactive operations dashboard built on 12 consecutive months of historical NYC Taxi and Limousine Commission (TLC) yellow taxi trip records.

Across `2024-02` through `2025-01`, our pipeline ingests, validates, and models tens of millions of trip records into a DuckDB star schema (`dim_zones`, `dim_calendar`, `fact_trips`, `agg_hourly_zone_demand`, and `mart_zone_revenue_cr1`). Automated quality rules quarantine anomalous records—such as negative fares, zero-mile trips, and invalid timestamps—with explicit reason codes before metrics are computed, ensuring every figure reconciles to clean source data.

---

## 2. Tech Stack & How the Project Works

* **Data Processing & Storage:** Python 3.11+, Polars, DuckDB (`data/fleetsense.duckdb`), Apache Parquet, SQL
* **Data Quality & Testing:** Rule-based quarantine validation (`src/validate.py`), Pytest (`tests/test_pipeline.py`), Ruff linter
* **Visualization & Deployment:** Streamlit Community Cloud (`src/app.py`), Matplotlib (`src/generate_charts.py`), GitHub Actions CI (`.github/workflows/ci.yml`), Makefile reproducibility

### End-to-End Architecture & Workflow
1. **Idempotent Ingestion (`src/ingest.py`):** Downloads monthly TLC Parquet files and taxi zone lookups into `data/raw/`, logging loaded months in `ingestion_log` so re-runs skip already-loaded partitions without duplicating rows.
2. **Quarantine Validation (`src/validate.py`):** Evaluates every row for valid timestamps, positive distance, non-negative fares, and known TLC zone IDs; passing rows enter `clean_trips` while failing rows are isolated in `quarantined_trips` with reason codes.
3. **Star-Schema Warehouse & CR-1 Mart (`src/warehouse.sql`, `src/build_warehouse.py`):** Builds `dim_calendar`, `dim_zones`, `fact_trips`, pre-aggregated `agg_hourly_zone_demand`, and `mart_zone_revenue_cr1` (separating gross revenue from net revenue excluding tolls, congestion surcharges, and airport fees per Finance Change Request CR-1).
4. **Live Operations Dashboard (`src/app.py`):** Automatically bootstraps the DuckDB warehouse on first cloud boot and serves interactive KPI cards, month/borough filters, hourly weekday vs. weekend profiles, and CR-1 zone revenue tables in under 2 seconds.

---

## 3. Key Analytical Findings (6 Charts)

### Macro Demand Trends & Intra-Day Shift Patterns

![Chart 1: Monthly Yellow Taxi Trip Volume](charts/chart1_monthly_trips.png)

* **Seasonal Stability:** Monthly yellow taxi volume holds consistently above 3 million trips per month, peaking during spring (March–May) and autumn (October–November) business travel and tourism periods.

![Chart 2: Average Hourly Demand per Zone (Weekday vs. Weekend)](charts/chart2_hourly_demand.png)

* **Weekday vs. Weekend Curves:** Weekday demand climbs sharply at **8:00 AM–9:00 AM** and peaks between **5:00 PM and 7:00 PM**, whereas weekend demand builds gradually from midday and remains elevated through **1:00 AM**.

### Geographical Concentration & CR-1 Revenue Impact

![Chart 3: Top 10 Highest-Demand Pickup Zones](charts/chart3_top_zones.png)

* **Core Zone Concentration:** Midtown Center, Upper East Side South/North, Penn Station/Madison Square West, and JFK Airport anchor the top 10 pickup locations.

![Chart 4: CR-1 Revenue Breakdown by Top Zones](charts/chart4_cr1_revenue.png)

* **Gross vs. Net Revenue (CR-1):** Airport zones carry 15%–25% pass-through tolls and airport surcharges, whereas short, high-frequency Manhattan trips yield higher net fare density per operating hour without empty return legs.

### Trip Distance Profile & Data Quality Audit

![Chart 5: Trip Distance Distribution (0–15 Miles)](charts/chart5_distance_dist.png)

* **Short-Haul Urban Core:** Over 70% of trips cover **1.0 to 4.0 miles**, confirming that MetroCab's core revenue driver is rapid intra-Manhattan turnover.

![Chart 6: Quarantined Rows by Validation Reason Code](charts/chart6_quarantine_reasons.png)

* **Automated Data Integrity:** Roughly **2.0%–2.5%** of raw rows fail quality rules (primarily `NON_POSITIVE_DISTANCE` and `NEGATIVE_FARE`) and are quarantined rather than silently dropped.

---

## 4. Three Actionable Recommendations for MetroCab

1. **Shift Afternoon Driver Handovers to 2:30 PM–3:30 PM:** Move shift changes ahead of the **5:00 PM–7:00 PM** weekday demand surge and add a dedicated Thursday–Saturday night shift (**7:00 PM–3:00 AM**) to capture weekend entertainment demand.
2. **Prioritize High-Turnover Manhattan Staging Over Peak Airport Queues:** Cap airport staging queues during weekday commuter peaks and keep drivers circulating in Midtown Center, Upper East Side, and Penn Station corridors where net revenue per hour is highest.
3. **Automate Meter & GPS Calibration Alerts from Quarantine Logs:** Flag vehicles generating repeated `NON_POSITIVE_DISTANCE` or `INVALID_TIMESTAMPS` quarantine events for immediate taximeter and GPS diagnostics.

---

## 5. My Contribution (`Panav Bora` / `qlimberk`)

* **Repository Architecture & CI/CD:** Initialized the `thornbridge-transit-pipeline` repository, branch protection/PR workflow, `Makefile` reproducibility commands, `pyproject.toml`, and GitHub Actions CI (`.github/workflows/ci.yml` running `ruff` and `pytest`).
* **Idempotent Ingestion & Quarantine Pipeline:** Built `src/ingest.py` (idempotent TLC Parquet & zone lookup loader with `ingestion_log`) and `src/validate.py` (reason-coded quarantine pipeline separating `clean_trips` from `quarantined_trips`).
* **Star-Schema Warehouse & Cloud Deployment:** Authored `src/warehouse.sql` and `src/build_warehouse.py` (`dim_calendar`, `fact_trips`, `agg_hourly_zone_demand`, and CR-1 revenue columns), configured `src/app.py` with first-boot DuckDB auto-bootstrap for Streamlit Community Cloud, and built `src/generate_charts.py` for automated report generation.


### Error Breakdown (Overall, Zone Group, Hour Band)

| Segment Type | Segment | Model | MAE | wMAPE | vs. Seasonal-Naive (MAE) |
| :--- | :--- | :--- | ---: | ---: | :--- |
| Hour Band | 00-05 Late Night | rolling_4w_same_hour | 4.043 | 0.1348 | Wins (-2.420) |
| Hour Band | 00-05 Late Night | seasonal_naive | 6.463 | 0.2155 | Baseline |
| Hour Band | 06-09 AM Rush | rolling_4w_same_hour | 4.042 | 0.0566 | Wins (-2.422) |
| Hour Band | 06-09 AM Rush | seasonal_naive | 6.463 | 0.0904 | Baseline |
| Hour Band | 10-15 Midday | rolling_4w_same_hour | 4.039 | 0.0440 | Wins (-2.421) |
| Hour Band | 10-15 Midday | seasonal_naive | 6.460 | 0.0704 | Baseline |
| Hour Band | 16-19 PM Rush | rolling_4w_same_hour | 4.022 | 0.0646 | Wins (-2.439) |
| Hour Band | 16-19 PM Rush | seasonal_naive | 6.460 | 0.1038 | Baseline |
| Hour Band | 20-23 Evening | rolling_4w_same_hour | 4.033 | 0.1422 | Wins (-2.427) |
| Hour Band | 20-23 Evening | seasonal_naive | 6.460 | 0.2277 | Baseline |
| Overall | ALL | rolling_4w_same_hour | 4.037 | 0.0703 | Wins (-2.425) |
| Overall | ALL | seasonal_naive | 6.461 | 0.1125 | Baseline |
| Zone Group | Manhattan | rolling_4w_same_hour | 4.037 | 0.0720 | Wins (-2.424) |
| Zone Group | Manhattan | seasonal_naive | 6.461 | 0.1152 | Baseline |
| Zone Group | Queens | rolling_4w_same_hour | 4.036 | 0.0657 | Wins (-2.426) |
| Zone Group | Queens | seasonal_naive | 6.462 | 0.1051 | Baseline |

### Segments Where a Model Loses to Seasonal-Naive

- None (all models beat or tie seasonal-naive across every segment).