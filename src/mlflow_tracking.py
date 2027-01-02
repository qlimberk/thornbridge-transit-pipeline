
from pathlib import Path

import duckdb
import lightgbm as lgb
import mlflow
import mlflow.lightgbm
import numpy as np
import pandas as pd
from sklearn.metrics import mean_absolute_error, mean_squared_error

DB_PATH = Path("data/fleetsense.duckdb")
TEST_START = "2024-11-01"
TEST_END = "2025-01-01"
RANDOM_SEED = 42

DATA_VERSION = "forecasting_data_2024_v1"


def create_features(df):
    df = df.sort_values(["zone_id", "pickup_hour"]).copy()

    df["hour"] = df["pickup_hour"].dt.hour
    df["day_of_week"] = df["pickup_hour"].dt.day_of_week
    df["day_of_month"] = df["pickup_hour"].dt.day
    df["month"] = df["pickup_hour"].dt.month
    df["is_weekend"] = (df["day_of_week"] >= 5).astype(int)

    grouped = df.groupby("zone_id")["trip_count"]

    for lag in [1, 24, 168]:
        df[f"lag_{lag}"] = grouped.shift(lag)

    for window in [24, 168]:
        df[f"rolling_mean_{window}"] = (
            df.groupby("zone_id")["trip_count"]
            .transform(lambda x, w=window: x.shift(1).rolling(w).mean())
        )

    return df


def main():
    con = duckdb.connect(str(DB_PATH), read_only=True)

    try:
        df = con.execute("""
            SELECT pickup_hour, zone_id, trip_count
            FROM forecasting_data
            ORDER BY zone_id, pickup_hour
        """).df()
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

    params = {
        "n_estimators": 300,
        "learning_rate": 0.05,
        "num_leaves": 31,
        "random_state": RANDOM_SEED,
        "verbosity": -1,
        "n_jobs": -1,
    }

    model = lgb.LGBMRegressor(**params)
    model.fit(X_train, y_train)

    predictions = np.maximum(model.predict(X_test), 0)

    mae = mean_absolute_error(y_test, predictions)
    rmse = np.sqrt(mean_squared_error(y_test, predictions))
    wape = (
        100 * np.abs(y_test.to_numpy() - predictions).sum()
        / y_test.sum()
    )

    mlflow.set_tracking_uri("sqlite:///mlflow.db")
    mlflow.set_experiment("FleetSense-Demand-Forecasting")

    with mlflow.start_run(run_name="LightGBM-Forecast") as run:

        # Log model parameters
        mlflow.log_params(params)

        # Log dataset information
        mlflow.log_param("data_version", DATA_VERSION)
        mlflow.log_param("train_start", str(train["pickup_hour"].min()))
        mlflow.log_param("train_end", TEST_START)
        mlflow.log_param("test_start", TEST_START)
        mlflow.log_param("test_end", TEST_END)
        mlflow.log_param("training_rows", len(train))
        mlflow.log_param("test_rows", len(test))
        mlflow.log_param("zone_count", df["zone_id"].nunique())
        mlflow.log_param("random_seed", RANDOM_SEED)

        # Log evaluation metrics
        mlflow.log_metrics({
            "mae": float(mae),
            "rmse": float(rmse),
            "wape_percent": float(wape),
        })

        # Log trained model artifact
        mlflow.lightgbm.log_model(
            lgb_model=model,
            name="lightgbm-demand-forecast",
            input_example=X_train.head(5),
        )

        # Log prediction artifact
        artifact_dir = Path("reports/mlflow")
        artifact_dir.mkdir(parents=True, exist_ok=True)

        prediction_file = artifact_dir / "lightgbm_predictions.csv"

        output = test[
            ["pickup_hour", "zone_id", "trip_count"]
        ].copy()

        output["predicted_demand"] = predictions
        output.to_csv(prediction_file, index=False)

        mlflow.log_artifact(str(prediction_file))

        print("\nMLFLOW RUN COMPLETED")
        print("--------------------")
        print(f"Run ID : {run.info.run_id}")
        print(f"MAE    : {mae:.2f}")
        print(f"RMSE   : {rmse:.2f}")
        print(f"WAPE   : {wape:.2f}%")
        print("Model artifact logged successfully.")


if __name__ == "__main__":
    main()
