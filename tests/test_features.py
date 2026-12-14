"""Unit tests for FleetSense feature engineering."""

from datetime import datetime, timedelta

import polars as pl

from src import features
from src.features import (
    add_calendar_features,
    add_holiday_features,
    add_lag_features,
    add_rolling_features,
    build_hourly_demand,
)


def create_sample_data() -> pl.DataFrame:
    """Create sample hourly demand for two independent zones."""

    start = datetime(2024, 1, 1)

    zone_1_hours = [start + timedelta(hours=i) for i in range(170)]
    zone_2_hours = [start + timedelta(hours=i) for i in range(2)]

    return pl.DataFrame(
        {
            "zone_id": [1] * 170 + [2] * 2,
            "hour": zone_1_hours + zone_2_hours,
            "demand": list(range(170)) + [10, 20],
        }
    )


def test_lag_features():
    """Check lag values and zone separation."""

    df = add_lag_features(create_sample_data())

    assert df["lag_1"][1] == 0
    assert df["lag_24"][24] == 0
    assert df["lag_168"][168] == 0

    # The first row of zone 2 must not use zone 1's demand.
    assert df.filter(pl.col("zone_id") == 2)["lag_1"][0] is None


def test_rolling_features():
    """Check rolling averages use only previous hours."""

    df = add_rolling_features(create_sample_data())

    assert df["rolling_mean_24"][23] is None
    assert df["rolling_mean_24"][24] == 11.5
    assert df["rolling_mean_168"][168] == 83.5


def test_calendar_features():
    """Check hour, weekday, month and weekend features."""

    df = add_calendar_features(create_sample_data())

    assert df["hour_of_day"][0] == 0
    assert df["day_of_week"][0] == 0
    assert df["month"][0] == 1
    assert df["is_weekend"][0] is False

    # 6 January 2024 was a Saturday.
    assert df["is_weekend"][120] is True


def test_holiday_features():
    """Check United States public holiday flags."""

    df = add_holiday_features(create_sample_data())

    # 1 January 2024 was New Year's Day.
    assert df["is_us_public_holiday"][0] is True

    # 2 January 2024 was not a public holiday.
    assert df["is_us_public_holiday"][24] is False


def test_build_hourly_demand(tmp_path, monkeypatch):
    """Check hourly demand aggregation and zero-demand hours."""

    sample_data = pl.DataFrame(
        {
            "tpep_pickup_datetime": [
                datetime(2024, 1, 1, 0, 15),
                datetime(2024, 1, 1, 0, 30),
                datetime(2024, 1, 1, 1, 5),
            ],
            "PULocationID": [1, 1, 2],
        }
    )

    sample_file = tmp_path / "yellow_tripdata_2024-01.parquet"
    sample_data.write_parquet(sample_file)

    monkeypatch.setattr(features, "RAW_DATA_PATH", tmp_path)

    df = build_hourly_demand()

    # 2024 is a leap year: 366 days * 24 hours.
    assert df.height == 2 * 366 * 24

    # Zone 1 has two trips during the first hour.
    zone_1_first_hour = df.filter(
        (pl.col("zone_id") == 1)
        & (pl.col("hour") == datetime(2024, 1, 1, 0))
    )
    assert zone_1_first_hour["demand"][0] == 2

    # Zone 1 has no trips during the second hour.
    zone_1_second_hour = df.filter(
        (pl.col("zone_id") == 1)
        & (pl.col("hour") == datetime(2024, 1, 1, 1))
    )
    assert zone_1_second_hour["demand"][0] == 0

    # Zone 2 has one trip during the second hour.
    zone_2_second_hour = df.filter(
        (pl.col("zone_id") == 2)
        & (pl.col("hour") == datetime(2024, 1, 1, 1))
    )
    assert zone_2_second_hour["demand"][0] == 1
def test_build_features(monkeypatch):
    """Check that the complete feature pipeline creates all feature columns."""

    monkeypatch.setattr(
        features,
        "build_hourly_demand",
        create_sample_data,
    )

    df = features.build_features()

    expected_columns = [
        "zone_id",
        "hour",
        "demand",
        "lag_1",
        "lag_24",
        "lag_168",
        "rolling_mean_24",
        "rolling_mean_168",
        "hour_of_day",
        "day_of_week",
        "month",
        "is_weekend",
        "is_us_public_holiday",
    ]

    for column in expected_columns:
        assert column in df.columns

    assert df.height == 172
def test_save_features(tmp_path, monkeypatch):
    """Check that features are saved as a Parquet file."""

    monkeypatch.setattr(features, "OUTPUT_PATH", tmp_path)

    df = create_sample_data()
    output_file = features.save_features(df)

    assert output_file.exists()
    assert output_file.name == "fleetsense_features_2024.parquet"

    saved_df = pl.read_parquet(output_file)

    assert saved_df.equals(df)