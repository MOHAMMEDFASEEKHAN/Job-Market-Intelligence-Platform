"""Module E: Interactive Skill Gap Analyzer."""

import streamlit as st

from analytics.skill_analysis import analyze_candidate_skill_gap
from dashboard.components.sidebar import render_sidebar
from nlp.skill_dictionary import SKILL_DEFINITIONS
from nlp.skill_extractor import SkillExtractor

st.title("Interactive Skill Gap Analyzer")
st.caption("Compare your current skills against actual extracted requirements in the database.")

connected, filters = render_sidebar()
if not connected:
    st.warning("Connect to PostgreSQL to run the Skill Gap Analyzer.")
    st.stop()

all_skill_names = sorted([s.name for s in SKILL_DEFINITIONS])

st.subheader("1. Enter Your Current Skills")
col_a, col_b = st.columns(2)

with col_a:
    selected_skills = st.multiselect(
        "Select skills you currently have",
        options=all_skill_names,
        default=["Excel", "SQL"],
    )

with col_b:
    resume_text = st.text_area(
        "Or paste your resume / skills summary (auto-detected using the same NLP extractor)",
        height=110,
        placeholder="e.g., Built interactive Power BI dashboards, wrote PostgreSQL queries, cleaned data with Python Pandas...",
    )

detected_from_text = SkillExtractor().extract(resume_text) if resume_text.strip() else []
combined_skills = sorted(set(selected_skills) | set(detected_from_text))

if detected_from_text:
    st.info(f"Auto-detected from text: {', '.join(detected_from_text)}")

if st.button("Analyze My Skill Gap", type="primary"):
    with st.spinner("Comparing against filtered job postings..."):
        result = analyze_candidate_skill_gap(
            candidate_skills=combined_skills,
            roles=filters["roles"] or None,
            regions=filters["regions"] or None,
            source_types=filters["source_types"] or None,
        )

    if result.total_matching_jobs == 0:
        st.warning("No job postings match the current sidebar filters. Try broadening your role or location filters.")
        st.stop()

    st.session_state["last_skill_gap_result"] = result

    m1, m2, m3 = st.columns(3)
    m1.metric("Market Readiness Score", f"{result.market_readiness_score}%")
    m2.metric("Matching Job Postings (n)", f"{result.total_matching_jobs:,}")
    m3.metric("Matched Skills", f"{len(result.matched_skills)}")

    st.caption(
        "**Note:** The Market Readiness Score is a transparent weighted skill-match percentage "
        "based on the selected role and location dataset. It is **not** a probability of getting hired."
    )

    c1, c2 = st.columns(2)
    with c1:
        st.subheader("Matched Skills")
        if result.matched_skills:
            st.success(", ".join(result.matched_skills))
        else:
            st.warning("None of your selected skills matched the top extracted requirements.")

    with c2:
        st.subheader("Missing Skills (Prioritized by Market Demand)")
        if result.missing_skills.empty:
            st.success("You matched every tracked skill in the filtered market sample!")
        else:
            st.dataframe(result.missing_skills, use_container_width=True, hide_index=True)
            top_3 = result.missing_skills.head(3)["skill_name"].tolist()
            st.info(f"**Suggested Learning Priorities:** Start with **{', '.join(top_3)}**.")
