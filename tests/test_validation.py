from datetime import datetime
from pathlib import Path

import duckdb

from src.validate import validate_month


def test_validate_month_quarantines_bad_rows(tmp_path: Path):
    test_db = tmp_path / "test_validation.duckdb"

    con = duckdb.connect(str(test_db))

    con.execute("""
        CREATE TABLE dim_zones (
            LocationID INTEGER
        )
    """)

    con.execute("""
        INSERT INTO dim_zones VALUES (100), (101)
    """)

    con.execute("""
        CREATE TABLE raw_trips (
            tpep_pickup_datetime TIMESTAMP,
            tpep_dropoff_datetime TIMESTAMP,
            fare_amount DOUBLE,
            trip_distance DOUBLE,
            PULocationID INTEGER,
            DOLocationID INTEGER,
            source_month VARCHAR
        )
    """)

    con.execute("""
        INSERT INTO raw_trips VALUES
        ('2024-01-01 10:00:00', '2024-01-01 10:15:00',
         15, 2.5, 100, 101, '2024-01'),

        ('2024-01-01 10:30:00', '2024-01-01 10:10:00',
         -5, 1.0, 100, 101, '2024-01'),

        ('2024-01-01 11:00:00', '2024-01-01 11:15:00',
         12, 2.0, 999, 101, '2024-01'),

        ('2024-01-01 12:00:00', '2024-01-01 12:15:00',
         NULL, 2.0, 100, 101, '2024-01')
    """)

    con.close()

    stats = validate_month("2024-01", db_path=test_db)

    assert stats["rows_in"] == 4
    assert stats["rows_clean"] == 1
    assert stats["rows_quarantined"] == 3

    con = duckdb.connect(str(test_db))

    reasons = con.execute("""
        SELECT quarantine_reason
        FROM quarantined_trips
    """).fetchall()

    assert any("INVALID_TIMESTAMP_ORDER" in row[0] for row in reasons)
    assert any("NEGATIVE_FARE" in row[0] for row in reasons)
    assert any("UNKNOWN_PICKUP_ZONE" in row[0] for row in reasons)
    assert any("MISSING_FARE" in row[0] for row in reasons)

    log = con.execute("""
        SELECT rows_in, rows_clean, rows_quarantined
        FROM validation_run_log
    """).fetchone()

    assert log == (4, 1, 3)

    con.close()