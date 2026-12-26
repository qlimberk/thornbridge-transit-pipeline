"""Forecasting models and rolling-origin evaluation for FleetSense Phase 2."""

from __future__ import annotations

from pathlib import Path

import lightgbm as lgb
import polars as pl
from sklearn.metrics import mean_absolute_error, mean_squared_error
from statsmodels.tsa.statespace.sarimax import SARIMAX

PROJECT_ROOT = Path(__file__).resolve().parents[1]
FEATURES_PATH = PROJECT_ROOT / "data" / "processed" / "fleetsense_features_2024.parquet"

FEATURE_COLUMNS = [
    "zone_id",
    "lag_168",
    "hour_of_day",
    "day_of_week",
    "month",
    "is_weekend",
    "is_us_public_holiday",
]

TARGET_COLUMN = "demand"

SARIMAX_ORDER = (1, 0, 0)
FORECAST_HORIZON = 168
EXPECTED_ZONES = 263

FOLDS = {
    "Fold 1": (2024, 10, 1),
    "Fold 2": (2024, 11, 1),
    "Fold 3": (2024, 12, 1),
}


def load_features() -> pl.DataFrame:
    """Load the engineered hourly demand features."""

    if not FEATURES_PATH.exists():
        raise FileNotFoundError(f"Feature dataset not found: {FEATURES_PATH}")

    return pl.read_parquet(FEATURES_PATH).sort(["zone_id", "hour"])


def prepare_fold(
    df: pl.DataFrame,
    test_start: tuple[int, int, int],
) -> tuple[pl.DataFrame, pl.DataFrame]:
    """Create a chronological seven-day train/test fold."""

    start = pl.datetime(*test_start)
    end = start + pl.duration(days=7)

    train = df.filter(pl.col("hour") < start)

    test = df.filter((pl.col("hour") >= start) & (pl.col("hour") < end))

    if train.is_empty() or test.is_empty():
        raise ValueError("Training or testing data is empty.")

    expected_test_rows = EXPECTED_ZONES * FORECAST_HORIZON

    if test.height != expected_test_rows:
        raise ValueError(f"Unexpected test size: {test.height}. Expected: {expected_test_rows}.")

    if test["lag_168"].null_count() != 0:
        raise ValueError("Testing data contains missing lag_168 values.")

    return train, test


def seasonal_naive_predictions(
    test: pl.DataFrame,
) -> list[float]:
    """Use demand from the same hour in the previous week."""

    return test["lag_168"].cast(pl.Float64).to_list()


def train_lightgbm(
    train: pl.DataFrame,
) -> lgb.LGBMRegressor:
    """Train a LightGBM regression model."""

    model = lgb.LGBMRegressor(
        objective="regression",
        n_estimators=300,
        learning_rate=0.05,
        num_leaves=31,
        random_state=42,
        n_jobs=-1,
        verbosity=-1,
    )

    model.fit(
        train.select(FEATURE_COLUMNS).to_pandas(),
        train[TARGET_COLUMN].to_numpy(),
    )

    return model


def train_sarimax(train_values):
    """Train a statsmodels SARIMAX time-series model."""

    model = SARIMAX(
        train_values,
        order=SARIMAX_ORDER,
        trend="c",
        enforce_stationarity=False,
        enforce_invertibility=False,
    )

    return model.fit(
        disp=False,
        maxiter=50,
    )


def sarimax_predictions(
    train: pl.DataFrame,
    test: pl.DataFrame,
) -> list[float]:
    """Generate SARIMAX forecasts for every zone."""

    test_groups = {
        int(key[0]): group.sort("hour")
        for key, group in test.group_by(
            "zone_id",
            maintain_order=True,
        )
    }

    predictions = []

    zone_groups = train.group_by(
        "zone_id",
        maintain_order=True,
    )

    total_zones = train["zone_id"].n_unique()

    if total_zones != EXPECTED_ZONES:
        raise ValueError(f"Unexpected training zone count: {total_zones}")

    print(f"\nTraining SARIMAX for {total_zones} zones...")

    for count, (key, zone_train) in enumerate(
        zone_groups,
        start=1,
    ):
        zone_id = int(key[0])

        zone_train = zone_train.sort("hour")

        if zone_id not in test_groups:
            raise ValueError(f"Zone {zone_id} is missing from testing data.")

        zone_test = test_groups[zone_id]

        train_values = zone_train[TARGET_COLUMN].cast(pl.Float64).to_numpy()

        if zone_test.height != FORECAST_HORIZON:
            raise ValueError(f"Zone {zone_id} has an unexpected test size: {zone_test.height}")

        fitted_model = train_sarimax(train_values)

        zone_predictions = fitted_model.forecast(steps=FORECAST_HORIZON)

        if len(zone_predictions) != FORECAST_HORIZON:
            raise ValueError(f"Zone {zone_id} produced an incorrect forecast length.")

        predictions.extend(zone_predictions.tolist())

        if count % 25 == 0 or count == total_zones:
            print(f"Processed {count}/{total_zones} zones")

    if len(predictions) != test.height:
        raise ValueError("SARIMAX prediction count does not match test rows.")

    return predictions


def calculate_metrics(
    actual: list[float],
    predicted: list[float],
) -> dict[str, float]:
    """Calculate MAE and RMSE."""

    if len(actual) != len(predicted):
        raise ValueError("Actual and predicted values have different lengths.")

    return {
        "MAE": float(mean_absolute_error(actual, predicted)),
        "RMSE": float(mean_squared_error(actual, predicted) ** 0.5),
    }


def run_fold(
    df: pl.DataFrame,
    fold_name: str,
    test_start: tuple[int, int, int],
) -> dict[str, dict[str, float]]:
    """Train and evaluate all forecasting models for one fold."""

    print(f"\n{'=' * 55}")
    print(f"STARTING {fold_name.upper()}")
    print(f"{'=' * 55}")

    train, test = prepare_fold(
        df,
        test_start,
    )

    lightgbm_train = train.filter(pl.col("lag_168").is_not_null())

    print(f"Training rows: {lightgbm_train.height:,}")
    print(f"Testing rows: {test.height:,}")

    actual = test[TARGET_COLUMN].cast(pl.Float64).to_list()

    # Seasonal-Naive baseline

    baseline_predictions = seasonal_naive_predictions(test)

    baseline_metrics = calculate_metrics(
        actual,
        baseline_predictions,
    )

    print("\nSeasonal-Naive Baseline:")
    print(baseline_metrics)

    # LightGBM

    print("\nTraining LightGBM...")

    model = train_lightgbm(lightgbm_train)

    lightgbm_predictions = model.predict(test.select(FEATURE_COLUMNS).to_pandas())

    if len(lightgbm_predictions) != test.height:
        raise ValueError("LightGBM prediction count does not match test rows.")

    lightgbm_metrics = calculate_metrics(
        actual,
        lightgbm_predictions.tolist(),
    )

    print("\nLightGBM:")
    print(lightgbm_metrics)

    # Statsmodels SARIMAX

    sarimax_prediction_values = sarimax_predictions(
        train,
        test,
    )

    sarimax_metrics = calculate_metrics(
        actual,
        sarimax_prediction_values,
    )

    print("\nStatsmodels SARIMAX:")
    print(sarimax_metrics)

    results = {
        "Seasonal-Naive": baseline_metrics,
        "LightGBM": lightgbm_metrics,
        "Statsmodels SARIMAX": sarimax_metrics,
    }

    # Fold comparison

    print(f"\n========== {fold_name.upper()} MODEL COMPARISON ==========")

    print(f"{'Model':<25}{'MAE':>12}{'RMSE':>12}")

    print("-" * 49)

    for name, metrics in results.items():
        print(f"{name:<25}{metrics['MAE']:>12.4f}{metrics['RMSE']:>12.4f}")

    print(f"\n{fold_name} evaluation completed.")

    return results


def print_final_comparison(
    all_results: dict[
        str,
        dict[str, dict[str, float]],
    ],
) -> None:
    """Print the comparison across all rolling-origin folds."""

    print("\n\n" + "=" * 75)
    print("FINAL ROLLING-ORIGIN MODEL COMPARISON")
    print("=" * 75)

    for fold_name, results in all_results.items():
        print(f"\n{fold_name}")

        print(f"{'Model':<25}{'MAE':>12}{'RMSE':>12}")

        print("-" * 49)

        for name, metrics in results.items():
            print(f"{name:<25}{metrics['MAE']:>12.4f}{metrics['RMSE']:>12.4f}")

    print("\n" + "=" * 75)

    print("AVERAGE METRICS ACROSS THREE FOLDS")

    print("=" * 75)

    model_names = [
        "Seasonal-Naive",
        "LightGBM",
        "Statsmodels SARIMAX",
    ]

    print(f"{'Model':<25}{'Average MAE':>15}{'Average RMSE':>17}")

    print("-" * 57)

    for model_name in model_names:
        average_mae = sum(results[model_name]["MAE"] for results in all_results.values()) / len(
            all_results
        )

        average_rmse = sum(results[model_name]["RMSE"] for results in all_results.values()) / len(
            all_results
        )

        print(f"{model_name:<25}{average_mae:>15.4f}{average_rmse:>17.4f}")


def run_all_folds() -> None:
    """Run all three rolling-origin evaluation folds."""

    df = load_features()

    all_results = {}

    for fold_name, test_start in FOLDS.items():
        results = run_fold(
            df,
            fold_name,
            test_start,
        )

        all_results[fold_name] = results

    print_final_comparison(all_results)

    print("\nAll rolling-origin evaluations completed.")


if __name__ == "__main__":
    run_all_folds()
