# FleetSense â€“ Final Project Report



## 1. Project Overview



FleetSense â€“ Data Foundation and Operations Analytics is a data engineering and analytics project focused on processing, validating, and analysing 12 months of New York Yellow Taxi trip data for the year 2024.



The project uses Python, Polars, and DuckDB to build a repeatable data processing workflow. It includes monthly data ingestion, database storage, data quality validation, quarantine processing, duplicate analysis, and operational analytics.



The project repository is named **Thornbridge Transit Pipeline**. It contains the source code, documentation, analytical reports, quality reports, and supporting project evidence.



The main goal is to establish a reliable data foundation that supports accurate operational analysis and future business reporting.



## 2. Project Objectives



The main objectives of the FleetSense project are:



1. **Data Ingestion:** Process 12 months of Yellow Taxi trip data and load the records into DuckDB.



2. **Data Storage:** Maintain structured database tables for raw, clean, and quarantined trip records.



3. **Data Quality Validation:** Identify missing or invalid timestamps, negative financial values, invalid zone IDs, and trips with durations exceeding 24 hours.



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

| Git and GitHub | Version control and project collaboration |

| GitHub Actions | Continuous integration and automated checks |

| PowerShell | Running project commands in the Windows environment |



These tools support the project's data processing, quality validation, analysis, testing, and documentation workflows.

## 4. Data Processing & Validation



The project processes 12 months of New York Yellow Taxi trip data for 2024.



### Data Ingestion



Monthly Parquet files are loaded using Python and Polars. DuckDB is used to store and query the processed trip data. The ingestion workflow supports repeatable monthly processing.



### Data Validation



The validation workflow checks trip records for data quality issues, including:



\- Missing pickup and drop-off timestamps.

\- Invalid timestamps where drop-off is earlier than or equal to pickup.

\- Trip durations exceeding 24 hours.

\- Missing or negative fare amounts.

\- Missing or negative total amounts.

\- Missing or negative trip distances.

\- Missing or invalid pickup and drop-off zone IDs.



### Quarantine Processing



Records that fail the validation rules are separated into a quarantine table. Each quarantined record contains the corresponding validation reason.



Records that pass the validation rules are retained as clean records.



Zero-distance trips are allowed. Only negative trip distances are considered invalid under the approved project rule.



### Repeatable Processing



The workflow supports monthly reprocessing. When a month is processed again, the relevant month's clean and quarantined records are replaced, helping prevent duplicate data from repeated ingestion.

## 5. Duplicate Analysis Results



The project includes separate reports for exact duplicates and possible duplicates.



### Exact Duplicate Analysis



Exact duplicates are identified by comparing all 19 trip data columns used in the project.



The analysis identified:



\- Exact duplicate groups: 4

\- Extra duplicate records: 4



### Possible Duplicate Analysis



Possible duplicates are identified by comparing selected trip fields:



\- Pickup timestamp

\- Drop-off timestamp

\- Pickup location ID

\- Drop-off location ID

\- Trip distance

\- Fare amount



The analysis identified:



\- Possible duplicate groups: 2,739

\- Extra records in those groups: 2,739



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
- Lowest-demand month: January, with 2,964,581 trips.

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

Three local tests passed successfully, covering key areas of the data processing and validation workflow.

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

### Key Learnings

The project provided practical experience in:

- Using Python and Polars for data processing.
- Using DuckDB to store and query large datasets.
- Applying data validation and quarantine rules.
- Creating repeatable data ingestion workflows.
- Analysing duplicate records using selected data fields.
- Performing time-based and zone-based operational analysis.
- Writing automated tests and using Ruff for code quality.
- Using Git, GitHub, and GitHub Actions for version control and continuous integration.
- Documenting project decisions, results, and setup instructions.

These experiences improved the understanding of data engineering workflows and the importance of reliable data quality management.
## 9. Conclusion

The FleetSense project successfully developed a repeatable data processing and operational analytics workflow for 12 months of New York Yellow Taxi trip data from 2024.

The project brought together data ingestion, DuckDB storage, data quality validation, quarantine processing, duplicate analysis, and operational reporting.

The analysis provided insights into trip demand by hour, weekday, month, and pickup and drop-off zones. Separate reports were also created to document exact and possible duplicate records without automatically deleting or quarantining them.

Automated tests, code quality checks, and GitHub Actions were used to support the reliability of the project workflow. Documentation and setup instructions were also prepared to help others understand and run the project.

Overall, FleetSense provided practical experience in data engineering, data quality management, Python-based analytics, database operations, testing, and collaborative development.
## 7. Demand Forecasting and Model Evaluation

The Week 3 forecasting phase introduced machine learning and time-series models to predict hourly taxi demand across eligible pickup zones.

### Models Evaluated

Three forecasting models were implemented and evaluated:

- Seasonal Naive
- Statsmodels Holt-Winters
- LightGBM

### Model Performance

| Model | MAE | RMSE | WAPE |
|---|---:|---:|---:|
| LightGBM | 13.61 | 22.93 | 15.55% |
| Seasonal Naive | 24.84 | 47.03 | 28.37% |
| Statsmodels | 672.89 | 5122.20 | 768.69% |

LightGBM achieved the lowest MAE and WAPE among the evaluated models and was selected as the preferred forecasting model.

### MLflow Experiment Tracking

MLflow was integrated to track forecasting experiments and model performance.

- Experiment: FleetSense-D

