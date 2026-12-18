"""Feature engineering pipeline for FleetSense Phase 2."""

from __future__ import annotations

from pathlib import Path

import duckdb
import holidays
import polars as pl

PROJECT_ROOT = Path(__file__).resolve().parents[1]

RAW_DATA_PATH = PROJECT_ROOT / "data" / "raw"
OUTPUT_PATH = PROJECT_ROOT / "data" / "processed"

START_DATE = "2024-01-01 00:00:00"
END_DATE = "2025-01-01 00:00:00"


def build_hourly_demand() -> pl.DataFrame:
    """Build a complete hourly demand grid for every observed pickup zone."""

    parquet_files = list(
        RAW_DATA_PATH.glob("yellow_tripdata_2024-*.parquet")
    )

    if not parquet_files:
        raise FileNotFoundError(
            "2024 Yellow Taxi Parquet files were not found."
        )

    parquet_pattern = (
        RAW_DATA_PATH / "yellow_tripdata_2024-*.parquet"
    ).as_posix()

    query = f"""
        WITH zones AS (
            SELECT DISTINCT
                PULocationID AS zone_id
            FROM read_parquet('{parquet_pattern}')
            WHERE tpep_pickup_datetime >= TIMESTAMP '{START_DATE}'
              AND tpep_pickup_datetime < TIMESTAMP '{END_DATE}'
              AND PULocationID IS NOT NULL
        ),

        hours AS (
            SELECT generate_series AS hour
            FROM generate_series(
                TIMESTAMP '{START_DATE}',
                TIMESTAMP '2024-12-31 23:00:00',
                INTERVAL '1 hour'
            )
        ),

        demand AS (
            SELECT
                date_trunc('hour', tpep_pickup_datetime) AS hour,
                PULocationID AS zone_id,
                COUNT(*) AS demand
            FROM read_parquet('{parquet_pattern}')
            WHERE tpep_pickup_datetime >= TIMESTAMP '{START_DATE}'
              AND tpep_pickup_datetime < TIMESTAMP '{END_DATE}'
              AND PULocationID IS NOT NULL
            GROUP BY
                date_trunc('hour', tpep_pickup_datetime),
                PULocationID
        )

        SELECT
            z.zone_id,
            h.hour,
            COALESCE(d.demand, 0) AS demand
        FROM zones AS z
        CROSS JOIN hours AS h
        LEFT JOIN demand AS d
            ON z.zone_id = d.zone_id
            AND h.hour = d.hour
        ORDER BY
            z.zone_id,
            h.hour
    """

    with duckdb.connect() as connection:
        arrow_table = connection.sql(query).to_arrow_table()

    return pl.from_arrow(arrow_table)


def add_lag_features(df: pl.DataFrame) -> pl.DataFrame:
    """Add historical demand features separately for each zone."""

    df = df.sort(["zone_id", "hour"])

    return df.with_columns(
        pl.col("demand").shift(1).over("zone_id").alias("lag_1"),
        pl.col("demand").shift(24).over("zone_id").alias("lag_24"),
        pl.col("demand").shift(168).over("zone_id").alias("lag_168"),
    )


def add_rolling_features(df: pl.DataFrame) -> pl.DataFrame:
    """Add rolling averages using only previous hours."""

    df = df.sort(["zone_id", "hour"])

    return df.with_columns(
        pl.col("demand")
        .shift(1)
        .rolling_mean(window_size=24, min_samples=24)
        .over("zone_id")
        .alias("rolling_mean_24"),

        pl.col("demand")
        .shift(1)
        .rolling_mean(window_size=168, min_samples=168)
        .over("zone_id")
        .alias("rolling_mean_168"),
    )


def add_calendar_features(df: pl.DataFrame) -> pl.DataFrame:
    """Add hour, weekday, month and weekend features."""

    return df.with_columns(
        pl.col("hour").dt.hour().alias("hour_of_day"),
        (pl.col("hour").dt.weekday() - 1).alias("day_of_week"),
        pl.col("hour").dt.month().alias("month"),
        (pl.col("hour").dt.weekday() > 5).alias("is_weekend"),
    )


def add_holiday_features(df: pl.DataFrame) -> pl.DataFrame:
    """Add United States federal public holiday flags."""

    us_holidays = holidays.US(years=[2024])
    holiday_dates = list(us_holidays.keys())

    return df.with_columns(
        pl.col("hour")
        .dt.date()
        .is_in(holiday_dates)
        .alias("is_us_public_holiday")
    )


def build_features() -> pl.DataFrame:
    """Build the complete FleetSense feature table."""

    df = build_hourly_demand()
    df = add_lag_features(df)
    df = add_rolling_features(df)
    df = add_calendar_features(df)
    df = add_holiday_features(df)

    return df


def save_features(df: pl.DataFrame) -> Path:
    """Save the feature table as a Parquet file."""

    OUTPUT_PATH.mkdir(parents=True, exist_ok=True)

    output_file = OUTPUT_PATH / "fleetsense_features_2024.parquet"

    df.write_parquet(output_file)

    return output_file


if __name__ == "__main__":
    features_df = build_features()
    output_file = save_features(features_df)

    print(f"Feature table created: {output_file}")
    print(f"Total rows: {features_df.height:,}")
    print(f"Total columns: {features_df.width}")