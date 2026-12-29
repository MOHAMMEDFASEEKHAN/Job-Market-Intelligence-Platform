"""Module F: Downloadable Career Intelligence Report."""

import streamlit as st

from analytics.market_analysis import (
    get_latest_etl_status,
    get_location_distribution,
    get_market_kpis,
)
from analytics.report_generator import build_career_intelligence_markdown
from analytics.salary_analysis import get_salary_summary_by_role
from analytics.skill_analysis import get_top_skills
from dashboard.components.sidebar import render_sidebar

st.title("Career Intelligence Report")
st.caption("Generate a data-backed, downloadable Markdown brief for your target role and location filters.")

connected, filters = render_sidebar()
if not connected:
    st.warning("Connect to PostgreSQL to generate Career Intelligence Reports.")
    st.stop()

roles = filters["roles"] or None
regions = filters["regions"] or None
source_types = filters["source_types"] or None

kpis = get_market_kpis(roles=roles, regions=regions, source_types=source_types)
if not kpis or int(kpis.get("total_postings") or 0) == 0:
    st.info("No postings available for the selected filters. Load an approved dataset first.")
    st.stop()

top_skills_df = get_top_skills(roles=roles, regions=regions, source_types=source_types, limit=15)
location_df = get_location_distribution(roles=roles, regions=regions, source_types=source_types)
salary_role_df = get_salary_summary_by_role(roles=roles, regions=regions, source_types=source_types)
etl_status = get_latest_etl_status()
skill_gap = st.session_state.get("last_skill_gap_result")

report_md = build_career_intelligence_markdown(
    kpis=kpis,
    top_skills_df=top_skills_df,
    location_df=location_df,
    salary_role_df=salary_role_df,
    selected_roles=roles,
    selected_regions=regions,
    skill_gap=skill_gap,
    etl_status=etl_status,
)

st.download_button(
    label="Download Career Intelligence Report (.md)",
    data=report_md,
    file_name="career_intelligence_report.md",
    mime="text/markdown",
    type="primary",
)

st.divider()
st.markdown(report_md)
