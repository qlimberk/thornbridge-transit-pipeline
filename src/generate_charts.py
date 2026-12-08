from pathlib import Path

import duckdb
import matplotlib.pyplot as plt
import polars as pl

DB_PATH = Path("data/fleetsense.duckdb")
OUT_DIR = Path("docs/charts")


def query(sql: str) -> pl.DataFrame:
    con = duckdb.connect(str(DB_PATH), read_only=True)
    df = pl.from_arrow(con.execute(sql).to_arrow_table())
    con.close()
    return df


def generate_all_charts() -> None:
    if not DB_PATH.exists():
        raise FileNotFoundError(
            f"Warehouse database not found at {DB_PATH}. Run 'make build' first."
        )
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    plt.style.use("seaborn-v0_8-whitegrid")

    # Chart 1: Monthly Trip Volume Trend
    df1 = query("""
        SELECT source_month, COUNT(*) / 1e6 AS trips_m
        FROM fact_trips
        GROUP BY 1 ORDER BY 1
    """)
    fig, ax = plt.subplots(figsize=(8, 4))
    ax.plot(df1["source_month"], df1["trips_m"], marker="o", linewidth=2, color="#1f77b4")
    ax.set_title("Chart 1: Monthly Yellow Taxi Trip Volume (Millions)")
    ax.set_ylabel("Trips (Millions)")
    plt.xticks(rotation=45)
    fig.tight_layout()
    fig.savefig(OUT_DIR / "chart1_monthly_trips.png", dpi=200)
    plt.close(fig)

    # Chart 2: Hourly Demand Profile (Weekday vs. Weekend)
    df2 = query("""
        SELECT
            a.hour_of_day,
            CASE WHEN c.is_weekend THEN 'Weekend' ELSE 'Weekday' END AS day_type,
            AVG(a.trip_count) AS avg_trips
        FROM agg_hourly_zone_demand a
        JOIN dim_calendar c ON a.pickup_date = c.date_key
        GROUP BY 1, 2 ORDER BY 1
    """)
    fig, ax = plt.subplots(figsize=(8, 4))
    for dtype, color in [("Weekday", "#1f77b4"), ("Weekend", "#ff7f0e")]:
        sub = df2.filter(pl.col("day_type") == dtype)
        ax.plot(sub["hour_of_day"], sub["avg_trips"], marker="o", label=dtype, color=color)
    ax.set_title("Chart 2: Average Hourly Demand per Zone (Weekday vs. Weekend)")
    ax.set_xlabel("Hour of Day (0–23)")
    ax.set_ylabel("Avg Trips / Zone / Hour")
    ax.legend()
    fig.tight_layout()
    fig.savefig(OUT_DIR / "chart2_hourly_demand.png", dpi=200)
    plt.close(fig)

    # Chart 3: Top 10 Pickup Zones by Volume
    df3 = query("""
        SELECT z.Zone, COUNT(*) / 1e3 AS trips_k
        FROM fact_trips f
        JOIN dim_zones z ON f.pickup_zone_id = z.LocationID
        GROUP BY 1 ORDER BY 2 DESC LIMIT 10
    """)
    fig, ax = plt.subplots(figsize=(8, 4.5))
    ax.barh(df3["Zone"][::-1], df3["trips_k"][::-1], color="#2ca02c")
    ax.set_title("Chart 3: Top 10 Highest-Demand Pickup Zones (Thousands)")
    ax.set_xlabel("Trips (Thousands)")
    fig.tight_layout()
    fig.savefig(OUT_DIR / "chart3_top_zones.png", dpi=200)
    plt.close(fig)

    # Chart 4: CR-1 Gross vs. Net Revenue Breakdown (Top 8 Zones)
    df4 = query("""
        SELECT
            zone_name,
            revenue_without_tolls_surcharges / 1e6 AS net_rev_m,
            tolls_and_surcharges_diff / 1e6 AS surcharge_m
        FROM mart_zone_revenue_cr1
        ORDER BY revenue_with_tolls_surcharges DESC LIMIT 8
    """)
    fig, ax = plt.subplots(figsize=(8.5, 4.5))
    ax.barh(df4["zone_name"][::-1], df4["net_rev_m"][::-1], label="Net Revenue (Excl. Tolls/Surcharges)", color="#1f77b4")
    ax.barh(
        df4["zone_name"][::-1],
        df4["surcharge_m"][::-1],
        left=df4["net_rev_m"][::-1],
        label="Tolls & Surcharges",
        color="#d62728",
    )
    ax.set_title("Chart 4: CR-1 Revenue Breakdown by Top Zones ($ Millions)")
    ax.set_xlabel("Revenue ($ Millions)")
    ax.legend()
    fig.tight_layout()
    fig.savefig(OUT_DIR / "chart4_cr1_revenue.png", dpi=200)
    plt.close(fig)

    # Chart 5: Trip Distance Distribution (0–15 Miles)
    df5 = query("""
        SELECT FLOOR(trip_distance) AS miles_bin, COUNT(*) / 1e3 AS trips_k
        FROM fact_trips
        WHERE trip_distance BETWEEN 0.1 AND 15
        GROUP BY 1 ORDER BY 1
    """)
    fig, ax = plt.subplots(figsize=(8, 4))
    ax.bar(df5["miles_bin"], df5["trips_k"], color="#9467bd", width=0.8)
    ax.set_title("Chart 5: Trip Distance Distribution (0–15 Miles)")
    ax.set_xlabel("Trip Distance (Miles)")
    ax.set_ylabel("Trips (Thousands)")
    fig.tight_layout()
    fig.savefig(OUT_DIR / "chart5_distance_dist.png", dpi=200)
    plt.close(fig)

    # Chart 6: Data Quality Quarantine Breakdown
    df6 = query("""
        SELECT quarantine_reason, COUNT(*) AS row_count
        FROM quarantined_trips
        GROUP BY 1 ORDER BY 2 DESC
    """)
    fig, ax = plt.subplots(figsize=(8, 3.8))
    ax.barh(df6["quarantine_reason"][::-1], df6["row_count"][::-1], color="#8c564b")
    ax.set_title("Chart 6: Quarantined Rows by Validation Reason Code")
    ax.set_xlabel("Quarantined Record Count")
    fig.tight_layout()
    fig.savefig(OUT_DIR / "chart6_quarantine_reasons.png", dpi=200)
    plt.close(fig)
    print("[CHARTS] Exported all 6 charts to docs/charts/")


if __name__ == "__main__":
    generate_all_charts()