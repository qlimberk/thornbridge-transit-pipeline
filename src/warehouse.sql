-- 1. Calendar Dimension (dim_calendar)
CREATE OR REPLACE TABLE dim_calendar AS
WITH bounds AS (
    SELECT
        MIN(CAST(tpep_pickup_datetime - INTERVAL '4 hours' AS DATE)) AS min_date,
       MAX(CAST(tpep_pickup_datetime - INTERVAL '4 hours' AS DATE)) AS max_date
    FROM clean_trips
),
dates AS (
    SELECT UNNEST(generate_series(min_date, max_date, INTERVAL 1 DAY))::DATE AS date_key
    FROM bounds
)
SELECT
    date_key,
    EXTRACT(YEAR FROM date_key) AS year,
    EXTRACT(MONTH FROM date_key) AS month,
    STRFTIME(date_key, '%Y-%m') AS year_month,
    EXTRACT(DAY FROM date_key) AS day,
    EXTRACT(ISODOW FROM date_key) AS day_of_week, -- 1=Monday, 7=Sunday
    DAYNAME(date_key) AS day_name,
    CASE WHEN EXTRACT(ISODOW FROM date_key) IN (6, 7) THEN TRUE ELSE FALSE END AS is_weekend
FROM dates;

-- 2. Trips Fact Table (fact_trips)
-- Includes pre-computed duration and revenue breakdown (with and without tolls/surcharges)
CREATE OR REPLACE TABLE fact_trips AS
SELECT
    ROW_NUMBER() OVER () AS trip_id,
    VendorID AS vendor_id,
    tpep_pickup_datetime AS pickup_datetime,
    tpep_dropoff_datetime AS dropoff_datetime,
    CAST(tpep_pickup_datetime - INTERVAL '4 hours' AS DATE) AS pickup_date,
    DATE_TRUNC('hour', tpep_pickup_datetime) AS pickup_hour,
    EXTRACT(HOUR FROM tpep_pickup_datetime) AS hour_of_day,
    PULocationID AS pickup_zone_id,
    DOLocationID AS dropoff_zone_id,
    passenger_count,
    trip_distance,
    DATE_DIFF('second', tpep_pickup_datetime, tpep_dropoff_datetime) / 60.0 AS trip_duration_min,
    payment_type,
    fare_amount,
    tip_amount,
    tolls_amount,
    total_amount,
    (total_amount - COALESCE(tolls_amount, 0) - COALESCE(congestion_surcharge, 0) - COALESCE(airport_fee, 0)) AS revenue_excl_tolls_surcharges,
    source_month
FROM clean_trips;

-- 3. Hourly Zone Demand Table (agg_hourly_zone_demand)
-- Powers fast (<2s) Streamlit queries and future ML forecasting
CREATE OR REPLACE TABLE agg_hourly_zone_demand AS
SELECT
    pickup_hour,
    pickup_date,
    hour_of_day,
    pickup_zone_id AS zone_id,
    COUNT(*) AS trip_count,
    SUM(passenger_count) AS total_passengers,
    SUM(trip_distance) AS total_distance,
    AVG(trip_duration_min) AS avg_duration_min,
    SUM(fare_amount) AS total_fare,
    SUM(total_amount) AS total_revenue,
    SUM(revenue_excl_tolls_surcharges) AS total_revenue_excl_tolls_surcharges
FROM fact_trips
GROUP BY 1, 2, 3, 4;

-- 4. CR-1 Zone Revenue Breakdown (mart_zone_revenue_cr1)
-- Reports gross revenue, net revenue (excl. tolls & surcharges), and difference per pickup zone
CREATE OR REPLACE TABLE mart_zone_revenue_cr1 AS
SELECT
    f.pickup_zone_id AS zone_id,
    z.Borough AS borough,
    z.Zone AS zone_name,
    COUNT(*) AS total_trips,
    ROUND(SUM(f.total_amount), 2) AS revenue_with_tolls_surcharges,
    ROUND(SUM(f.revenue_excl_tolls_surcharges), 2) AS revenue_without_tolls_surcharges,
    ROUND(SUM(f.total_amount) - SUM(f.revenue_excl_tolls_surcharges), 2) AS tolls_and_surcharges_diff,
    ROUND(
        (SUM(f.total_amount) - SUM(f.revenue_excl_tolls_surcharges))
        / NULLIF(COUNT(*), 0), 2
    ) AS avg_surcharge_per_trip,
    ROUND(
        CASE 
            WHEN SUM(f.total_amount) > 0 
            THEN ((SUM(f.total_amount) - SUM(f.revenue_excl_tolls_surcharges)) / SUM(f.total_amount)) * 100 
            ELSE 0 
        END, 
        2
    ) AS surcharge_share_pct
FROM fact_trips f
LEFT JOIN dim_zones z
    ON f.pickup_zone_id = z.LocationID
GROUP BY 1, 2, 3
ORDER BY tolls_and_surcharges_diff DESC;
