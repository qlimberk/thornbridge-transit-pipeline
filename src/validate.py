import argparse
from pathlib import Path

import duckdb
import polars as pl

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DB_PATH = PROJECT_ROOT / "data" / "fleetsense.duckdb"

REQUIRED_COLUMNS = [
    "tpep_pickup_datetime",
    "tpep_dropoff_datetime",
    "trip_distance",
    "fare_amount",
    "total_amount",
    "PULocationID",
    "DOLocationID",
]

feat/phase-2-setup
def validate_month(month: str, db_path: Path = DB_PATH) -> dict[str, int]:


def validate_month(month: str, db_path: Path = DB_PATH) -> dict[str, int]:
    """Validate one source month and replace its clean/quarantine partitions."""
main
    con = duckdb.connect(str(db_path))

    try:
        df = pl.from_arrow(
feat/phase-2-setup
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

            con.sql(
                "SELECT * FROM raw_trips WHERE source_month = ?",
                params=[month],
            ).to_arrow_table()
        )

        if df.is_empty():
            raise ValueError(f"No raw trips found for source month: {month}")

        missing_columns = [
            column for column in REQUIRED_COLUMNS if column not in df.columns
        ]
        if missing_columns:
            raise ValueError(
                f"Missing required columns: {', '.join(missing_columns)}"
            )

        valid_zones = set(
            con.execute(
                "SELECT LocationID FROM dim_zones"
            ).fetchdf()["LocationID"].tolist()
        )

        pickup = pl.col("tpep_pickup_datetime")
        dropoff = pl.col("tpep_dropoff_datetime")

        reason_expressions = [
            pl.when(pickup.is_null())
            .then(pl.lit("MISSING_PICKUP_TIMESTAMP")),

            pl.when(dropoff.is_null())
            .then(pl.lit("MISSING_DROPOFF_TIMESTAMP")),

            pl.when(
                pickup.is_not_null()
                & dropoff.is_not_null()
                & (dropoff <= pickup)
            )
            .then(pl.lit("INVALID_TIMESTAMPS")),

            pl.when(
                pickup.is_not_null()
                & dropoff.is_not_null()
                & ((dropoff - pickup).dt.total_seconds() > 86400)
            )
            .then(pl.lit("DURATION_OVER_24_HOURS")),

            pl.when(pl.col("fare_amount").is_null())
            .then(pl.lit("MISSING_FARE")),

            pl.when(pl.col("fare_amount") < 0)
            .then(pl.lit("NEGATIVE_FARE")),

            pl.when(pl.col("total_amount").is_null())
            .then(pl.lit("MISSING_TOTAL_AMOUNT")),

            pl.when(pl.col("total_amount") < 0)
            .then(pl.lit("NEGATIVE_TOTAL")),

            pl.when(pl.col("trip_distance").is_null())
            .then(pl.lit("MISSING_TRIP_DISTANCE")),

            pl.when(pl.col("trip_distance") < 0)
            .then(pl.lit("NEGATIVE_DISTANCE")),
 main

            pl.when(
                pl.col("PULocationID").is_null()
                | ~pl.col("PULocationID").is_in(valid_zones)
            )
 feat/phase-2-setup
            .then(pl.lit("UNKNOWN_PICKUP_ZONE"))
            .otherwise(None),

            .then(pl.lit("UNKNOWN_PICKUP_ZONE")),
 main

            pl.when(
                pl.col("DOLocationID").is_null()
                | ~pl.col("DOLocationID").is_in(valid_zones)
            )
feat/phase-2-setup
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

            .then(pl.lit("UNKNOWN_DROPOFF_ZONE")),
        ]

        df = df.with_columns(
            pl.concat_str(
                reason_expressions,
                separator=";",
                ignore_nulls=True,
            ).replace("", None).alias("quarantine_reason")
        )

        quarantine_df = df.filter(
            pl.col("quarantine_reason").is_not_null()
        )

        clean_df = df.filter(
            pl.col("quarantine_reason").is_null()
        ).drop("quarantine_reason")

        # Replace only this month's partition.
        # The transaction prevents partial writes if an operation fails.
        con.execute("BEGIN TRANSACTION")

        con.execute(
            "CREATE TABLE IF NOT EXISTS clean_trips "
            "AS SELECT * FROM clean_df LIMIT 0"
        )
        con.execute(
            "DELETE FROM clean_trips WHERE source_month = ?",
            [month],
        )
        con.execute("INSERT INTO clean_trips SELECT * FROM clean_df")

        con.execute(
            "CREATE TABLE IF NOT EXISTS quarantined_trips "
            "AS SELECT * FROM quarantine_df LIMIT 0"
        )
        con.execute(
            "DELETE FROM quarantined_trips WHERE source_month = ?",
            [month],
        )
        con.execute(
            "INSERT INTO quarantined_trips SELECT * FROM quarantine_df"
        )

        con.execute("COMMIT")

        stats = {
            "rows_in": len(df),
            "rows_clean": len(clean_df),
            "rows_quarantined": len(quarantine_df),
        }
 main

        print(
            f"[QUALITY {month}] "
            f"In: {stats['rows_in']:,} | "
            f"Clean: {stats['rows_clean']:,} | "
            f"Quarantined: {stats['rows_quarantined']:,}"
        )

        return stats
import argparse
from pathlib import Path

import duckdb
import polars as pl

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DB_PATH = PROJECT_ROOT / "data" / "fleetsense.duckdb"

REQUIRED_COLUMNS = [
    "tpep_pickup_datetime",
    "tpep_dropoff_datetime",
    "trip_distance",
    "fare_amount",
    "total_amount",
    "PULocationID",
    "DOLocationID",
]

feat/phase-2-setup
def validate_month(month: str, db_path: Path = DB_PATH) -> dict[str, int]:


def validate_month(month: str, db_path: Path = DB_PATH) -> dict[str, int]:
    """Validate one source month and replace its clean/quarantine partitions."""

 main
    con = duckdb.connect(str(db_path))

    try:
        df = pl.from_arrow(
feat/phase-2-setup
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

            con.sql(
                "SELECT * FROM raw_trips WHERE source_month = ?",
                params=[month],
            ).to_arrow_table()
        )

        if df.is_empty():
            raise ValueError(f"No raw trips found for source month: {month}")

        missing_columns = [
            column for column in REQUIRED_COLUMNS if column not in df.columns
        ]
        if missing_columns:
            raise ValueError(
                f"Missing required columns: {', '.join(missing_columns)}"
            )

        valid_zones = set(
            con.execute(
                "SELECT LocationID FROM dim_zones"
            ).fetchdf()["LocationID"].tolist()
        )

        pickup = pl.col("tpep_pickup_datetime")
        dropoff = pl.col("tpep_dropoff_datetime")

        reason_expressions = [
            pl.when(pickup.is_null())
            .then(pl.lit("MISSING_PICKUP_TIMESTAMP")),

            pl.when(dropoff.is_null())
            .then(pl.lit("MISSING_DROPOFF_TIMESTAMP")),

            pl.when(
                pickup.is_not_null()
                & dropoff.is_not_null()
                & (dropoff <= pickup)
            )
            .then(pl.lit("INVALID_TIMESTAMPS")),

            pl.when(
                pickup.is_not_null()
                & dropoff.is_not_null()
                & ((dropoff - pickup).dt.total_seconds() > 86400)
            )
            .then(pl.lit("DURATION_OVER_24_HOURS")),

            pl.when(pl.col("fare_amount").is_null())
            .then(pl.lit("MISSING_FARE")),

            pl.when(pl.col("fare_amount") < 0)
            .then(pl.lit("NEGATIVE_FARE")),

            pl.when(pl.col("total_amount").is_null())
            .then(pl.lit("MISSING_TOTAL_AMOUNT")),

            pl.when(pl.col("total_amount") < 0)
            .then(pl.lit("NEGATIVE_TOTAL")),

            pl.when(pl.col("trip_distance").is_null())
            .then(pl.lit("MISSING_TRIP_DISTANCE")),

            pl.when(pl.col("trip_distance") < 0)
            .then(pl.lit("NEGATIVE_DISTANCE")),
main

            pl.when(
                pl.col("PULocationID").is_null()
                | ~pl.col("PULocationID").is_in(valid_zones)
            )
 feat/phase-2-setup
            .then(pl.lit("UNKNOWN_PICKUP_ZONE"))
            .otherwise(None),
          
            .then(pl.lit("UNKNOWN_PICKUP_ZONE")),
 main

            pl.when(
                pl.col("DOLocationID").is_null()
                | ~pl.col("DOLocationID").is_in(valid_zones)
            )
feat/phase-2-setup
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

            .then(pl.lit("UNKNOWN_DROPOFF_ZONE")),
        ]

        df = df.with_columns(
            pl.concat_str(
                reason_expressions,
                separator=";",
                ignore_nulls=True,
            ).replace("", None).alias("quarantine_reason")
        )

        quarantine_df = df.filter(
            pl.col("quarantine_reason").is_not_null()
        )

        clean_df = df.filter(
            pl.col("quarantine_reason").is_null()
        ).drop("quarantine_reason")

        # Replace only this month's partition.
        # The transaction prevents partial writes if an operation fails.
        con.execute("BEGIN TRANSACTION")

        con.execute(
            "CREATE TABLE IF NOT EXISTS clean_trips "
            "AS SELECT * FROM clean_df LIMIT 0"
        )
        con.execute(
            "DELETE FROM clean_trips WHERE source_month = ?",
            [month],
        )
        con.execute("INSERT INTO clean_trips SELECT * FROM clean_df")

        con.execute(
            "CREATE TABLE IF NOT EXISTS quarantined_trips "
            "AS SELECT * FROM quarantine_df LIMIT 0"
        )
        con.execute(
            "DELETE FROM quarantined_trips WHERE source_month = ?",
            [month],
        )
        con.execute(
            "INSERT INTO quarantined_trips SELECT * FROM quarantine_df"
        )

        con.execute("COMMIT")

        stats = {
            "rows_in": len(df),
            "rows_clean": len(clean_df),
            "rows_quarantined": len(quarantine_df),
        }
main

        print(
            f"[QUALITY {month}] "
            f"In: {stats['rows_in']:,} | "
            f"Clean: {stats['rows_clean']:,} | "
            f"Quarantined: {stats['rows_quarantined']:,}"
        )

        return stats
 feat/phase-2-setup

    finally:
        con.close()

 main

    except Exception:
        try:
            con.execute("ROLLBACK")
        except duckdb.Error:
            pass
        raise

    finally:
        con.close()



TRIP_COLUMNS = [
    "VendorID",
    "tpep_pickup_datetime",
    "tpep_dropoff_datetime",
    "passenger_count",
    "trip_distance",
    "RatecodeID",
    "store_and_fwd_flag",
    "PULocationID",
    "DOLocationID",
    "payment_type",
    "fare_amount",
    "extra",
    "mta_tax",
    "tip_amount",
    "tolls_amount",
    "improvement_surcharge",
    "total_amount",
    "congestion_surcharge",
    "Airport_fee",
]


def report_exact_duplicates(
    db_path: Path = DB_PATH,
    output_path: Path | None = None,
) -> dict[str, int]:
    """Report exact duplicate trips without deleting or quarantining records."""

    if output_path is None:
        output_path = PROJECT_ROOT / "reports" / "quality" / "exact_duplicates.csv"

    output_path.parent.mkdir(parents=True, exist_ok=True)

    con = duckdb.connect(str(db_path), read_only=True)

    try:
        columns_sql = ", ".join(f'"{column}"' for column in TRIP_COLUMNS)

        duplicate_query = f"""
            SELECT
                {columns_sql},
                COUNT(*) AS occurrence_count,
                COUNT(*) - 1 AS extra_records
            FROM raw_trips
            GROUP BY {columns_sql}
            HAVING COUNT(*) > 1
            ORDER BY extra_records DESC
        """

        duplicates = pl.from_arrow(
            con.execute(duplicate_query).to_arrow_table()
        )

        duplicates.write_csv(output_path)

        stats = {
            "duplicate_groups": len(duplicates),
            "extra_records": (
                duplicates["extra_records"].sum()
                if not duplicates.is_empty()
                else 0
            ),
        }

        print(
            "[EXACT DUPLICATES] "
            f"Groups: {stats['duplicate_groups']:,} | "
            f"Extra records: {stats['extra_records']:,}"
        )
        print(f"[REPORT] {output_path}")

        return stats

    finally:
        con.close()


POSSIBLE_DUPLICATE_COLUMNS = [
    "tpep_pickup_datetime",
    "tpep_dropoff_datetime",
    "PULocationID",
    "DOLocationID",
    "trip_distance",
    "fare_amount",
]


def report_possible_duplicates(
    db_path: Path = DB_PATH,
    output_path: Path | None = None,
) -> dict[str, int]:
    """Report possible duplicate trips without deleting or quarantining records."""

    if output_path is None:
        output_path = (
            PROJECT_ROOT / "reports" / "quality" / "possible_duplicates.csv"
        )

    output_path.parent.mkdir(parents=True, exist_ok=True)

    con = duckdb.connect(str(db_path), read_only=True)

    try:
        columns_sql = ", ".join(
            f'"{column}"' for column in POSSIBLE_DUPLICATE_COLUMNS
        )

        duplicate_query = f"""
            SELECT
                {columns_sql},
                COUNT(*) AS occurrence_count,
                COUNT(*) - 1 AS extra_records
            FROM raw_trips
            GROUP BY {columns_sql}
            HAVING COUNT(*) > 1
            ORDER BY extra_records DESC
        """

        duplicates = pl.from_arrow(
            con.sql(duplicate_query).to_arrow_table()
        )

        duplicates.write_csv(output_path)

        stats = {
            "duplicate_groups": len(duplicates),
            "extra_records": (
                duplicates["extra_records"].sum()
                if not duplicates.is_empty()
                else 0
            ),
        }

        print(
            "[POSSIBLE DUPLICATES] "
            f"Groups: {stats['duplicate_groups']:,} | "
            f"Extra records: {stats['extra_records']:,}"
        )
        print(f"[REPORT] {output_path}")

        return stats

    finally:
        con.close()

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--months", nargs="+", required=True)
    args = parser.parse_args()

    for month in args.months:
 feat/phase-2-setup
        validate_month(month)

        validate_month(month)
 main


    except Exception:
        try:
            con.execute("ROLLBACK")
        except duckdb.Error:
            pass
        raise

    finally:
        con.close()



TRIP_COLUMNS = [
    "VendorID",
    "tpep_pickup_datetime",
    "tpep_dropoff_datetime",
    "passenger_count",
    "trip_distance",
    "RatecodeID",
    "store_and_fwd_flag",
    "PULocationID",
    "DOLocationID",
    "payment_type",
    "fare_amount",
    "extra",
    "mta_tax",
    "tip_amount",
    "tolls_amount",
    "improvement_surcharge",
    "total_amount",
    "congestion_surcharge",
    "Airport_fee",
]


def report_exact_duplicates(
    db_path: Path = DB_PATH,
    output_path: Path | None = None,
) -> dict[str, int]:
    """Report exact duplicate trips without deleting or quarantining records."""

    if output_path is None:
        output_path = PROJECT_ROOT / "reports" / "quality" / "exact_duplicates.csv"

    output_path.parent.mkdir(parents=True, exist_ok=True)

    con = duckdb.connect(str(db_path), read_only=True)

    try:
        columns_sql = ", ".join(f'"{column}"' for column in TRIP_COLUMNS)

        duplicate_query = f"""
            SELECT
                {columns_sql},
                COUNT(*) AS occurrence_count,
                COUNT(*) - 1 AS extra_records
            FROM raw_trips
            GROUP BY {columns_sql}
            HAVING COUNT(*) > 1
            ORDER BY extra_records DESC
        """

        duplicates = pl.from_arrow(
            con.execute(duplicate_query).to_arrow_table()
        )

        duplicates.write_csv(output_path)

        stats = {
            "duplicate_groups": len(duplicates),
            "extra_records": (
                duplicates["extra_records"].sum()
                if not duplicates.is_empty()
                else 0
            ),
        }

        print(
            "[EXACT DUPLICATES] "
            f"Groups: {stats['duplicate_groups']:,} | "
            f"Extra records: {stats['extra_records']:,}"
        )
        print(f"[REPORT] {output_path}")

        return stats

    finally:
        con.close()


POSSIBLE_DUPLICATE_COLUMNS = [
    "tpep_pickup_datetime",
    "tpep_dropoff_datetime",
    "PULocationID",
    "DOLocationID",
    "trip_distance",
    "fare_amount",
]


def report_possible_duplicates(
    db_path: Path = DB_PATH,
    output_path: Path | None = None,
) -> dict[str, int]:
    """Report possible duplicate trips without deleting or quarantining records."""

    if output_path is None:
        output_path = (
            PROJECT_ROOT / "reports" / "quality" / "possible_duplicates.csv"
        )

    output_path.parent.mkdir(parents=True, exist_ok=True)

    con = duckdb.connect(str(db_path), read_only=True)

    try:
        columns_sql = ", ".join(
            f'"{column}"' for column in POSSIBLE_DUPLICATE_COLUMNS
        )

        duplicate_query = f"""
            SELECT
                {columns_sql},
                COUNT(*) AS occurrence_count,
                COUNT(*) - 1 AS extra_records
            FROM raw_trips
            GROUP BY {columns_sql}
            HAVING COUNT(*) > 1
            ORDER BY extra_records DESC
        """

        duplicates = pl.from_arrow(
            con.sql(duplicate_query).to_arrow_table()
        )

        duplicates.write_csv(output_path)

        stats = {
            "duplicate_groups": len(duplicates),
            "extra_records": (
                duplicates["extra_records"].sum()
                if not duplicates.is_empty()
                else 0
            ),
        }

        print(
            "[POSSIBLE DUPLICATES] "
            f"Groups: {stats['duplicate_groups']:,} | "
            f"Extra records: {stats['extra_records']:,}"
        )
        print(f"[REPORT] {output_path}")

        return stats

    finally:
        con.close()

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--months", nargs="+", required=True)
    args = parser.parse_args()

    for month in args.months:
feat/phase-2-setup
        validate_month(month)

        validate_month(month)
main
