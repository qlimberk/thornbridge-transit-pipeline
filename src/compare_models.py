
import duckdb

DB_PATH = "data/fleetsense.duckdb"

con = duckdb.connect(DB_PATH)

# Combine predictions from all three models
con.execute("""
CREATE OR REPLACE TABLE all_model_predictions AS

SELECT
    'Seasonal Naive' AS model,
    pickup_hour,
    zone_id,
    actual_demand,
    predicted_demand
FROM seasonal_naive_predictions

UNION ALL

SELECT
    'Statsmodels' AS model,
    pickup_hour,
    zone_id,
    actual_demand,
    predicted_demand
FROM statsmodels_predictions

UNION ALL

SELECT
    'LightGBM' AS model,
    pickup_hour,
    zone_id,
    actual_demand,
    predicted_demand
FROM lightgbm_predictions;
""")

# 1. Overall comparison
con.execute("""
CREATE OR REPLACE TABLE model_comparison_overall AS
SELECT
    model,
    COUNT(*) AS total_predictions,
    ROUND(AVG(ABS(actual_demand - predicted_demand)), 2) AS mae,
    ROUND(
        SQRT(AVG(POWER(actual_demand - predicted_demand, 2))),
        2
    ) AS rmse,
    ROUND(
        100.0 * SUM(ABS(actual_demand - predicted_demand))
        / NULLIF(SUM(actual_demand), 0),
        2
    ) AS wape_percent
FROM all_model_predictions
GROUP BY model
ORDER BY mae;
""")

# 2. Zone-wise comparison
con.execute("""
CREATE OR REPLACE TABLE model_comparison_by_zone AS
SELECT
    model,
    zone_id,
    COUNT(*) AS total_predictions,
    ROUND(AVG(ABS(actual_demand - predicted_demand)), 2) AS mae,
    ROUND(
        SQRT(AVG(POWER(actual_demand - predicted_demand, 2))),
        2
    ) AS rmse,
    ROUND(
        100.0 * SUM(ABS(actual_demand - predicted_demand))
        / NULLIF(SUM(actual_demand), 0),
        2
    ) AS wape_percent
FROM all_model_predictions
GROUP BY model, zone_id
ORDER BY zone_id, mae;
""")

# 3. Hour-band comparison
con.execute("""
CREATE OR REPLACE TABLE model_comparison_by_hour_band AS
WITH hourly_data AS (
    SELECT
        *,
        CASE
            WHEN EXTRACT(HOUR FROM pickup_hour) BETWEEN 0 AND 5
                THEN 'Night (00-05)'
            WHEN EXTRACT(HOUR FROM pickup_hour) BETWEEN 6 AND 11
                THEN 'Morning (06-11)'
            WHEN EXTRACT(HOUR FROM pickup_hour) BETWEEN 12 AND 17
                THEN 'Afternoon (12-17)'
            ELSE 'Evening (18-23)'
        END AS hour_band
    FROM all_model_predictions
)
SELECT
    model,
    hour_band,
    COUNT(*) AS total_predictions,
    ROUND(AVG(ABS(actual_demand - predicted_demand)), 2) AS mae,
    ROUND(
        SQRT(AVG(POWER(actual_demand - predicted_demand, 2))),
        2
    ) AS rmse,
    ROUND(
        100.0 * SUM(ABS(actual_demand - predicted_demand))
        / NULLIF(SUM(actual_demand), 0),
        2
    ) AS wape_percent
FROM hourly_data
GROUP BY model, hour_band
ORDER BY
    CASE hour_band
        WHEN 'Night (00-05)' THEN 1
        WHEN 'Morning (06-11)' THEN 2
        WHEN 'Afternoon (12-17)' THEN 3
        ELSE 4
    END,
    mae;
""")

# Display results
print("\n========== OVERALL MODEL COMPARISON ==========")
print(con.execute(
    "SELECT * FROM model_comparison_overall"
).fetchdf().to_string(index=False))

print("\n========== ZONE-WISE MODEL COMPARISON ==========")
print(con.execute(
    "SELECT * FROM model_comparison_by_zone"
).fetchdf().to_string(index=False))

print("\n========== HOUR-BAND MODEL COMPARISON ==========")
print(con.execute(
    "SELECT * FROM model_comparison_by_hour_band"
).fetchdf().to_string(index=False))

con.close()

print("\nModel comparison completed successfully!")
