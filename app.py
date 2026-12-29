"""Main Streamlit entry point for the Job Market Intelligence Platform."""

import streamlit as st

st.set_page_config(
    page_title="Job Market Intelligence Platform (India)",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)

pages = [
    st.Page("dashboard/pages/market_overview.py", title="Market Overview", icon="📊", default=True),
    st.Page("dashboard/pages/skills_demand.py", title="Skills Demand", icon="🧠"),
    st.Page("dashboard/pages/salary_intelligence.py", title="Salary Intelligence", icon="💰"),
    st.Page("dashboard/pages/location_trends.py", title="Location & Hiring Trends", icon="📍"),
    st.Page("dashboard/pages/skill_gap_analyzer.py", title="Skill Gap Analyzer", icon="🎯"),
    st.Page("dashboard/pages/career_report.py", title="Career Intelligence Report", icon="📄"),
]

nav = st.navigation(pages)
nav.run()
