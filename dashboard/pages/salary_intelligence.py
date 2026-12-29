"""Module C: Salary Intelligence (Disclosed Salaries Only)."""

import plotly.express as px
import streamlit as st

from analytics.salary_analysis import (
    get_disclosed_salaries,
    get_salary_summary_by_region,
    get_salary_summary_by_role,
)
from dashboard.components.sidebar import render_sidebar

st.title("Salary Intelligence")
st.caption("Displays only explicitly disclosed salaries converted to annual-equivalent INR (LPA). Missing salaries are never inferred.")

connected, filters = render_sidebar()
if not connected:
    st.warning("Connect to PostgreSQL to inspect salary intelligence.")
    st.stop()

sal_df = get_disclosed_salaries(
    roles=filters["roles"] or None,
    regions=filters["regions"] or None,
    source_types=filters["source_types"] or None,
)

if sal_df.empty:
    st.info(
        "No disclosed salary records are available for the selected filters or dataset. "
        "Per data-integrity rules, missing salaries are kept NULL and never fabricated."
    )
    st.stop()

sal_df["annual_lpa"] = (sal_df["salary_annual_avg_inr"] / 100_000.0).round(2)

c1, c2, c3 = st.columns(3)
c1.metric("Disclosed Salary Sample (n)", f"{len(sal_df):,}")
c2.metric("Median Annual Pay", f"₹{sal_df['annual_lpa'].median():.2f} LPA")
c3.metric("Currency / Unit", "INR (Annualized LPA)")

fig_hist = px.histogram(
    sal_df,
    x="annual_lpa",
    nbins=20,
    title="Disclosed Annual-Equivalent Salary Distribution (INR LPA)",
    labels={"annual_lpa": "Annualized Salary (INR LPA)"},
)
st.plotly_chart(fig_hist, use_container_width=True)

col1, col2 = st.columns(2)
with col1:
    role_summary = get_salary_summary_by_role(
        roles=filters["roles"] or None,
        regions=filters["regions"] or None,
        source_types=filters["source_types"] or None,
    )
    st.subheader("Salary by Job Role (INR LPA)")
    st.dataframe(role_summary, use_container_width=True, hide_index=True)

with col2:
    region_summary = get_salary_summary_by_region(
        roles=filters["roles"] or None,
        regions=filters["regions"] or None,
        source_types=filters["source_types"] or None,
    )
    st.subheader("Salary by Location (INR LPA)")
    st.dataframe(region_summary, use_container_width=True, hide_index=True)

exp_df = sal_df.dropna(subset=["experience_min_years"])
if not exp_df.empty:
    fig_exp = px.scatter(
        exp_df,
        x="experience_min_years",
        y="annual_lpa",
        color="role_name",
        title="Minimum Required Experience vs. Disclosed Salary (INR LPA)",
        labels={"experience_min_years": "Min Experience (Years)", "annual_lpa": "Annualized Salary (LPA)"},
        hover_data=["target_region", "salary_period"],
    )
    st.plotly_chart(fig_exp, use_container_width=True)
