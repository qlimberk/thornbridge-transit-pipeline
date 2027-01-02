
from pathlib import Path

import duckdb

DB_PATH = Path("data/fleetsense.duckdb")

TEST_START = "2024-11-01 00:00:00"
TEST_END = "2025-01-01 00:00:00"


def run_seasonal_naive():
    con = duckdb.connect(str(DB_PATH))

    try:
        # Predict demand using the same hour from the previous week.
        con.execute(
            """
            CREATE OR REPLACE TABLE seasonal_naive_predictions AS
            SELECT
                current.pickup_hour,
                current.zone_id,
                current.trip_count AS actual_demand,
                previous.trip_count AS predicted_demand
            FROM forecasting_data current
            INNER JOIN forecasting_data previous
                ON current.zone_id = previous.zone_id
                AND previous.pickup_hour =
                    current.pickup_hour - INTERVAL '7 days'
            WHERE current.pickup_hour >= ?
              AND current.pickup_hour < ?
            """,
            [TEST_START, TEST_END],
        )

        # Calculate evaluation metrics.
        metrics = con.execute(
            """
            SELECT
                COUNT(*) AS total_predictions,
                AVG(ABS(actual_demand - predicted_demand)) AS mae,
                SQRT(
                    AVG(POWER(actual_demand - predicted_demand, 2))
                ) AS rmse,
                100.0 * SUM(ABS(actual_demand - predicted_demand))
                    / NULLIF(SUM(actual_demand), 0) AS wape
            FROM seasonal_naive_predictions
            """
        ).fetchone()

        print("\\nSEASONAL NAIVE BASELINE RESULTS")
        print("--------------------------------")
        print(f"Total predictions : {metrics[0]:,}")
        print(f"MAE               : {metrics[1]:.2f}")
        print(f"RMSE              : {metrics[2]:.2f}")
        print(f"WAPE              : {metrics[3]:.2f}%")

        print("\\nSample predictions:")
        rows = con.execute(
            """
            SELECT *
            FROM seasonal_naive_predictions
            ORDER BY pickup_hour, zone_id
            LIMIT 10
            """
        ).fetchall()

        for row in rows:
            print(row)

    finally:
        con.close()


if __name__ == "__main__":
    run_seasonal_naive()
