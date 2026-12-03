from pathlib import Path

import duckdb

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DB_PATH = PROJECT_ROOT / "data" / "fleetsense.duckdb"
SQL_PATH = PROJECT_ROOT / "src" / "warehouse.sql"


def build_warehouse(db_path: Path = DB_PATH) -> dict[str, int]:
    con = duckdb.connect(str(db_path))
    sql = SQL_PATH.read_text()
    con.execute(sql)

    counts = {}
    for table in [
        "dim_zones",
        "dim_calendar",
        "fact_trips",
        "agg_hourly_zone_demand",
        "mart_zone_revenue_cr1",
    ]:
        count = con.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
        counts[table] = count
        print(f"[WAREHOUSE] {table}: {count:,} rows")
    con.close()
    return counts


if __name__ == "__main__":
    build_warehouse()