"""SQL-backed salary intelligence queries (never imputes or fabricates missing salaries)."""

from typing import List, Optional

import pandas as pd
from sqlalchemy import text

from analytics.market_analysis import _build_filter_clause
from database.connection import get_engine


def get_disclosed_salaries(
    roles: Optional[List[str]] = None,
    regions: Optional[List[str]] = None,
    source_types: Optional[List[str]] = None,
) -> pd.DataFrame:
    """Return only postings with explicitly disclosed, valid annual-equivalent INR salaries."""
    where_sql, params = _build_filter_clause(roles, regions, source_types)
    sql = text(
        f"""
        SELECT
            role_name,
            target_region,
            company_name,
            experience_min_years,
            experience_max_years,
            salary_min_inr,
            salary_max_inr,
            salary_annual_avg_inr,
            salary_currency,
            salary_period
        FROM vw_job_postings_enriched
        WHERE {where_sql}
          AND is_salary_disclosed = TRUE
          AND salary_annual_avg_inr IS NOT NULL;
        """
    )
    return pd.read_sql(sql, get_engine(), params=params)


def get_salary_summary_by_role(
    roles: Optional[List[str]] = None,
    regions: Optional[List[str]] = None,
    source_types: Optional[List[str]] = None,
) -> pd.DataFrame:
    """Compute sample size, min, median, average, and max annual INR salary by role."""
    df = get_disclosed_salaries(roles=roles, regions=regions, source_types=source_types)
    if df.empty:
        return pd.DataFrame(
            columns=["role_name", "sample_size", "min_lpa", "median_lpa", "avg_lpa", "max_lpa"]
        )

    grouped = (
        df.groupby("role_name")["salary_annual_avg_inr"]
        .agg(
            sample_size="count",
            min_inr="min",
            median_inr="median",
            avg_inr="mean",
            max_inr="max",
        )
        .reset_index()
    )
    for col in ("min", "median", "avg", "max"):
        grouped[f"{col}_lpa"] = (grouped[f"{col}_inr"] / 100_000.0).round(2)
    return grouped[["role_name", "sample_size", "min_lpa", "median_lpa", "avg_lpa", "max_lpa"]].sort_values(
        by="sample_size", ascending=False
    )


def get_salary_summary_by_region(
    roles: Optional[List[str]] = None,
    regions: Optional[List[str]] = None,
    source_types: Optional[List[str]] = None,
) -> pd.DataFrame:
    """Compute sample size, min, median, average, and max annual INR salary by region."""
    df = get_disclosed_salaries(roles=roles, regions=regions, source_types=source_types)
    if df.empty:
        return pd.DataFrame(
            columns=["target_region", "sample_size", "min_lpa", "median_lpa", "avg_lpa", "max_lpa"]
        )

    grouped = (
        df.groupby("target_region")["salary_annual_avg_inr"]
        .agg(
            sample_size="count",
            min_inr="min",
            median_inr="median",
            avg_inr="mean",
            max_inr="max",
        )
        .reset_index()
    )
    for col in ("min", "median", "avg", "max"):
        grouped[f"{col}_lpa"] = (grouped[f"{col}_inr"] / 100_000.0).round(2)
    return grouped[["target_region", "sample_size", "min_lpa", "median_lpa", "avg_lpa", "max_lpa"]].sort_values(
        by="sample_size", ascending=False
    )
