import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent

if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

import duckdb
import polars as pl
import streamlit as st

DB_PATH = ROOT_DIR / "data" / "fleetsense_compact.duckdb"

st.set_page_config(
    page_title="FleetSense | MetroCab Operations Analytics",
    page_icon="🚕",
    layout="wide",
)

st.title("🚕 FleetSense: MetroCab Operations & Demand Analytics")
st.caption(
    "NYC TLC Yellow Taxi Warehouse | "
    "Phase 1 Operations Dashboard (with CR-1 Zone Revenue)"
)

# Check database before opening a connection
if not DB_PATH.exists():
    st.error(f"Database not found: {DB_PATH}")
    st.info(
        "Please ensure the FleetSense compact database "
        "is available in the data folder."
    )
    st.stop()


@st.cache_resource
def get_connection() -> duckdb.DuckDBPyConnection:
    return duckdb.connect(str(DB_PATH), read_only=True)


@st.cache_data(ttl=600)
def load_filters() -> tuple[list[str], list[str]]:
    con = get_connection()

    months = [
        r[0]
        for r in con.execute(
            """
            SELECT DISTINCT source_month
            FROM trip_summary
            ORDER BY source_month
            """
        ).fetchall()
    ]

    boroughs = [
        r[0]
        for r in con.execute(
            """
            SELECT DISTINCT Borough
            FROM dim_zones
            WHERE Borough IS NOT NULL
            ORDER BY Borough
            """
        ).fetchall()
    ]

    return months, boroughs


def query_pl(sql: str, params: list | None = None) -> pl.DataFrame:
    con = get_connection()
    result = con.execute(sql, params or []).to_arrow_table()
    return pl.from_arrow(result)


months, boroughs = load_filters()

# Sidebar filters
with st.sidebar:
    st.header("Operational Filters")

    selected_months = st.multiselect(
        "Select Month(s)",
        options=months,
        default=months,
    )

    selected_boroughs = st.multiselect(
        "Select Pickup Borough(s)",
        options=boroughs,
        default=boroughs,
    )

if not selected_months or not selected_boroughs:
    st.warning("Select at least one month and one borough in the sidebar.")
    st.stop()

m_placeholders = ",".join(["?"] * len(selected_months))
b_placeholders = ",".join(["?"] * len(selected_boroughs))

base_params = [*selected_months, *selected_boroughs]

# 1. Executive Overview KPIs
st.subheader("1. Executive Overview")

kpi_df = query_pl(
    f"""
    SELECT
        SUM(s.trip_count) AS total_trips,
        SUM(s.gross_revenue) AS gross_revenue,
        SUM(s.net_revenue) AS net_revenue,
        SUM(s.distance_sum) / NULLIF(SUM(s.trip_count), 0)
            AS avg_distance,
        SUM(s.duration_sum) / NULLIF(SUM(s.trip_count), 0)
            AS avg_duration
    FROM trip_summary s
    JOIN dim_zones z
        ON s.pickup_zone_id = z.LocationID
    WHERE s.source_month IN ({m_placeholders})
      AND z.Borough IN ({b_placeholders})
    """,
    base_params,
)

row = kpi_df.row(0, named=True)

c1, c2, c3, c4, c5 = st.columns(5)

c1.metric("Total Trips", f"{row['total_trips']:,.0f}")
c2.metric("Gross Revenue (Incl. Tolls)", f"${row['gross_revenue']:,.2f}")
c3.metric("Net Revenue (CR-1 Excl. Tolls)", f"${row['net_revenue']:,.2f}")
c4.metric("Avg Distance", f"{row['avg_distance']:.2f} mi")
c5.metric("Avg Duration", f"{row['avg_duration']:.1f} min")

st.divider()

# 2. Monthly Demand & Revenue Trend
col_left, col_right = st.columns(2)

with col_left:
    st.subheader("2. Monthly Demand & Revenue Trend")

    trend_df = query_pl(
        f"""
        SELECT
            s.source_month AS Month,
            SUM(s.trip_count) AS Trips,
            ROUND(SUM(s.gross_revenue), 2) AS Gross_Revenue
        FROM trip_summary s
        JOIN dim_zones z
            ON s.pickup_zone_id = z.LocationID
        WHERE s.source_month IN ({m_placeholders})
          AND z.Borough IN ({b_placeholders})
        GROUP BY 1
        ORDER BY 1
        """,
        base_params,
    )

    st.line_chart(
        trend_df.to_pandas().set_index("Month")[["Trips"]]
    )

# 3. Hourly Demand: Weekday vs Weekend
with col_right:
    st.subheader("3. Hourly Demand: Weekday vs. Weekend")

    hourly_df = query_pl(
        f"""
        SELECT
            s.hour_of_day AS Hour,
            CASE
                WHEN s.is_weekend THEN 'Weekend'
                ELSE 'Weekday'
            END AS Day_Type,
            SUM(s.trip_count) AS Trips
        FROM hourly_summary s
        JOIN dim_zones z
            ON s.zone_id = z.LocationID
        WHERE s.source_month IN ({m_placeholders})
          AND z.Borough IN ({b_placeholders})
        GROUP BY 1, 2
        ORDER BY 1
        """,
        base_params,
    )

    pivoted_hourly = (
        hourly_df.to_pandas()
        .pivot(index="Hour", columns="Day_Type", values="Trips")
        .fillna(0)
    )

    st.line_chart(pivoted_hourly)

st.divider()

# 4. Geographical Demand & CR-1 Zone Revenue Breakdown
st.subheader("4. Geographical Demand & CR-1 Zone Revenue Breakdown")

st.caption(
    "Compares Gross Revenue vs. Net Revenue "
    "(excluding tolls, congestion surcharge, and airport fees) per zone."
)

cr1_df = query_pl(
    f"""
    SELECT
        s.pickup_zone_id AS zone_id,
        z.Borough AS borough,
        z.Zone AS zone_name,
        SUM(s.trip_count) AS total_trips,

        ROUND(SUM(s.gross_revenue), 2)
            AS revenue_with_tolls_surcharges,

        ROUND(SUM(s.net_revenue), 2)
            AS revenue_without_tolls_surcharges,

        ROUND(
            SUM(s.gross_revenue) - SUM(s.net_revenue),
            2
        ) AS tolls_and_surcharges_diff,

        ROUND(
            (
                SUM(s.gross_revenue) - SUM(s.net_revenue)
            ) / NULLIF(SUM(s.trip_count), 0),
            2
        ) AS avg_surcharge_per_trip

    FROM trip_summary s

    LEFT JOIN dim_zones z
        ON s.pickup_zone_id = z.LocationID

    WHERE s.source_month IN ({m_placeholders})
      AND z.Borough IN ({b_placeholders})

    GROUP BY 1, 2, 3

    ORDER BY total_trips DESC
    LIMIT 20
    """,
    base_params,
)

g1, g2 = st.columns([1.1, 1.4])

with g1:
    st.bar_chart(
        cr1_df.head(10)
        .to_pandas()
        .set_index("zone_name")[
            [
                "revenue_without_tolls_surcharges",
                "tolls_and_surcharges_diff",
            ]
        ]
    )

with g2:
    st.dataframe(
        cr1_df.to_pandas(),
        use_container_width=True,
        height=360,
    )

st.divider()

# 5. Trip Performance & Passenger/Payment Behavior
st.subheader("5. Trip Performance & Payment Behavior")

b1, b2 = st.columns(2)

# Payment Behaviour
with b1:
    pay_df = query_pl(
        f"""
        SELECT
            CASE s.payment_type
                WHEN 1 THEN 'Credit Card'
                WHEN 2 THEN 'Cash'
                WHEN 3 THEN 'No Charge'
                WHEN 4 THEN 'Dispute'
                ELSE 'Other'
            END AS Payment_Method,

            SUM(s.trip_count) AS Trips,

            ROUND(
                SUM(s.tip_sum) / NULLIF(SUM(s.trip_count), 0),
                2
            ) AS Avg_Tip

        FROM trip_summary s

        JOIN dim_zones z
            ON s.pickup_zone_id = z.LocationID

        WHERE s.source_month IN ({m_placeholders})
          AND z.Borough IN ({b_placeholders})

        GROUP BY 1
        ORDER BY Trips DESC
        """,
        base_params,
    )

    st.bar_chart(
        pay_df.to_pandas()
        .set_index("Payment_Method")[["Trips"]]
    )

# Passenger Behaviour
with b2:
    pax_df = query_pl(
        f"""
        SELECT
            COALESCE(
                CAST(s.passenger_count AS VARCHAR),
                'Unknown'
            ) AS Passengers,

            SUM(s.trip_count) AS Trips,

            ROUND(
                SUM(s.distance_sum) / NULLIF(SUM(s.trip_count), 0),
                2
            ) AS Avg_Distance_Mi,

            ROUND(
                SUM(s.duration_sum) / NULLIF(SUM(s.trip_count), 0),
                1
            ) AS Avg_Duration_Min

        FROM trip_summary s

        JOIN dim_zones z
            ON s.pickup_zone_id = z.LocationID

        WHERE s.source_month IN ({m_placeholders})
          AND z.Borough IN ({b_placeholders})

        GROUP BY 1
        ORDER BY Trips DESC
        LIMIT 8
        """,
        base_params,
    )

    st.dataframe(
        pax_df.to_pandas(),
        use_container_width=True,
    )