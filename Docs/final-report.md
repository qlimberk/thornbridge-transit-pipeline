# FleetSense – Final Project Report

## 1. Project Overview

FleetSense – Data Foundation and Operations Analytics is a data engineering and analytics project focused on processing, validating, and analysing 12 months of New York Yellow Taxi trip data for the year 2024.

The project uses Python, Polars, and DuckDB to build a repeatable data processing workflow. It includes monthly data ingestion, database storage, data quality validation, quarantine processing, duplicate analysis, and operational analytics.

The project repository is named **Thornbridge Transit Pipeline**. It contains the source code, documentation, analytical reports, quality reports, and supporting project evidence.

The main goal is to establish a reliable data foundation that supports accurate operational analysis and future business reporting.

## 2. Project Objectives

The main objectives of the FleetSense project are:

1. **Data Ingestion:** Process 12 months of Yellow Taxi trip data and load the records into DuckDB.

2. **Data Storage:** Maintain structured database tables for raw, clean, and quarantined trip records.

3. **Data Quality Validation:** Identify missing or invalid timestamps, negative trip distances, and invalid pickup or drop-off zone IDs according to the agreed validation rules. Allow zero trip distances and do not automatically quarantine trips exceeding 24 hours or records with negative or missing fare and total amounts.

4. **Quarantine Processing:** Separate records that fail validation from clean records and maintain their corresponding validation reasons.

5. **Duplicate Analysis:** Identify exact and possible duplicate records and generate separate CSV reports without automatically deleting or quarantining duplicates.

6. **Operational Analytics:** Analyse trip demand by hour, weekday, and month, and identify top and bottom pickup and drop-off zones.

7. **Repeatable Processing:** Support monthly reprocessing while replacing only the relevant month's clean and quarantined records.

8. **Testing and Documentation:** Maintain automated tests, code quality checks, project documentation, and setup instructions.

## 3. Technologies Used

The FleetSense project uses the following technologies and tools:

| Technology | Purpose |
|---|---|
| Python | Main programming language for data processing and validation |
| DuckDB | Database engine for storing and querying trip data |
| Polars | Data loading, transformation, and analysis |
| Pandera | Data validation support |
| HTTPX | HTTP requests and data access |
| Streamlit | Application and interactive interface support |
| Pytest | Automated testing |
| Ruff | Python code linting and formatting |
| LightGBM | Machine learning-based demand forecasting |
| Statsmodels | Statistical time-series forecasting using SARIMAX |
| Scikit-learn | Forecasting model evaluation metrics |
| Git and GitHub | Version control and project collaboration |
| GitHub Actions | Continuous integration and automated checks |
| PowerShell | Running project commands in the Windows environment |

These tools support the project's data processing, quality validation, analysis, forecasting, testing, and documentation workflows.

## 4. Data Processing & Validation

The project processes 12 months of New York Yellow Taxi trip data for 2024.

### Data Ingestion

Monthly Parquet files are loaded using Python and Polars. DuckDB is used to store and query the processed trip data. The ingestion workflow supports repeatable monthly processing.

### Data Validation

The validation workflow applies the agreed data quality rules:

- Missing pickup or drop-off timestamps are quarantined.
- Trips where the drop-off timestamp is earlier than the pickup timestamp are quarantined.
- Equal pickup and drop-off timestamps are allowed.
- Negative trip distances are quarantined. Zero trip distance is allowed.
- Invalid pickup or drop-off zone IDs are quarantined.
- Trips exceeding 24 hours are not automatically quarantined.
- Negative or missing fare amounts are not automatically quarantined.
- Negative or missing total amounts are not automatically quarantined.
- Exact and possible duplicates are reported separately and are not automatically deleted or quarantined.

### Quarantine Processing

Records that fail the agreed validation rules are separated into the quarantine table with their corresponding validation reasons.

The final validation results contain 1,575 quarantined records, all classified under the `INVALID_TIMESTAMPS` reason.

Records that pass the validation rules are retained as clean records.

### Repeatable Processing

The workflow supports monthly reprocessing. When a month is processed again, the corresponding month's clean and quarantined records are replaced, preventing duplicate records from repeated processing.

## 5. Duplicate Analysis Results

The project includes separate reports for exact duplicates and possible duplicates.

### Exact Duplicate Analysis

Exact duplicates are identified by comparing all 19 trip data columns used in the project.

The analysis identified:

- Exact duplicate groups: 4
- Extra duplicate records: 4

### Possible Duplicate Analysis

Possible duplicates are identified by comparing selected trip fields:

- Pickup timestamp
- Drop-off timestamp
- Pickup location ID
- Drop-off location ID
- Trip distance
- Fare amount

The analysis identified:

- Possible duplicate groups: 2,739
- Extra records in those groups: 2,739

### Duplicate Handling Policy

Exact and possible duplicates are reported separately in CSV files under `reports/quality/`.

Possible duplicates are treated as analysis results, not automatically as invalid records. Neither exact nor possible duplicates are automatically deleted or quarantined by the duplicate reporting process.

This approach preserves the original trip data while allowing further investigation.

## 6. Analytics & Findings

The project includes operational analysis of taxi trip demand across different time periods and pickup and drop-off zones.

### Time-Based Analysis

The hourly, weekday, and monthly analyses identified the following patterns:

- Peak demand hour: 18:00, with 2,955,724 trips.
- Lowest demand hour: 04:00, with 243,796 trips.
- Busiest weekday: Thursday, with 6,428,083 trips.
- Lowest-demand weekday: Monday, with 5,113,600 trips.
- Busiest month: October, with 3,833,741 trips.
- Lowest-demand month: January, with 2,964,561 trips.

### Zone Analysis

The project analysed pickup and drop-off activity using the taxi zone lookup data.

The zone lookup contains 265 unique zones. The analysis found no duplicate zone IDs, missing zone IDs, or unmatched zone records.

Some zones had limited activity. Zones 103 and 104 had no recorded activity in the analysed data, while Zone 199 had pickup activity but no drop-off activity. These zones were retained in the analysis.

### Analytical Reports

The project generated seven HTML reports covering:

- Hourly trip demand.
- Weekday trip demand.
- Monthly trip demand.
- Top pickup zones.
- Bottom pickup zones.
- Top drop-off zones.
- Bottom drop-off zones.

These reports help identify demand patterns and differences in activity across time periods and locations.

## 7. Testing & CI Results

Testing was performed to check the reliability and quality of the FleetSense project.

### Automated Testing

The project uses Pytest to run automated tests.

The latest recorded local test run completed successfully, with **10 tests passed**, covering key areas of the project workflow.

### Code Quality Checks

Ruff was used to check Python code quality and formatting. The local Ruff checks completed successfully.

### Continuous Integration

GitHub Actions was configured to run automated checks for the project.

The pull request checks completed successfully, with both CI checks passing.

### Testing Outcome

The successful local tests, Ruff checks, and GitHub Actions results provide evidence that the implemented workflow passes the project's current automated checks.

## 8. Challenges and Learnings

### Challenges

During the development of the FleetSense project, several data engineering and analysis challenges were addressed:

- Processing a large volume of trip records across 12 monthly data files.
- Identifying invalid timestamps and other data quality issues.
- Separating invalid records from clean records while preserving validation reasons.
- Designing repeatable monthly ingestion and reprocessing.
- Distinguishing exact duplicates from possible duplicates.
- Ensuring that duplicate analysis does not automatically remove potentially valid trip records.
- Maintaining consistent code quality and automated testing through GitHub Actions.
- Developing forecasting models and evaluating them across multiple rolling-origin folds.
- Comparing machine learning and statistical forecasting approaches against a seasonal-naive baseline.

### Key Learnings

The project provided practical experience in:

- Using Python and Polars for data processing.
- Using DuckDB to store and query large datasets.
- Applying data validation and quarantine rules.
- Creating repeatable data ingestion workflows.
- Analysing duplicate records using selected data fields.
- Performing time-based and zone-based operational analysis.
- Engineering lag, rolling, calendar, and public-holiday features.
- Training and evaluating LightGBM and SARIMAX forecasting models.
- Applying rolling-origin validation for time-series forecasting.
- Comparing forecasting models using MAE and RMSE.
- Writing automated tests and using Ruff for code quality.
- Using Git, GitHub, and GitHub Actions for version control and continuous integration.
- Documenting project decisions, results, and setup instructions.

These experiences improved the understanding of data engineering workflows, forecasting techniques, and the importance of reliable data quality management.

## 9. Forecasting Models & Evaluation

FleetSense Phase 2 extends the project from operational analytics to hourly taxi demand forecasting. The objective is to forecast hourly demand for each taxi zone using historical 2024 NYC Yellow Taxi data.

### Forecasting Approach

Three forecasting approaches were implemented and evaluated:

- **Seasonal-Naive:** A baseline model that uses demand from the same hour in the previous week (`lag_168`).
- **LightGBM:** A machine learning model trained using historical demand, lag, rolling, and calendar features.
- **Statsmodels SARIMAX:** A statistical time-series forecasting model trained separately for each taxi zone.

### Rolling-Origin Evaluation

The models were evaluated using three rolling-origin folds. Each fold used a seven-day testing period, covering 168 hours per zone.

| Fold | Training Data Cut-off | Testing Period | Training Rows | Testing Rows |
|---|---|---|---:|---:|
| Fold 1 | September 30, 2024 | October 1–7, 2024 | 1,685,304 | 44,184 |
| Fold 2 | October 31, 2024 | November 1–7, 2024 | 1,880,976 | 44,184 |
| Fold 3 | November 30, 2024 | December 1–7, 2024 | 2,070,336 | 44,184 |

Each test period contained 263 zones with 168 hourly observations per zone.

All three models were evaluated on the same test periods within each fold to ensure a consistent comparison.

### Model Performance

The models were compared using Mean Absolute Error (MAE) and Root Mean Squared Error (RMSE).

| Fold | Model | MAE | RMSE |
|---|---|---:|---:|
| Fold 1 | Seasonal-Naive | 4.6979 | 16.0223 |
| Fold 1 | LightGBM | 4.9742 | 15.0559 |
| Fold 1 | Statsmodels SARIMAX | 10.8439 | 33.9957 |
| Fold 2 | Seasonal-Naive | 4.9197 | 16.5880 |
| Fold 2 | LightGBM | 4.8572 | 15.4736 |
| Fold 2 | Statsmodels SARIMAX | 11.6143 | 36.4357 |
| Fold 3 | Seasonal-Naive | 8.0466 | 29.7895 |
| Fold 3 | LightGBM | 7.7026 | 27.4930 |
| Fold 3 | Statsmodels SARIMAX | 13.1549 | 40.6549 |

### Average Performance Across Three Folds

| Model | Average MAE | Average RMSE |
|---|---:|---:|
| Seasonal-Naive | 5.8880 | 20.8000 |
| LightGBM | **5.8447** | **19.3409** |
| Statsmodels SARIMAX | 11.8711 | 37.0288 |

### Findings

LightGBM achieved the best average performance across the three evaluation folds, with an average MAE of 5.8447 and an average RMSE of 19.3409.

The Seasonal-Naive baseline performed competitively, particularly in Fold 1. However, LightGBM achieved better average MAE and RMSE across all three folds.

In Fold 1, Seasonal-Naive achieved a lower MAE than LightGBM, while LightGBM achieved a lower RMSE. LightGBM performed better than the baseline on both metrics in Folds 2 and 3.

SARIMAX produced higher error values than the other two approaches. Convergence warnings were observed during model fitting for some zones, indicating that the optimization did not converge successfully in every case. These warnings should be considered when interpreting its results.

Overall, the evaluation indicates that LightGBM is the strongest of the three tested approaches based on average MAE and RMSE across the three rolling-origin folds.

## 10. Conclusion

The FleetSense project successfully developed a repeatable data processing and operational analytics workflow for 12 months of New York Yellow Taxi trip data from 2024.

The project brought together data ingestion, DuckDB storage, data quality validation, quarantine processing, duplicate analysis, and operational reporting.

The analysis provided insights into trip demand by hour, weekday, month, and pickup and drop-off zones. Separate reports were also created to document exact and possible duplicate records without automatically deleting or quarantining them.

The forecasting extension evaluated Seasonal-Naive, LightGBM, and Statsmodels SARIMAX models using three rolling-origin folds. LightGBM achieved the best average MAE and RMSE among the three tested approaches.

Automated tests, code quality checks, and GitHub Actions were used to support the reliability of the project workflow. Documentation and setup instructions were also prepared to help others understand and run the project.

Overall, FleetSense provided practical experience in data engineering, data quality management, Python-based analytics, database operations, time-series forecasting, model evaluation, testing, and collaborative development.