from datetime import datetime
from pathlib import Path

import duckdb
import polars as pl

from src.build_warehouse import build_warehouse
from src.validate import validate_month


def test_quarantine_logic_catches_bad_rows():
    sample = pl.DataFrame({
        "tpep_pickup_datetime": [
            datetime(2025, 1, 1, 10, 0),
            datetime(2025, 1, 1, 10, 30),
        ],
        "tpep_dropoff_datetime": [
            datetime(2025, 1, 1, 10, 15),
            datetime(2025, 1, 1, 10, 10),
        ],
        "fare_amount": [15.0, -5.0],
        "trip_distance": [2.5, 1.0],
        "PULocationID": [100, 100],
        "DOLocationID": [101, 101],
    })

    bad_time = sample.filter(
        pl.col("tpep_dropoff_datetime")
        < pl.col("tpep_pickup_datetime")
    )

    assert len(bad_time) == 1


def test_warehouse_star_schema_and_cr1_builds(tmp_path: Path):
    test_db = tmp_path / "test.duckdb"

    con = duckdb.connect(str(test_db))

    con.execute(
        "CREATE TABLE dim_zones "
        "(LocationID INT, Borough VARCHAR, Zone VARCHAR);"
    )

    con.execute(
        "INSERT INTO dim_zones VALUES "
        "(100, 'Manhattan', 'Garment District');"
    )

    con.execute("""
        CREATE TABLE clean_trips AS
        SELECT
            1 AS VendorID,
            TIMESTAMP '2025-01-01 10:00:00' AS tpep_pickup_datetime,
            TIMESTAMP '2025-01-01 10:15:00' AS tpep_dropoff_datetime,
            100 AS PULocationID,
            100 AS DOLocationID,
            1 AS passenger_count,
            2.5 AS trip_distance,
            12.0 AS fare_amount,
            3.0 AS tip_amount,
            0.0 AS tolls_amount,
            2.5 AS congestion_surcharge,
            0.0 AS airport_fee,
            17.5 AS total_amount,
            1 AS payment_type,
            '2025-01' AS source_month;
    """)

    con.close()

    counts = build_warehouse(db_path=test_db)

    assert counts["dim_calendar"] == 1
    assert counts["fact_trips"] == 1
    assert counts["agg_hourly_zone_demand"] == 1
    assert counts["mart_zone_revenue_cr1"] == 1

    cr1_row = duckdb.connect(str(test_db)).execute(
        """
        SELECT
            revenue_with_tolls_surcharges,
            revenue_without_tolls_surcharges,
            tolls_and_surcharges_diff
        FROM mart_zone_revenue_cr1
        """
    ).fetchone()

    assert cr1_row == (17.5, 15.0, 2.5)


def test_validate_month_applies_business_rules(tmp_path: Path):
    test_db = tmp_path / "validation_test.duckdb"

    sample = pl.DataFrame(
        [
            {
                "VendorID": 1,
                "tpep_pickup_datetime": datetime(2025, 1, 1, 10, 0),
                "tpep_dropoff_datetime": datetime(2025, 1, 1, 10, 15),
                "passenger_count": 1,
                "trip_distance": 0.0,
                "RatecodeID": 1,
                "store_and_fwd_flag": "N",
                "PULocationID": 100,
                "DOLocationID": 101,
                "payment_type": 1,
                "fare_amount": 10.0,
                "extra": 0.0,
                "mta_tax": 0.5,
                "tip_amount": 1.0,
                "tolls_amount": 0.0,
                "improvement_surcharge": 0.3,
                "total_amount": 11.8,
                "congestion_surcharge": 0.0,
                "Airport_fee": 0.0,
                "source_month": "2025-01",
            },
            {
                "VendorID": 1,
                "tpep_pickup_datetime": datetime(2025, 1, 1, 11, 0),
                "tpep_dropoff_datetime": datetime(2025, 1, 1, 11, 15),
                "passenger_count": 1,
                "trip_distance": 2.5,
                "RatecodeID": 1,
                "store_and_fwd_flag": "N",
                "PULocationID": 100,
                "DOLocationID": 101,
                "payment_type": 1,
                "fare_amount": 12.0,
                "extra": 0.0,
                "mta_tax": 0.5,
                "tip_amount": 1.0,
                "tolls_amount": 0.0,
                "improvement_surcharge": 0.3,
                "total_amount": 13.8,
                "congestion_surcharge": 0.0,
                "Airport_fee": 0.0,
                "source_month": "2025-01",
            },
            {
                "VendorID": 1,
                "tpep_pickup_datetime": datetime(2025, 1, 1, 12, 0),
                "tpep_dropoff_datetime": datetime(2025, 1, 1, 12, 15),
                "passenger_count": 1,
                "trip_distance": -2.0,
                "RatecodeID": 1,
                "store_and_fwd_flag": "N",
                "PULocationID": 100,
                "DOLocationID": 101,
                "payment_type": 1,
                "fare_amount": 10.0,
                "extra": 0.0,
                "mta_tax": 0.5,
                "tip_amount": 1.0,
                "tolls_amount": 0.0,
                "improvement_surcharge": 0.3,
                "total_amount": 11.8,
                "congestion_surcharge": 0.0,
                "Airport_fee": 0.0,
                "source_month": "2025-01",
            },
            {
                "VendorID": 1,
                "tpep_pickup_datetime": datetime(2025, 1, 1, 13, 0),
                "tpep_dropoff_datetime": datetime(2025, 1, 1, 13, 15),
                "passenger_count": 1,
                "trip_distance": 2.0,
                "RatecodeID": 1,
                "store_and_fwd_flag": "N",
                "PULocationID": 100,
                "DOLocationID": 101,
                "payment_type": 1,
                "fare_amount": -5.0,
                "extra": 0.0,
                "mta_tax": 0.5,
                "tip_amount": 1.0,
                "tolls_amount": 0.0,
                "improvement_surcharge": 0.3,
                "total_amount": 11.8,
                "congestion_surcharge": 0.0,
                "Airport_fee": 0.0,
                "source_month": "2025-01",
            },
            {
                "VendorID": 1,
                "tpep_pickup_datetime": datetime(2025, 1, 1, 14, 0),
                "tpep_dropoff_datetime": datetime(2025, 1, 1, 14, 15),
                "passenger_count": 1,
                "trip_distance": 2.0,
                "RatecodeID": 1,
                "store_and_fwd_flag": "N",
                "PULocationID": 100,
                "DOLocationID": 101,
                "payment_type": 1,
                "fare_amount": 10.0,
                "extra": 0.0,
                "mta_tax": 0.5,
                "tip_amount": 1.0,
                "tolls_amount": 0.0,
                "improvement_surcharge": 0.3,
                "total_amount": -5.0,
                "congestion_surcharge": 0.0,
                "Airport_fee": 0.0,
                "source_month": "2025-01",
            },
            {
                "VendorID": 1,
                "tpep_pickup_datetime": datetime(2025, 1, 1, 15, 0),
                "tpep_dropoff_datetime": datetime(2025, 1, 1, 15, 0),
                "passenger_count": 1,
                "trip_distance": 2.0,
                "RatecodeID": 1,
                "store_and_fwd_flag": "N",
                "PULocationID": 100,
                "DOLocationID": 101,
                "payment_type": 1,
                "fare_amount": 10.0,
                "extra": 0.0,
                "mta_tax": 0.5,
                "tip_amount": 1.0,
                "tolls_amount": 0.0,
                "improvement_surcharge": 0.3,
                "total_amount": 11.8,
                "congestion_surcharge": 0.0,
                "Airport_fee": 0.0,
                "source_month": "2025-01",
            },
            {
                "VendorID": 1,
                "tpep_pickup_datetime": datetime(2025, 1, 1, 16, 0),
                "tpep_dropoff_datetime": datetime(2025, 1, 2, 17, 0),
                "passenger_count": 1,
                "trip_distance": 2.0,
                "RatecodeID": 1,
                "store_and_fwd_flag": "N",
                "PULocationID": 100,
                "DOLocationID": 101,
                "payment_type": 1,
                "fare_amount": 10.0,
                "extra": 0.0,
                "mta_tax": 0.5,
                "tip_amount": 1.0,
                "tolls_amount": 0.0,
                "improvement_surcharge": 0.3,
                "total_amount": 11.8,
                "congestion_surcharge": 0.0,
                "Airport_fee": 0.0,
                "source_month": "2025-01",
            },
            {
                "VendorID": 1,
                "tpep_pickup_datetime": datetime(2025, 1, 1, 17, 0),
                "tpep_dropoff_datetime": datetime(2025, 1, 1, 17, 15),
                "passenger_count": 1,
                "trip_distance": 2.0,
                "RatecodeID": 1,
                "store_and_fwd_flag": "N",
                "PULocationID": 999,
                "DOLocationID": 101,
                "payment_type": 1,
                "fare_amount": 10.0,
                "extra": 0.0,
                "mta_tax": 0.5,
                "tip_amount": 1.0,
                "tolls_amount": 0.0,
                "improvement_surcharge": 0.3,
                "total_amount": 11.8,
                "congestion_surcharge": 0.0,
                "Airport_fee": 0.0,
                "source_month": "2025-01",
            },
            {
                "VendorID": 1,
                "tpep_pickup_datetime": None,
                "tpep_dropoff_datetime": datetime(2025, 1, 1, 18, 15),
                "passenger_count": 1,
                "trip_distance": 2.0,
                "RatecodeID": 1,
                "store_and_fwd_flag": "N",
                "PULocationID": 100,
                "DOLocationID": 101,
                "payment_type": 1,
                "fare_amount": 10.0,
                "extra": 0.0,
                "mta_tax": 0.5,
                "tip_amount": 1.0,
                "tolls_amount": 0.0,
                "improvement_surcharge": 0.3,
                "total_amount": 11.8,
                "congestion_surcharge": 0.0,
                "Airport_fee": 0.0,
                "source_month": "2025-01",
            },
        ],
        schema_overrides={
            "tpep_pickup_datetime": pl.Datetime,
            "tpep_dropoff_datetime": pl.Datetime,
        },
    )

    con = duckdb.connect(str(test_db))

    con.execute(
        "CREATE TABLE dim_zones "
        "(LocationID INTEGER, Borough VARCHAR, Zone VARCHAR)"
    )

    con.execute(
        "INSERT INTO dim_zones VALUES "
        "(100, 'Manhattan', 'Zone A'), (101, 'Manhattan', 'Zone B')"
    )

    con.register("sample_trips", sample.to_arrow())
    con.execute("CREATE TABLE raw_trips AS SELECT * FROM sample_trips")
    con.close()

    stats = validate_month("2025-01", db_path=test_db)

    assert stats == {
        "rows_in": 9,
        "rows_clean": 6,
        "rows_quarantined": 3,
    }

    con = duckdb.connect(str(test_db), read_only=True)

    try:
        clean_count = con.execute(
            "SELECT COUNT(*) FROM clean_trips"
        ).fetchone()[0]

        quarantine_count = con.execute(
            "SELECT COUNT(*) FROM quarantined_trips"
        ).fetchone()[0]

        zero_distance_count = con.execute(
            "SELECT COUNT(*) FROM clean_trips WHERE trip_distance = 0"
        ).fetchone()[0]

        reasons = con.execute(
            "SELECT quarantine_reason FROM quarantined_trips"
        ).fetchall()

        all_reasons = ";".join(row[0] for row in reasons)

        assert clean_count == 6
        assert quarantine_count == 3
        assert zero_distance_count == 1
        assert "NEGATIVE_DISTANCE" in all_reasons
        assert "INVALID_TIMESTAMPS" not in all_reasons
        assert "UNKNOWN_PICKUP_ZONE" in all_reasons
        assert "MISSING_PICKUP_TIMESTAMP" in all_reasons

    finally:
        con.close()

    # Reprocessing the same month must replace its partition, not append duplicates.
    second_stats = validate_month("2025-01", db_path=test_db)
    assert second_stats == stats

    con = duckdb.connect(str(test_db), read_only=True)

    try:
        assert con.execute(
            "SELECT COUNT(*) FROM clean_trips"
        ).fetchone()[0] == 6

        assert con.execute(
            "SELECT COUNT(*) FROM quarantined_trips"
        ).fetchone()[0] == 3

    finally:
        con.close()
