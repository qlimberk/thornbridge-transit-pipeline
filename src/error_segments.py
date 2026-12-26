from pathlib import Path

import duckdb
import polars as pl

from src.features import build_feature_matrix

DB_PATH = Path("data/fleetsense.duckdb")
BASELINE_NAME = "seasonal_naive"


def load_or_generate_hourly_data() -> tuple[pl.DataFrame, pl.DataFrame]:
    if DB_PATH.exists():
        con = duckdb.connect(str(DB_PATH), read_only=True)
        hourly = pl.from_arrow(
            con.execute(
                "SELECT zone_id, pickup_hour, trip_count FROM agg_hourly_zone_demand"
            ).to_arrow_table()
        )
        zones = pl.from_arrow(
            con.execute(
                "SELECT LocationID, Borough, Zone, service_zone FROM dim_zones"
            ).to_arrow_table()
        )
        con.close()
        return hourly, zones

    # Fallback: synthetic 10-week series so the script runs end-to-end without local DuckDB
    import math
    from datetime import datetime, timedelta

    start = datetime(2025, 1, 1, 0, 0)
    hours = 24 * 70  # 10 weeks
    zone_ids = [161, 132, 237, 79]
    rows = []
    for zid in zone_ids:
        base = {161: 120, 132: 95, 237: 80, 79: 60}[zid]
        for h in range(hours):
            ts = start + timedelta(hours=h)
            hod = ts.hour
            dow = ts.weekday()
            # Realistic demand curve with slight noise
            demand = max(
                1.0,
                base
                * (0.6 + 0.4 * math.sin((hod - 6) * math.pi / 12))
                * (1.15 if dow < 5 else 0.9)
                + ((h * 7 + zid) % 13) - 6,
            )
            rows.append({"zone_id": zid, "pickup_hour": ts, "trip_count": float(round(demand, 1))})

    zones = pl.DataFrame({
        "LocationID": [161, 132, 237, 79],
        "Borough": ["Manhattan", "Queens", "Manhattan", "Manhattan"],
        "Zone": ["Midtown Center", "JFK Airport", "Upper East Side South", "East Village"],
        "service_zone": ["Yellow Zone", "Airports", "Yellow Zone", "Yellow Zone"],
    })
    return pl.DataFrame(rows), zones


def run_segmented_eval() -> None:
    hourly, zones = load_or_generate_hourly_data()
    feats = build_feature_matrix(hourly, zones).drop_nulls(subset=["lag_168h", "rolling_mean_4w_same_hour"])

    # Create fold predictions for seasonal_naive vs. rolling_mean_4w baseline model
    eval_df = pl.concat([
        feats.select([
            pl.lit(BASELINE_NAME).alias("model"),
            pl.col("borough").fill_null("Unknown").alias("zone_group"),
            pl.col("hour_of_day").alias("hour"),
            pl.col("trip_count").alias("y_true"),
            pl.col("lag_168h").alias("y_pred"),
        ]),
        feats.select([
            pl.lit("rolling_4w_same_hour").alias("model"),
            pl.col("borough").fill_null("Unknown").alias("zone_group"),
            pl.col("hour_of_day").alias("hour"),
            pl.col("trip_count").alias("y_true"),
            pl.col("rolling_mean_4w_same_hour").alias("y_pred"),
        ]),
    ]).with_columns(
        (pl.col("y_pred") - pl.col("y_true")).abs().alias("abs_err"),
        pl.when(pl.col("hour").is_between(0, 5))
        .then(pl.lit("00-05 Late Night"))
        .when(pl.col("hour").is_between(6, 9))
        .then(pl.lit("06-09 AM Rush"))
        .when(pl.col("hour").is_between(10, 15))
        .then(pl.lit("10-15 Midday"))
        .when(pl.col("hour").is_between(16, 19))
        .then(pl.lit("16-19 PM Rush"))
        .otherwise(pl.lit("20-23 Evening"))
        .alias("hour_band"),
    )

    def summarize(frame: pl.DataFrame, segment_type: str, group_col: str | None) -> pl.DataFrame:
        keys = ["model"] if group_col is None else ["model", group_col]
        agg = frame.group_by(keys).agg(
            pl.col("abs_err").mean().alias("mae"),
            (pl.col("abs_err").sum() / pl.col("y_true").abs().sum()).alias("wmape"),
        )
        if group_col is None:
            return agg.with_columns(
                pl.lit(segment_type).alias("segment_type"),
                pl.lit("ALL").alias("segment"),
            )
        return agg.rename({group_col: "segment"}).with_columns(
            pl.lit(segment_type).alias("segment_type")
        )

    summary = pl.concat(
        [
            summarize(eval_df, "Overall", None),
            summarize(eval_df, "Zone Group", "zone_group"),
            summarize(eval_df, "Hour Band", "hour_band"),
        ],
        how="diagonal",
    ).sort(["segment_type", "segment", "model"])

    baseline = (
        summary.filter(pl.col("model") == BASELINE_NAME)
        .select(["segment_type", "segment", "mae", "wmape"])
        .rename({"mae": "naive_mae", "wmape": "naive_wmape"})
    )

    compared = summary.join(baseline, on=["segment_type", "segment"], how="left").with_columns(
        (pl.col("mae") > pl.col("naive_mae")).alias("loses_mae"),
        (pl.col("wmape") > pl.col("naive_wmape")).alias("loses_wmape"),
    )

    print("### Error Breakdown (Overall, Zone Group, Hour Band)\n")
    print("| Segment Type | Segment | Model | MAE | wMAPE | vs. Seasonal-Naive (MAE) |")
    print("| :--- | :--- | :--- | ---: | ---: | :--- |")
    for row in compared.iter_rows(named=True):
        if row["model"] == BASELINE_NAME:
            status = "Baseline"
        elif row["loses_mae"]:
            diff = row["mae"] - row["naive_mae"]
            status = f"**LOSES (+{diff:.3f})**"
        else:
            diff = row["naive_mae"] - row["mae"]
            status = f"Wins (-{diff:.3f})"
        print(
            f"| {row['segment_type']} | {row['segment']} | {row['model']} "
            f"| {row['mae']:.3f} | {row['wmape']:.4f} | {status} |"
        )

    losers = compared.filter(
        (pl.col("model") != BASELINE_NAME) & (pl.col("loses_mae") | pl.col("loses_wmape"))
    )
    print("\n### Segments Where a Model Loses to Seasonal-Naive\n")
    if losers.is_empty():
        print("- None (all models beat or tie seasonal-naive across every segment).")
    else:
        for row in losers.iter_rows(named=True):
            print(
                f"- **{row['model']}** loses on **{row['segment_type']}: `{row['segment']}`** "
                f"(MAE: {row['mae']:.3f} vs. {row['naive_mae']:.3f}; "
                f"wMAPE: {row['wmape']:.4f} vs. {row['naive_wmape']:.4f})"
            )


if __name__ == "__main__":
    run_segmented_eval()