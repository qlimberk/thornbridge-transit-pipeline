import math
from datetime import datetime, timedelta

import polars as pl
import pytest

from src.features import (
    add_calendar_features,
    add_lag_features,
    add_rolling_features,
    add_zone_metadata,
    build_feature_matrix,
)


def _make_hourly_series(hours: int, start: datetime = datetime(2025, 1, 1, 0, 0)) -> pl.DataFrame:
    return pl.DataFrame({
        "zone_id": [161] * hours,
        "pickup_hour": [start + timedelta(hours=i) for i in range(hours)],
        "trip_count": [float((i + 1) * 10) for i in range(hours)],
    })


def test_add_lag_features_three_hours_uses_only_earlier_hours():
    df = _make_hourly_series(hours=3)
    res = add_lag_features(df, lags=(1, 2))
    assert res["lag_1h"].to_list() == [None, 10.0, 20.0]
    assert res["lag_2h"].to_list() == [None, None, 10.0]


def test_add_rolling_features_excludes_target_and_future_hours():
    start = datetime(2025, 1, 1, 10, 0)
    df = pl.DataFrame({
        "zone_id": [161] * 5,
        "pickup_hour": [start + timedelta(days=7 * w) for w in range(5)],
        "trip_count": [100.0, 200.0, 300.0, 400.0, 9999.0],
    })
    res = add_rolling_features(df)
    assert res["rolling_mean_4w_same_hour"][4] == pytest.approx(250.0)
    assert res["rolling_std_4w_same_hour"][4] == pytest.approx(129.09944487)


def test_add_calendar_features_deterministic_and_holidays():
    df = pl.DataFrame({
        "zone_id": [161, 161],
        "pickup_hour": [datetime(2025, 1, 1, 0, 0), datetime(2025, 1, 4, 12, 0)],
        "trip_count": [50.0, 80.0],
    })
    res = add_calendar_features(df)
    assert res["is_us_federal_holiday"].to_list() == [True, False]
    assert res["is_weekend"].to_list() == [False, True]
    assert res["sin_hour"][0] == pytest.approx(0.0)
    assert res["cos_hour"][0] == pytest.approx(1.0)
    assert res["sin_hour"][1] == pytest.approx(math.sin(math.pi), abs=1e-9)
    assert res["cos_hour"][1] == pytest.approx(-1.0)


def test_add_zone_metadata_joins_dim_zones():
    df = _make_hourly_series(hours=2)
    dim_zones = pl.DataFrame({
        "LocationID": [161],
        "Borough": ["Manhattan"],
        "Zone": ["Midtown Center"],
        "service_zone": ["Yellow Zone"],
    })
    res = add_zone_metadata(df, dim_zones)
    assert res["borough"].to_list() == ["Manhattan", "Manhattan"]
    assert res["service_zone"].to_list() == ["Yellow Zone", "Yellow Zone"]


def test_build_feature_matrix_end_to_end():
    df = _make_hourly_series(hours=700)
    dim_zones = pl.DataFrame({
        "LocationID": [161],
        "Borough": ["Manhattan"],
        "Zone": ["Midtown Center"],
        "service_zone": ["Yellow Zone"],
    })
    res = build_feature_matrix(df, dim_zones)
    expected_cols = {
        "lag_168h",
        "lag_336h",
        "lag_504h",
        "lag_672h",
        "rolling_mean_4w_same_hour",
        "rolling_std_4w_same_hour",
        "rolling_mean_7d_zone",
        "hour_of_day",
        "day_of_week",
        "month",
        "is_weekend",
        "is_us_federal_holiday",
        "sin_hour",
        "cos_hour",
        "sin_dow",
        "cos_dow",
        "borough",
        "service_zone",
    }
    assert expected_cols.issubset(set(res.columns))


def _assert_no_future_leakage(feature_fn, base_df: pl.DataFrame, cutoff_idx: int = 350) -> None:
    perturbed_df = base_df.with_row_index("_idx").with_columns(
        pl.when(pl.col("_idx") > cutoff_idx)
        .then(pl.lit(999999.0))
        .otherwise(pl.col("trip_count"))
        .alias("trip_count")
    ).drop("_idx")

    clean_out = feature_fn(base_df)[: cutoff_idx + 1]
    perturbed_out = feature_fn(perturbed_df)[: cutoff_idx + 1]

    feature_cols = [c for c in clean_out.columns if c not in {"zone_id", "pickup_hour", "trip_count"}]
    for col in feature_cols:
        assert clean_out[col].to_list() == perturbed_out[col].to_list(), (
            f"Temporal leakage detected in feature {col!r} at or before cutoff_idx={cutoff_idx}"
        )


def test_leakage_guard_passes_for_causal_features_and_fails_for_future_peek():
    base_df = _make_hourly_series(hours=700)
    _assert_no_future_leakage(add_lag_features, base_df)
    _assert_no_future_leakage(add_rolling_features, base_df)
    _assert_no_future_leakage(add_calendar_features, base_df)

    def leaky_future_feature(df: pl.DataFrame) -> pl.DataFrame:
        return df.with_columns(pl.col("trip_count").shift(-1).over("zone_id").alias("leaky_next_hour"))

    with pytest.raises(AssertionError, match="Temporal leakage detected"):
        _assert_no_future_leakage(leaky_future_feature, base_df)
