from pathlib import Path

import duckdb

DB_PATH = Path("data/fleetsense.duckdb")

START_DATE = "2024-01-01 00:00:00"
END_DATE = "2025-01-01 00:00:00"

MIN_ACTIVE_HOURS = 8000


def prepare_forecasting_data():
    con = duckdb.connect(str(DB_PATH))

    try:
        # Select zones with sufficient historical data
        eligible_zones = con.execute(
            """
            SELECT zone_id
            FROM agg_hourly_zone_demand
            WHERE pickup_hour >= ?
              AND pickup_hour < ?
            GROUP BY zone_id
            HAVING COUNT(*) >= ?
            ORDER BY zone_id
            """,
            [START_DATE, END_DATE, MIN_ACTIVE_HOURS],
        ).fetchall()

        zone_ids = [row[0] for row in eligible_zones]

        if not zone_ids:
            raise ValueError("No eligible zones found.")

        print(f"Eligible zones: {len(zone_ids)}")

        # Build complete hourly dataset for eligible zones.
        # The missing DST hour (2024-03-10 02:00) is naturally excluded.
        con.execute(
            """
            CREATE OR REPLACE TABLE forecasting_data AS
            WITH hours AS (
                SELECT hour AS pickup_hour
                FROM generate_series(
                    CAST(? AS TIMESTAMP),
                    CAST(? AS TIMESTAMP) - INTERVAL 1 HOUR,
                    INTERVAL 1 HOUR
                ) AS t(hour)
                WHERE hour <> TIMESTAMP '2024-03-10 02:00:00'
            ),
            zones AS (
                SELECT UNNEST(?) AS zone_id
            )
            SELECT
                h.pickup_hour,
                z.zone_id,
                COALESCE(a.trip_count, 0) AS trip_count
            FROM hours h
            CROSS JOIN zones z
            LEFT JOIN agg_hourly_zone_demand a
                ON a.pickup_hour = h.pickup_hour
                AND a.zone_id = z.zone_id
            ORDER BY z.zone_id, h.pickup_hour
            """,
            [START_DATE, END_DATE, zone_ids],
        )

        # Verify the resulting dataset
        result = con.execute(
            """
            SELECT
                COUNT(*) AS total_records,
                COUNT(DISTINCT zone_id) AS total_zones,
                COUNT(DISTINCT pickup_hour) AS total_hours,
                SUM(trip_count) AS total_trips,
                SUM(CASE WHEN trip_count = 0 THEN 1 ELSE 0 END) AS zero_demand_rows
            FROM forecasting_data
            """
        ).fetchone()

        print("\nForecasting Dataset Created Successfully")
        print(f"Total records: {result[0]:,}")
        print(f"Total zones: {result[1]}")
        print(f"Total hours: {result[2]}")
        print(f"Total trips: {result[3]:,}")
        print(f"Zero-demand rows: {result[4]:,}")

    finally:
        con.close()


if __name__ == "__main__":
    prepare_forecasting_data()