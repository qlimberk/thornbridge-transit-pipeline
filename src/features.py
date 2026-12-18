import math

import polars as pl

US_FEDERAL_HOLIDAYS_2025 = {
    "2025-01-01",
    "2025-01-20",
    "2025-02-17",
    "2025-05-26",
    "2025-06-19",
    "2025-07-04",
    "2025-09-01",
    "2025-10-13",
    "2025-11-11",
    "2025-11-27",
    "2025-12-25",
}


def add_lag_features(df: pl.DataFrame, lags: tuple[int, ...] = (168, 336, 504, 672)) -> pl.DataFrame:
    """Add strictly backward-looking hourly lags per zone (default: 1w, 2w, 3w, 4w)."""
    df = df.sort(["zone_id", "pickup_hour"])
    exprs = [
        pl.col("trip_count").shift(lag).over("zone_id").alias(f"lag_{lag}h")
        for lag in lags
    ]
    return df.with_columns(exprs)


def add_rolling_features(df: pl.DataFrame) -> pl.DataFrame:
    """Add leakage-free rolling historical stats anchored at or before t - 168h."""
    df = df.sort(["zone_id", "pickup_hour"])
    df = df.with_columns(
        pl.col("pickup_hour").dt.weekday().alias("_dow"),
        pl.col("pickup_hour").dt.hour().alias("_hour"),
    )

    same_slot_shifted = pl.col("trip_count").shift(1).over(["zone_id", "_dow", "_hour"])
    df = df.with_columns(
        same_slot_shifted.rolling_mean(window_size=4, min_samples=1)
        .over(["zone_id", "_dow", "_hour"])
        .alias("rolling_mean_4w_same_hour"),
        same_slot_shifted.rolling_std(window_size=4, min_samples=2)
        .over(["zone_id", "_dow", "_hour"])
        .alias("rolling_std_4w_same_hour"),
        pl.col("trip_count")
        .shift(168)
        .rolling_mean(window_size=168, min_samples=1)
        .over("zone_id")
        .alias("rolling_mean_7d_zone"),
    )
    return df.drop(["_dow", "_hour"])


def add_calendar_features(df: pl.DataFrame) -> pl.DataFrame:
    """Add deterministic calendar & cyclical features known for any target timestamp t."""
    two_pi = 2.0 * math.pi
    return df.with_columns(
        pl.col("pickup_hour").dt.hour().alias("hour_of_day"),
        pl.col("pickup_hour").dt.weekday().alias("day_of_week"),
        pl.col("pickup_hour").dt.month().alias("month"),
        (pl.col("pickup_hour").dt.weekday() >= 6).alias("is_weekend"),
        pl.col("pickup_hour")
        .dt.strftime("%Y-%m-%d")
        .is_in(US_FEDERAL_HOLIDAYS_2025)
        .alias("is_us_federal_holiday"),
        (pl.col("pickup_hour").dt.hour() * (two_pi / 24.0)).sin().alias("sin_hour"),
        (pl.col("pickup_hour").dt.hour() * (two_pi / 24.0)).cos().alias("cos_hour"),
        ((pl.col("pickup_hour").dt.weekday() - 1) * (two_pi / 7.0)).sin().alias("sin_dow"),
        ((pl.col("pickup_hour").dt.weekday() - 1) * (two_pi / 7.0)).cos().alias("cos_dow"),
    )


def add_zone_metadata(df: pl.DataFrame, dim_zones: pl.DataFrame) -> pl.DataFrame:
    """Join static spatial metadata from dim_zones."""
    zones = dim_zones.select([
        pl.col("LocationID").alias("zone_id"),
        pl.col("Borough").alias("borough"),
        pl.col("service_zone"),
    ])
    return df.join(zones, on="zone_id", how="left")


def build_feature_matrix(
    hourly_df: pl.DataFrame,
    dim_zones: pl.DataFrame,
    lags: tuple[int, ...] = (168, 336, 504, 672),
) -> pl.DataFrame:
    """End-to-end leakage-free feature engineering pipeline for M2.1."""
    out = add_lag_features(hourly_df, lags=lags)
    out = add_rolling_features(out)
    out = add_calendar_features(out)
    out = add_zone_metadata(out, dim_zones)
    return out
