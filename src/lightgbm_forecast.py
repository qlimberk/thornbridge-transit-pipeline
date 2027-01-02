
from pathlib import Path

import duckdb
import lightgbm as lgb
import numpy as np
import pandas as pd
from sklearn.metrics import mean_absolute_error, mean_squared_error

DB_PATH = Path("data/fleetsense.duckdb")

TEST_START = "2024-11-01"
TEST_END = "2025-01-01"

RANDOM_SEED = 42


def create_features(df):
    df = df.sort_values(["zone_id", "pickup_hour"]).copy()

    df["hour"] = df["pickup_hour"].dt.hour
    df["day_of_week"] = df["pickup_hour"].dt.dayofweek
    df["day_of_month"] = df["pickup_hour"].dt.day
    df["month"] = df["pickup_hour"].dt.month
    df["is_weekend"] = (df["day_of_week"] >= 5).astype(int)

    # Historical demand features
    grouped = df.groupby("zone_id")["trip_count"]

    for lag in [1, 24, 168]:
        df[f"lag_{lag}"] = grouped.shift(lag)

    for window in [24, 168]:
        df[f"rolling_mean_{window}"] = (
            df.groupby("zone_id")["trip_count"]
            .transform(
               lambda x, w=window: x.shift(1).rolling(w).mean()
            )
        )

    return df


def run_lightgbm():
    con = duckdb.connect(str(DB_PATH), read_only=True)

    try:
        df = con.execute(
            """
            SELECT pickup_hour, zone_id, trip_count
            FROM forecasting_data
            ORDER BY zone_id, pickup_hour
            """
        ).df()
    finally:
        con.close()

    df["pickup_hour"] = pd.to_datetime(df["pickup_hour"])
    df = create_features(df)

    feature_columns = [
        "zone_id",
        "hour",
        "day_of_week",
        "day_of_month",
        "month",
        "is_weekend",
        "lag_1",
        "lag_24",
        "lag_168",
        "rolling_mean_24",
        "rolling_mean_168",
    ]

    df = df.dropna(subset=feature_columns).copy()

    train = df[df["pickup_hour"] < TEST_START]
    test = df[
        (df["pickup_hour"] >= TEST_START)
        & (df["pickup_hour"] < TEST_END)
    ].copy()

    X_train = train[feature_columns]
    y_train = train["trip_count"]

    X_test = test[feature_columns]
    y_test = test["trip_count"]

    model = lgb.LGBMRegressor(
        n_estimators=300,
        learning_rate=0.05,
        num_leaves=31,
        random_state=RANDOM_SEED,
        verbosity=-1,
        n_jobs=-1,
    )

    model.fit(X_train, y_train)

    predictions = np.maximum(model.predict(X_test), 0)

    mae = mean_absolute_error(y_test, predictions)
    rmse = np.sqrt(mean_squared_error(y_test, predictions))
    wape = (
        100 * np.abs(y_test.to_numpy() - predictions).sum()
        / y_test.sum()
    )

    results = test[
        ["pickup_hour", "zone_id", "trip_count"]
    ].copy()

    results["predicted_demand"] = predictions

    con = duckdb.connect(str(DB_PATH))

    try:
        con.register("results_df", results)

        con.execute(
            """
            CREATE OR REPLACE TABLE lightgbm_predictions AS
            SELECT
                pickup_hour,
                zone_id,
                trip_count AS actual_demand,
                predicted_demand
            FROM results_df
            """
        )
    finally:
        con.close()

    print("\nLIGHTGBM FORECAST RESULTS")
    print("-------------------------")
    print(f"Predictions : {len(predictions):,}")
    print(f"MAE         : {mae:.2f}")
    print(f"RMSE        : {rmse:.2f}")
    print(f"WAPE        : {wape:.2f}%")


if __name__ == "__main__":
    run_lightgbm()
