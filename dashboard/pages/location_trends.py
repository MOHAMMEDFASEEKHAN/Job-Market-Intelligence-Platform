"""Module D: Location and Hiring Trends."""

import plotly.express as px
import streamlit as st

from analytics.market_analysis import (
    get_location_distribution,
    get_posting_trends,
    get_role_by_region_matrix,
)
from dashboard.components.sidebar import render_sidebar

st.title("Location & Hiring Trends")
st.caption("City-wise opportunities, remote vs. on-site mix, and role demand across India.")

connected, filters = render_sidebar()
if not connected:
    st.warning("Connect to PostgreSQL to explore location and hiring trends.")
    st.stop()

loc_df = get_location_distribution(
    roles=filters["roles"] or None,
    regions=filters["regions"] or None,
    source_types=filters["source_types"] or None,
)

if loc_df.empty:
    st.info("No location data available for the selected filters.")
    st.stop()

loc_df["work_mode"] = loc_df["is_remote"].map({True: "Remote", False: "On-site / Hybrid / Unspecified"})
col1, col2 = st.columns([2, 1])

with col1:
    fig_city = px.bar(
        loc_df,
        x="target_region",
        y="job_count",
        color="work_mode",
        title="Opportunities by Indian Region & Work Mode",
        labels={"target_region": "Region", "job_count": "Postings", "work_mode": "Work Mode"},
    )
    st.plotly_chart(fig_city, use_container_width=True)

with col2:
    mode_df = loc_df.groupby("work_mode", as_index=False)["job_count"].sum()
    fig_mode = px.pie(
        mode_df,
        names="work_mode",
        values="job_count",
        title="Remote vs. On-Site Split",
        hole=0.4,
    )
    st.plotly_chart(fig_mode, use_container_width=True)

matrix_df = get_role_by_region_matrix(
    roles=filters["roles"] or None,
    regions=filters["regions"] or None,
    source_types=filters["source_types"] or None,
)
if not matrix_df.empty:
    pivot = matrix_df.pivot_table(
        index="target_region", columns="role_name", values="job_count", fill_value=0
    )
    fig_heat = px.imshow(
        pivot,
        text_auto=True,
        aspect="auto",
        title="Job-Role Distribution by City / Region",
        labels={"x": "Target Role", "y": "Region", "color": "Postings"},
    )
    st.plotly_chart(fig_heat, use_container_width=True)

trend_df = get_posting_trends(
    roles=filters["roles"] or None,
    regions=filters["regions"] or None,
    source_types=filters["source_types"] or None,
)
if not trend_df.empty:
    fig_trend = px.area(
        trend_df,
        x="month_start",
        y="job_count",
        title="Historical Hiring Trend (Where Posting Dates Exist)",
        labels={"month_start": "Month", "job_count": "Postings"},
    )
    st.plotly_chart(fig_trend, use_container_width=True)
else:
    st.info("No reliable posting timestamps found in the filtered dataset for time-series trends.")
