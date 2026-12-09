# FleetSense Phase 2 - PRD Summary

## 1. Project Overview

FleetSense Phase 2 focuses on developing demand forecasting models and a prediction service for MetroCab operations. The main objective is to forecast hourly taxi demand for each zone for the next seven days using historical NYC TLC trip data.

These forecasts will help operations teams understand expected demand and make better vehicle allocation and dispatch decisions.

## 2. Data Window

The project uses the historical NYC TLC Yellow Taxi dataset from January 2024 to December 2024, carried forward from the Phase 1 data foundation.

The data must be checked, cleaned, and prepared before model training. Data quality issues should be documented, and any quarantined records must be traceable.

## 3. Forecasting Requirements

The forecasting pipeline must:

- Create time-based features, including lag values, rolling statistics, calendar features, and holiday indicators.
- Implement a seasonal-naive baseline using demand from the same hour in the previous week.
- Evaluate at least two forecasting model families.
- Use at least three rolling-origin validation folds.
- Track experiments and model results using MLflow.
- Prevent data leakage and ensure reproducible model evaluation.
- Provide a model card documenting the selected model.

## 4. Client Business Requirement

The client-specific requirement is for Lantern Roadside Assist, represented by Revathi Callahan, Dispatch Manager.

The business question is:

**Which 10 zones are expected to be the busiest during the next shift?**

The solution should provide a ranked list of the top 10 busiest zones rather than displaying every zone. The ranking API must support this requirement, and backtesting must measure how frequently the predicted top 10 zones match the actual top 10 zones.

## 5. Change Request - CR-2

The project must also support four-hour shift-level forecasts with prediction intervals.

The solution should calculate and report prediction interval coverage so that users can understand the uncertainty associated with forecasts.

## 6. Technology and Quality Requirements

The project will use Python 3.11 or later, with locked dependencies and a reproducible development environment.

Key technologies include DuckDB, Parquet, Polars or pandas, scikit-learn, LightGBM or statsmodels, MLflow, FastAPI, Streamlit, pytest, Ruff, and GitHub Actions.

The prediction API must include input validation, model version information, and OpenAPI documentation. The target API response time is below 300 milliseconds at the 95th percentile.

Automated tests, code quality checks, documentation, and secure handling of secrets are required.

## 7. Acceptance Criteria

The project will be considered successful when:

- The selected forecasting model performs better than the seasonal-naive baseline overall.
- Evaluation follows time-based validation without data leakage.
- The API produces verified forecasts for at least three zones.
- The client-specific top 10 busiest-zone requirement is implemented and evaluated.
- CR-2 four-hour forecasts and prediction intervals are demonstrated.
- The project is reproducible and properly documented.

## 8. Timeline

- 9 December 2026: Design document approval.
- 11 December 2026: Foundation milestone.
- 20 December 2026: Candidate models milestone.
- 21 December 2026: CR-2 milestone.
- 2 January 2027: Submission opens.
- 7 January 2027: Final release deadline.

## 9. Summary

FleetSense Phase 2 extends the Phase 1 data foundation into a forecasting and prediction service. The project combines time-series forecasting, model evaluation, a ranked top 10 zone prediction for the client, and an API-based delivery system. The final solution must be accurate, reproducible, tested, documented, and suitable for operational decision-making.
