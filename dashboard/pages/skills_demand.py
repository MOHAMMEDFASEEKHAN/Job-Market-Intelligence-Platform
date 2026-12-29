"""Module B: Skills Demand Analysis."""

import plotly.express as px
import streamlit as st

from analytics.skill_analysis import get_skills_by_role, get_top_skills
from dashboard.components.sidebar import render_sidebar

st.title("Skills Demand Intelligence")
st.caption("Boundary-aware NLP & regex extraction across cleaned job descriptions.")

connected, filters = render_sidebar()
if not connected:
    st.warning("Connect to PostgreSQL to inspect extracted skill demand.")
    st.stop()

skills_df = get_top_skills(
    roles=filters["roles"] or None,
    regions=filters["regions"] or None,
    source_types=filters["source_types"] or None,
    limit=25,
)

if skills_df.empty:
    st.info("No skill records found for the current filters.")
    st.stop()

col1, col2 = st.columns([2, 1])
with col1:
    fig_top = px.bar(
        skills_df.sort_values("demand_pct", ascending=True),
        x="demand_pct",
        y="skill_name",
        color="skill_category",
        orientation="h",
        title="Top In-Demand Skills (% of Filtered Postings)",
        labels={"demand_pct": "Share of Postings (%)", "skill_name": "Skill", "skill_category": "Category"},
        hover_data=["job_count"],
    )
    st.plotly_chart(fig_top, use_container_width=True)

with col2:
    cat_df = skills_df.groupby("skill_category", as_index=False)["job_count"].sum()
    fig_cat = px.pie(
        cat_df,
        names="skill_category",
        values="job_count",
        title="Technical vs. Analytics vs. Soft Skills",
        hole=0.4,
    )
    st.plotly_chart(fig_cat, use_container_width=True)

role_skills_df = get_skills_by_role(
    regions=filters["regions"] or None,
    source_types=filters["source_types"] or None,
)
if not role_skills_df.empty:
    st.subheader("Skill Demand by Job Role")
    top_names = skills_df.head(12)["skill_name"].tolist()
    filtered_rs = role_skills_df[role_skills_df["skill_name"].isin(top_names)]
    if not filtered_rs.empty:
        pivot = filtered_rs.pivot_table(
            index="skill_name", columns="role_name", values="job_count", fill_value=0
        )
        fig_heat = px.imshow(
            pivot,
            text_auto=True,
            aspect="auto",
            title="Skill Mentions Across Target Roles",
            labels={"x": "Role", "y": "Skill", "color": "Postings"},
        )
        st.plotly_chart(fig_heat, use_container_width=True)

st.subheader("Skill Frequency Table")
st.dataframe(skills_df, use_container_width=True, hide_index=True)
