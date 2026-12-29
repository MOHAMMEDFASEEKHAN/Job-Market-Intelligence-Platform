"""SQL-backed skills demand queries and transparent Skill Gap Analyzer."""

from dataclasses import dataclass
from typing import Dict, List, Optional

import pandas as pd
from sqlalchemy import text

from analytics.market_analysis import _build_filter_clause
from database.connection import get_engine


@dataclass
class SkillGapResult:
    """Transparent skill-match analysis against real market demand."""

    total_matching_jobs: int
    matched_skills: List[str]
    missing_skills: pd.DataFrame  # columns: skill_name, skill_category, job_count, demand_pct
    market_readiness_score: float  # Transparent skill-match %, NOT hiring probability


def get_top_skills(
    roles: Optional[List[str]] = None,
    regions: Optional[List[str]] = None,
    source_types: Optional[List[str]] = None,
    limit: int = 20,
) -> pd.DataFrame:
    """Return most demanded skills with job counts and % of filtered postings."""
    where_sql, params = _build_filter_clause(roles, regions, source_types)
    params["limit"] = limit
    sql = text(
        f"""
        WITH filtered_jobs AS (
            SELECT job_id
            FROM vw_job_postings_enriched
            WHERE {where_sql}
        ),
        total AS (
            SELECT COUNT(*) AS total_jobs FROM filtered_jobs
        )
        SELECT
            sc.skill_name,
            sc.skill_category,
            sc.is_technical,
            COUNT(DISTINCT js.job_id) AS job_count,
            ROUND(100.0 * COUNT(DISTINCT js.job_id) / NULLIF(t.total_jobs, 0), 1) AS demand_pct
        FROM job_skills js
        JOIN filtered_jobs fj ON js.job_id = fj.job_id
        JOIN skills_catalog sc ON js.skill_id = sc.skill_id
        CROSS JOIN total t
        GROUP BY sc.skill_name, sc.skill_category, sc.is_technical, t.total_jobs
        ORDER BY job_count DESC, sc.skill_name
        LIMIT :limit;
        """
    )
    return pd.read_sql(sql, get_engine(), params=params)


def get_skills_by_role(
    regions: Optional[List[str]] = None,
    source_types: Optional[List[str]] = None,
) -> pd.DataFrame:
    """Return skill counts broken down by target job role."""
    where_sql, params = _build_filter_clause(None, regions, source_types)
    sql = text(
        f"""
        SELECT
            role_name,
            skill_name,
            skill_category,
            SUM(job_count) AS job_count
        FROM vw_skill_demand
        WHERE {where_sql}
        GROUP BY role_name, skill_name, skill_category
        ORDER BY role_name, job_count DESC;
        """
    )
    return pd.read_sql(sql, get_engine(), params=params)


def compute_skill_gap_from_demand(
    candidate_skills: List[str],
    demand_df: pd.DataFrame,
    total_matching_jobs: int,
) -> SkillGapResult:
    """
    Pure, testable skill-gap calculation.

    Market Readiness Score is defined strictly as a weighted skill-match percentage:
    (sum of demand_pct for matched skills / sum of demand_pct for all demanded skills) * 100.
    It is a transparent skill-coverage indicator, NOT a probability of getting hired.
    """
    if demand_df.empty or total_matching_jobs <= 0:
        return SkillGapResult(
            total_matching_jobs=0,
            matched_skills=[],
            missing_skills=pd.DataFrame(columns=["skill_name", "skill_category", "job_count", "demand_pct"]),
            market_readiness_score=0.0,
        )

    candidate_set = {s.strip().lower() for s in candidate_skills if s.strip()}
    matched: List[str] = []
    missing_rows: List[Dict] = []
    matched_weight = 0.0
    total_weight = 0.0

    for _, row in demand_df.iterrows():
        weight = float(row["demand_pct"])
        total_weight += weight
        if str(row["skill_name"]).strip().lower() in candidate_set:
            matched.append(str(row["skill_name"]))
            matched_weight += weight
        else:
            missing_rows.append(
                {
                    "skill_name": row["skill_name"],
                    "skill_category": row["skill_category"],
                    "job_count": int(row["job_count"]),
                    "demand_pct": weight,
                }
            )

    score = round((matched_weight / total_weight) * 100.0, 1) if total_weight > 0 else 0.0
    missing_df = pd.DataFrame(missing_rows)
    if not missing_df.empty:
        missing_df = missing_df.sort_values(by="demand_pct", ascending=False).reset_index(drop=True)

    return SkillGapResult(
        total_matching_jobs=total_matching_jobs,
        matched_skills=matched,
        missing_skills=missing_df,
        market_readiness_score=score,
    )


def analyze_candidate_skill_gap(
    candidate_skills: List[str],
    roles: Optional[List[str]] = None,
    regions: Optional[List[str]] = None,
    source_types: Optional[List[str]] = None,
) -> SkillGapResult:
    """Query PostgreSQL demand for the selected filters and compute the candidate's skill gap."""
    where_sql, params = _build_filter_clause(roles, regions, source_types)
    count_sql = text(f"SELECT COUNT(*) FROM vw_job_postings_enriched WHERE {where_sql};")
    with get_engine().connect() as conn:
        total_jobs = int(conn.execute(count_sql, params).scalar_one() or 0)

    demand_df = get_top_skills(roles=roles, regions=regions, source_types=source_types, limit=50)
    return compute_skill_gap_from_demand(candidate_skills, demand_df, total_jobs)
