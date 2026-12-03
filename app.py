from pathlib import Path

import duckdb
import pandas as pd
import plotly.express as px
import streamlit as st

# -------------------------------
# Page Configuration
# -------------------------------
st.set_page_config(
    page_title="FleetSense Dashboard",
    page_icon="🚕",
    layout="wide"
)

# -------------------------------
# Database Configuration
# -------------------------------
BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR.parent / "data" / "fleetsense.duckdb"


@st.cache_resource
def get_connection():
    """Create a read-only connection to the FleetSense database."""
    return duckdb.connect(str(DB_PATH), read_only=True)


# -------------------------------
# Dashboard Header
# -------------------------------
st.title("🚕 FleetSense")
st.subheader("NYC Yellow Taxi Operations Analytics")

st.caption("2025 | Revenue, Zone Performance and Hourly Demand")

# -------------------------------
# Database Connection Check
# -------------------------------
try:
    con = get_connection()
    st.success("Database connected successfully!")
except duckdb.Error as error:
    st.error(f"Database connection failed: {error}")
    st.stop()

# Load filter options
@st.cache_data
def get_filter_options():
    dates = con.execute("""
        SELECT MIN(CAST(pickup_datetime AS DATE)),
               MAX(CAST(pickup_datetime AS DATE))
        FROM fact_trips
        WHERE YEAR(pickup_datetime) = 2025
    """).fetchone()

    zones = con.execute("""
        SELECT location_id, zone, borough
        FROM dim_zones
        ORDER BY zone
    """).fetchdf()

    return dates, zones


date_limits, zones_df = get_filter_options()

# Sidebar filters
st.sidebar.header("Dashboard Filters")

start_date, end_date = st.sidebar.date_input(
    "Select Date Range",
    value=(date_limits[0], date_limits[1]),
    min_value=date_limits[0],
    max_value=date_limits[1]
)

zone_options = ["All Zones"] + zones_df["zone"].tolist()

selected_zone = st.sidebar.selectbox(
    "Select Pickup Zone",
    zone_options
)

st.write("### Selected Filters")
st.write(f"Date Range: {start_date} to {end_date}")
st.write(f"Pickup Zone: {selected_zone}")

# -------------------------------
# KPI Calculations
# -------------------------------
@st.cache_data
def get_kpis(start_date, end_date, selected_location_id):
    query = """
        SELECT
            COUNT(*) AS total_trips,
            SUM(total_amount) AS total_revenue,
            AVG(fare_amount) AS average_fare
        FROM fact_trips
        WHERE pickup_datetime >= ?
          AND pickup_datetime < ?
    """

    params = [start_date, end_date + pd.Timedelta(days=1)]

    if selected_location_id is not None:
        query += " AND pickup_location_id = ?"
        params.append(selected_location_id)

    return con.execute(query, params).fetchone()


selected_location_id = None

if selected_zone != "All Zones":
    selected_location_id = int(
        zones_df.loc[zones_df["zone"] == selected_zone, "location_id"].iloc[0]
    )

kpis = get_kpis(start_date, end_date, selected_location_id)

# -------------------------------
# Display KPI Cards
# -------------------------------
st.subheader("Key Performance Indicators")

col1, col2, col3 = st.columns(3)

col1.metric("Total Trips", f"{kpis[0]:,}")
col2.metric("Total Revenue", f"${kpis[1]:,.2f}")
col3.metric("Average Fare", f"${kpis[2]:.2f}")


# -------------------------------
# Zone Performance Ranking
# -------------------------------
@st.cache_data
def get_zone_ranking(start_date, end_date):
    query = """
        SELECT
            z.borough,
            z.zone,
            COUNT(*) AS total_trips,
            SUM(f.total_amount) AS total_revenue,
            AVG(f.fare_amount) AS average_fare
        FROM fact_trips f
        JOIN dim_zones z
            ON f.pickup_location_id = z.location_id
        WHERE f.pickup_datetime >= ?
          AND f.pickup_datetime < ?
        GROUP BY z.borough, z.zone
        ORDER BY total_revenue DESC
    """

    params = [start_date, end_date + pd.Timedelta(days=1)]
    return con.execute(query, params).fetchdf()


st.subheader("Zone Performance Ranking")

zone_ranking = get_zone_ranking(start_date, end_date)

if selected_zone != "All Zones":
    zone_ranking = zone_ranking[
        zone_ranking["zone"] == selected_zone
    ]

st.write("Zone Ranking Rows:", len(zone_ranking))

if not zone_ranking.empty:
    zone_ranking = zone_ranking.reset_index(drop=True)
    zone_ranking.index = zone_ranking.index + 1

    st.subheader("Zone Revenue by Pickup Zone")

    fig = px.bar(
        zone_ranking.head(10),
        x="zone",
        y="total_revenue",
        color="borough",
        title="Top 10 Pickup Zones by Revenue"
    )

    fig.update_layout(xaxis_tickangle=-45)

    st.plotly_chart(fig, width="stretch")

    st.dataframe(
        zone_ranking.style.format({
            "total_trips": "{:,.0f}",
            "total_revenue": "${:,.2f}",
            "average_fare": "${:,.2f}"
        }),
        width="stretch"
    )
else:
    st.warning("No zone data available for the selected filters.")

# -------------------------------
# Hourly Demand Analysis
# -------------------------------
@st.cache_data
def get_hourly_demand(start_date, end_date, selected_location_id):
    query = """
        SELECT
            EXTRACT(HOUR FROM pickup_hour) AS hour,
            SUM(trip_count) AS total_trips
        FROM hourly_demand_by_zone
        WHERE pickup_hour >= ?
          AND pickup_hour < ?
    """

    params = [start_date, end_date + pd.Timedelta(days=1)]

    if selected_location_id is not None:
        query += " AND pickup_location_id = ?"
        params.append(selected_location_id)

    query += """
        GROUP BY hour
        ORDER BY hour
    """

    return con.execute(query, params).fetchdf()
# -------------------------------
# Hourly Demand Line Chart
# -------------------------------
st.subheader("Hourly Taxi Demand Profile")

hourly_data = get_hourly_demand(
    start_date,
    end_date,
    selected_location_id
)

if not hourly_data.empty:
    hourly_data["hour"] = hourly_data["hour"].astype(int).astype(str).str.zfill(2) + ":00"

    fig = px.line(
        hourly_data,
        x="hour",
        y="total_trips",
        markers=True,
        title="Taxi Trips by Hour",
        labels={
            "hour": "Hour of Day",
            "total_trips": "Total Trips"
        }
    )
    st.plotly_chart(fig, width="stretch")
