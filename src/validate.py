import argparse
from pathlib import Path

import duckdb
import polars as pl

DB_PATH = Path("D:/FleetSenseData/fleetsense.duckdb")


def validate_month(month: str, db_path: Path = DB_PATH) -> dict[str, int]:
    con = duckdb.connect(str(db_path))

    try:
        df = pl.from_arrow(
            con.execute(
                "SELECT * FROM raw_trips WHERE source_month = ?",
                [month],
            ).to_arrow_table()
        )

        valid_zones = set(
            con.execute("SELECT LocationID FROM dim_zones")
            .fetchdf()["LocationID"].tolist()
        )

        reasons = [
            pl.when(pl.col("tpep_pickup_datetime").is_null())
            .then(pl.lit("MISSING_PICKUP_TIMESTAMP"))
            .otherwise(None),

            pl.when(pl.col("tpep_dropoff_datetime").is_null())
            .then(pl.lit("MISSING_DROPOFF_TIMESTAMP"))
            .otherwise(None),

            pl.when(
                pl.col("tpep_pickup_datetime").is_not_null()
                & pl.col("tpep_dropoff_datetime").is_not_null()
                & (
                    pl.col("tpep_dropoff_datetime")
                    <= pl.col("tpep_pickup_datetime")
                )
            )
            .then(pl.lit("INVALID_TIMESTAMP_ORDER"))
            .otherwise(None),

            pl.when(
                pl.col("fare_amount").is_null()
                | pl.col("fare_amount").is_nan()
            )
            .then(pl.lit("MISSING_FARE"))
            .otherwise(None),

            pl.when(pl.col("fare_amount") < 0)
            .then(pl.lit("NEGATIVE_FARE"))
            .otherwise(None),

            pl.when(
                pl.col("PULocationID").is_null()
                | ~pl.col("PULocationID").is_in(valid_zones)
            )
            .then(pl.lit("UNKNOWN_PICKUP_ZONE"))
            .otherwise(None),

            pl.when(
                pl.col("DOLocationID").is_null()
                | ~pl.col("DOLocationID").is_in(valid_zones)
            )
            .then(pl.lit("UNKNOWN_DROPOFF_ZONE"))
            .otherwise(None),

            pl.when(pl.col("trip_distance") <= 0)
            .then(pl.lit("NON_POSITIVE_DISTANCE"))
            .otherwise(None),
        ]

        df = df.with_columns(
            pl.concat_list(reasons)
            .list.drop_nulls()
            .list.join("|")
            .alias("quarantine_reason")
        )

        clean_df = (
            df.filter(pl.col("quarantine_reason") == "")
            .drop("quarantine_reason")
        )

        quarantine_df = df.filter(
            pl.col("quarantine_reason") != ""
        )

        stats = {
            "rows_in": len(df),
            "rows_clean": len(clean_df),
            "rows_quarantined": len(quarantine_df),
        }

        con.register("clean_df", clean_df)
        con.register("quarantine_df", quarantine_df)

        con.execute("""
            CREATE TABLE IF NOT EXISTS clean_trips
            AS SELECT * FROM clean_df LIMIT 0
        """)
        con.execute(
            "DELETE FROM clean_trips WHERE source_month = ?",
            [month],
        )
        con.execute(
            "INSERT INTO clean_trips SELECT * FROM clean_df"
        )

        con.execute("""
            CREATE TABLE IF NOT EXISTS quarantined_trips
            AS SELECT * FROM quarantine_df LIMIT 0
        """)
        con.execute(
            "DELETE FROM quarantined_trips WHERE source_month = ?",
            [month],
        )
        con.execute(
            "INSERT INTO quarantined_trips SELECT * FROM quarantine_df"
        )

        con.execute("""
            CREATE TABLE IF NOT EXISTS validation_run_log (
                month VARCHAR PRIMARY KEY,
                rows_in BIGINT,
                rows_clean BIGINT,
                rows_quarantined BIGINT,
                run_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        con.execute("""
            INSERT OR REPLACE INTO validation_run_log
            (month, rows_in, rows_clean, rows_quarantined, run_at)
            VALUES (?, ?, ?, ?, CURRENT_TIMESTAMP)
        """, [
            month,
            stats["rows_in"],
            stats["rows_clean"],
            stats["rows_quarantined"],
        ])

        print(
            f"[QUALITY {month}] "
            f"In: {stats['rows_in']:,} | "
            f"Clean: {stats['rows_clean']:,} | "
            f"Quarantined: {stats['rows_quarantined']:,}"
        )

        return stats

    finally:
        con.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--months", nargs="+", required=True)
    args = parser.parse_args()

    for month in args.months:
        validate_month(month)