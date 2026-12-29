"""Module A: Market Overview Dashboard."""

import plotly.express as px
import streamlit as st

from analytics.market_analysis import (
    get_location_distribution,
    get_market_kpis,
    get_posting_trends,
    get_role_distribution,
    get_top_companies,
)
from dashboard.components.sidebar import render_sidebar

st.title("Market Overview — India Entry-Level Analytics")
st.caption("Tracks real, validated job postings across target Data & BI Analyst roles in India.")

connected, filters = render_sidebar()
if not connected:
    st.warning("Connect to PostgreSQL and initialize the schema (`database/schema.sql`) to view metrics.")
    st.stop()

with st.spinner("Loading market overview..."):
    kpis = get_market_kpis(
        roles=filters["roles"] or None,
        regions=filters["regions"] or None,
        source_types=filters["source_types"] or None,
    )

if not kpis or int(kpis.get("total_postings") or 0) == 0:
    st.info("No job postings match the current filters (or the database is empty). Run the ETL pipeline to ingest an approved dataset.")
    st.stop()

col1, col2, col3, col4, col5 = st.columns(5)
col1.metric("Valid Job Postings", f"{int(kpis['total_postings']):,}")
col2.metric("Unique Companies", f"{int(kpis['unique_companies']):,}")
col3.metric("Entry-Level Share", f"{kpis['entry_level_pct'] or 0.0}%")
col4.metric("Remote Share", f"{kpis['remote_share_pct'] or 0.0}%")
col5.metric("Salary Disclosed", f"{kpis['salary_disclosed_pct'] or 0.0}%")

st.divider()

left_col, right_col = st.columns(2)
with left_col:
    role_df = get_role_distribution(
        roles=filters["roles"] or None,
        regions=filters["regions"] or None,
        source_types=filters["source_types"] or None,
    )
    if not role_df.empty:
        fig_roles = px.bar(
            role_df,
            x="job_count",
            y="role_name",
            orientation="h",
            title="Demand by Target Role",
            labels={"job_count": "Postings", "role_name": "Role"},
        )
        fig_roles.update_layout(yaxis={"categoryorder": "total ascending"})
        st.plotly_chart(fig_roles, use_container_width=True)

with right_col:
    loc_df = get_location_distribution(
        roles=filters["roles"] or None,
        regions=filters["regions"] or None,
        source_types=filters["source_types"] or None,
    )
    if not loc_df.empty:
        loc_agg = loc_df.groupby("target_region", as_index=False)["job_count"].sum()
        fig_loc = px.bar(
            loc_agg.sort_values("job_count", ascending=True),
            x="job_count",
            y="target_region",
            orientation="h",
            title="Top Hiring Locations",
            labels={"job_count": "Postings", "target_region": "Region"},
        )
        st.plotly_chart(fig_loc, use_container_width=True)

trend_df = get_posting_trends(
    roles=filters["roles"] or None,
    regions=filters["regions"] or None,
    source_types=filters["source_types"] or None,
)
if not trend_df.empty:
    fig_trend = px.line(
        trend_df,
        x="month_start",
        y="job_count",
        markers=True,
        title="Historical Posting Trend (Where Dates Are Available)",
        labels={"month_start": "Month", "job_count": "Postings"},
    )
    st.plotly_chart(fig_trend, use_container_width=True)
else:
    st.info("Posting dates are not available for the currently filtered dataset.")

companies_df = get_top_companies(
    roles=filters["roles"] or None,
    regions=filters["regions"] or None,
    source_types=filters["source_types"] or None,
)
if not companies_df.empty:
    st.subheader("Top Hiring Companies")
    st.dataframe(companies_df, use_container_width=True, hide_index=True)
