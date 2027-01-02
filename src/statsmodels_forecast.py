
from datetime import datetime
from pathlib import Path

import duckdb
import numpy as np
from statsmodels.tsa.holtwinters import ExponentialSmoothing

DB_PATH = Path("data/fleetsense.duckdb")

TEST_START = datetime(2024, 11, 1)
TEST_END = datetime(2025, 1, 1)


def run_statsmodels():
    con = duckdb.connect(str(DB_PATH))

    try:
        data = con.execute(
            """
            SELECT zone_id, pickup_hour, trip_count
            FROM forecasting_data
            ORDER BY zone_id, pickup_hour
            """
        ).fetchall()

        zones = {}
        for zone_id, timestamp, count in data:
            zones.setdefault(zone_id, []).append((timestamp, count))

        predictions = []

        for zone_id, records in zones.items():
            train = np.array(
                [count for timestamp, count in records
                 if timestamp < TEST_START],
                dtype=float,
            )

            test_records = [
                (timestamp, count)
                for timestamp, count in records
                if TEST_START <= timestamp < TEST_END
            ]

            if len(train) < 48 or not test_records:
                continue

            try:
                model = ExponentialSmoothing(
                    train,
                    trend="add",
                    seasonal="add",
                    seasonal_periods=24,
                    initialization_method="estimated",
                )

                fitted_model = model.fit(optimized=True)
                forecast = fitted_model.forecast(len(test_records))
                forecast = np.maximum(forecast, 0)

                for (timestamp, actual), predicted in zip(
                    test_records, forecast
                ):
                    predictions.append(
                        (timestamp, zone_id, actual, float(predicted))
                    )

                print(f"Zone {zone_id}: completed")

            except (ValueError, RuntimeError, np.linalg.LinAlgError) as error:
                print(f"Zone {zone_id} failed: {error}")

        if not predictions:
            raise RuntimeError("No predictions generated.")

        con.execute(
            """
            CREATE OR REPLACE TABLE statsmodels_predictions (
                pickup_hour TIMESTAMP,
                zone_id INTEGER,
                actual_demand BIGINT,
                predicted_demand DOUBLE
            )
            """
        )

        con.executemany(
            "INSERT INTO statsmodels_predictions VALUES (?, ?, ?, ?)",
            predictions,
        )

        metrics = con.execute(
            """
            SELECT
                COUNT(*),
                AVG(ABS(actual_demand - predicted_demand)),
                SQRT(AVG(POWER(actual_demand - predicted_demand, 2))),
                100.0 * SUM(ABS(actual_demand - predicted_demand))
                    / NULLIF(SUM(actual_demand), 0)
            FROM statsmodels_predictions
            """
        ).fetchone()

        print("\nSTATSMODELS FORECAST RESULTS")
        print("----------------------------")
        print(f"Predictions : {metrics[0]:,}")
        print(f"MAE         : {metrics[1]:.2f}")
        print(f"RMSE        : {metrics[2]:.2f}")
        print(f"WAPE        : {metrics[3]:.2f}%")

    finally:
        con.close()


if __name__ == "__main__":
    run_statsmodels()
