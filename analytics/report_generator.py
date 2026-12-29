"""Generates downloadable Markdown Career Intelligence Reports from live DB metrics."""

from datetime import datetime, timezone
from typing import List, Optional

import pandas as pd

from analytics.skill_analysis import SkillGapResult


def build_career_intelligence_markdown(
    kpis: dict,
    top_skills_df: pd.DataFrame,
    location_df: pd.DataFrame,
    salary_role_df: pd.DataFrame,
    selected_roles: Optional[List[str]] = None,
    selected_regions: Optional[List[str]] = None,
    skill_gap: Optional[SkillGapResult] = None,
    etl_status: Optional[dict] = None,
) -> str:
    """Assemble a transparent, data-backed Markdown report."""
    now_str = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    roles_label = ", ".join(selected_roles) if selected_roles else "All Target Roles"
    regions_label = ", ".join(selected_regions) if selected_regions else "All Target Indian Regions"

    lines = [
        "# Career Intelligence Report — India Job Market",
        "",
        f"- **Generated:** {now_str}",
        f"- **Role Scope:** {roles_label}",
        f"- **Location Scope:** {regions_label}",
        "",
        "## 1. Market Overview",
        f"- **Total Valid Postings:** {kpis.get('total_postings', 0)}",
        f"- **Unique Companies:** {kpis.get('unique_companies', 0)}",
        f"- **Entry-Level Share:** {kpis.get('entry_level_pct', 0.0)}%",
        f"- **Remote Share:** {kpis.get('remote_share_pct', 0.0)}%",
        f"- **Salary Disclosure Rate:** {kpis.get('salary_disclosed_pct', 0.0)}%",
        "",
        "## 2. Top In-Demand Skills",
    ]

    if top_skills_df.empty:
        lines.append("_No extracted skill records available for the selected filters._")
    else:
        lines.append("| Skill | Category | Postings (n) | Share (%) |")
        lines.append("| :--- | :--- | ---: | ---: |")
        for _, row in top_skills_df.head(15).iterrows():
            lines.append(
                f"| {row['skill_name']} | {row['skill_category']} | {int(row['job_count'])} | {row['demand_pct']}% |"
            )

    lines.extend(["", "## 3. Location Insights"])
    if location_df.empty:
        lines.append("_No location records available for the selected filters._")
    else:
        loc_summary = location_df.groupby("target_region")["job_count"].sum().reset_index()
        loc_summary = loc_summary.sort_values(by="job_count", ascending=False)
        for _, row in loc_summary.iterrows():
            lines.append(f"- **{row['target_region']}:** {int(row['job_count'])} postings")

    lines.extend(["", "## 4. Salary Intelligence (Disclosed Only, INR LPA)"])
    if salary_role_df.empty:
        lines.append("_No disclosed salary records available for the selected filters._")
    else:
        lines.append("| Role | Sample Size (n) | Min (LPA) | Median (LPA) | Max (LPA) |")
        lines.append("| :--- | ---: | ---: | ---: | ---: |")
        for _, row in salary_role_df.iterrows():
            lines.append(
                f"| {row['role_name']} | {int(row['sample_size'])} | {row['min_lpa']} | {row['median_lpa']} | {row['max_lpa']} |"
            )

    if skill_gap is not None:
        lines.extend(
            [
                "",
                "## 5. Personal Skill Gap Summary",
                f"- **Market Readiness Score (Skill-Match Indicator):** {skill_gap.market_readiness_score}%",
                "  *(Note: Represents weighted skill coverage against selected postings, not hiring probability.)*",
                f"- **Matched Skills ({len(skill_gap.matched_skills)}):** {', '.join(skill_gap.matched_skills) or 'None'}",
            ]
        )
        if not skill_gap.missing_skills.empty:
            top_missing = skill_gap.missing_skills.head(5)["skill_name"].tolist()
            lines.append(f"- **Top Missing Skills to Prioritize:** {', '.join(top_missing)}")

    lines.extend(["", "## 6. Data Provenance & Limitations"])
    if etl_status:
        lines.append(
            f"- **Latest ETL Source:** {etl_status.get('source_name')} "
            f"({etl_status.get('source_type')}, License: {etl_status.get('license_name') or 'Unspecified'})"
        )
        lines.append(f"- **Last ETL Run:** {etl_status.get('started_at')} (Status: {etl_status.get('status')})")
    else:
        lines.append("- **Latest ETL Source:** No ETL run recorded yet.")

    lines.extend(
        [
            "- **Limitations:** Undisclosed salaries are excluded from averages rather than imputed. "
            "Skill extraction uses boundary-aware regex and may miss non-standard phrasing.",
        ]
    )

    return "\n".join(lines)
