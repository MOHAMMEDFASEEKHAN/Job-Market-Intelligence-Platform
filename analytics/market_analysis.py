"""SQL-backed market overview, location trends, and ETL metadata queries."""

from typing import Dict, List, Optional, Tuple

import pandas as pd
from sqlalchemy import text

from database.connection import get_engine


def _build_filter_clause(
    roles: Optional[List[str]] = None,
    regions: Optional[List[str]] = None,
    source_types: Optional[List[str]] = None,
) -> Tuple[str, dict]:
    """Build a parameterized SQL WHERE clause for dashboard filters."""
    clauses = ["1=1"]
    params: dict = {}
    if roles:
        clauses.append("role_name = ANY(:roles)")
        params["roles"] = roles
    if regions:
        clauses.append("target_region = ANY(:regions)")
        params["regions"] = regions
    if source_types:
        clauses.append("source_type = ANY(:source_types)")
        params["source_types"] = source_types
    return " AND ".join(clauses), params


def get_filter_options() -> Dict[str, List[str]]:
    """Return available roles, regions, and source types from the database."""
    engine = get_engine()
    with engine.connect() as conn:
        roles = [r[0] for r in conn.execute(text("SELECT role_name FROM job_roles ORDER BY role_id")).all()]
        regions = [
            r[0]
            for r in conn.execute(
                text("SELECT DISTINCT target_region FROM locations ORDER BY target_region")
            ).all()
        ]
        sources = [
            r[0]
            for r in conn.execute(
                text("SELECT DISTINCT source_type FROM data_sources ORDER BY source_type")
            ).all()
        ]
    return {"roles": roles, "regions": regions, "source_types": sources}


def get_latest_etl_status() -> Optional[dict]:
    """Return metadata for the most recent ETL execution."""
    sql = text(
        """
        SELECT er.run_id, ds.source_name, ds.source_type, ds.license_name,
               er.started_at, er.finished_at, er.status,
               er.records_fetched, er.records_valid, er.records_inserted, er.records_skipped
        FROM etl_runs er
        LEFT JOIN data_sources ds ON er.source_id = ds.source_id
        ORDER BY er.started_at DESC
        LIMIT 1;
        """
    )
    engine = get_engine()
    with engine.connect() as conn:
        row = conn.execute(sql).mappings().first()
    return dict(row) if row else None


def get_market_kpis(
    roles: Optional[List[str]] = None,
    regions: Optional[List[str]] = None,
    source_types: Optional[List[str]] = None,
) -> dict:
    """Compute top-level KPIs directly from vw_job_postings_enriched."""
    where_sql, params = _build_filter_clause(roles, regions, source_types)
    sql = text(
        f"""
        SELECT
            COUNT(*) AS total_postings,
            COUNT(DISTINCT company_name) AS unique_companies,
            COUNT(DISTINCT target_region) AS active_regions,
            ROUND(100.0 * AVG(CASE WHEN is_salary_disclosed THEN 1 ELSE 0 END), 1) AS salary_disclosed_pct,
            ROUND(100.0 * AVG(CASE WHEN is_remote THEN 1 ELSE 0 END), 1) AS remote_share_pct,
            ROUND(100.0 * AVG(CASE WHEN is_entry_level THEN 1 ELSE 0 END), 1) AS entry_level_pct
        FROM vw_job_postings_enriched
        WHERE {where_sql};
        """
    )
    engine = get_engine()
    with engine.connect() as conn:
        row = conn.execute(sql, params).mappings().first()
    return dict(row) if row else {
        "total_postings": 0,
        "unique_companies": 0,
        "active_regions": 0,
        "salary_disclosed_pct": 0.0,
        "remote_share_pct": 0.0,
        "entry_level_pct": 0.0,
    }


def get_role_distribution(
    roles: Optional[List[str]] = None,
    regions: Optional[List[str]] = None,
    source_types: Optional[List[str]] = None,
) -> pd.DataFrame:
    """Return job counts by target role."""
    where_sql, params = _build_filter_clause(roles, regions, source_types)
    sql = text(
        f"""
        SELECT role_name, COUNT(*) AS job_count
        FROM vw_job_postings_enriched
        WHERE {where_sql}
        GROUP BY role_name
        ORDER BY job_count DESC;
        """
    )
    return pd.read_sql(sql, get_engine(), params=params)


def get_location_distribution(
    roles: Optional[List[str]] = None,
    regions: Optional[List[str]] = None,
    source_types: Optional[List[str]] = None,
) -> pd.DataFrame:
    """Return job counts by Indian target region and remote status."""
    where_sql, params = _build_filter_clause(roles, regions, source_types)
    sql = text(
        f"""
        SELECT target_region, is_remote, COUNT(*) AS job_count
        FROM vw_job_postings_enriched
        WHERE {where_sql}
        GROUP BY target_region, is_remote
        ORDER BY job_count DESC;
        """
    )
    return pd.read_sql(sql, get_engine(), params=params)


def get_role_by_region_matrix(
    roles: Optional[List[str]] = None,
    regions: Optional[List[str]] = None,
    source_types: Optional[List[str]] = None,
) -> pd.DataFrame:
    """Return job counts grouped by target_region and role_name for heatmaps."""
    where_sql, params = _build_filter_clause(roles, regions, source_types)
    sql = text(
        f"""
        SELECT target_region, role_name, COUNT(*) AS job_count
        FROM vw_job_postings_enriched
        WHERE {where_sql}
        GROUP BY target_region, role_name
        ORDER BY target_region, job_count DESC;
        """
    )
    return pd.read_sql(sql, get_engine(), params=params)


def get_posting_trends(
    roles: Optional[List[str]] = None,
    regions: Optional[List[str]] = None,
    source_types: Optional[List[str]] = None,
) -> pd.DataFrame:
    """Return monthly posting counts where posted_date is available."""
    where_sql, params = _build_filter_clause(roles, regions, source_types)
    sql = text(
        f"""
        SELECT DATE_TRUNC('month', posted_date)::DATE AS month_start, COUNT(*) AS job_count
        FROM vw_job_postings_enriched
        WHERE {where_sql} AND posted_date IS NOT NULL
        GROUP BY DATE_TRUNC('month', posted_date)::DATE
        ORDER BY month_start;
        """
    )
    return pd.read_sql(sql, get_engine(), params=params)


def get_top_companies(
    roles: Optional[List[str]] = None,
    regions: Optional[List[str]] = None,
    source_types: Optional[List[str]] = None,
    limit: int = 10,
) -> pd.DataFrame:
    """Return top hiring companies excluding 'Undisclosed Company'."""
    where_sql, params = _build_filter_clause(roles, regions, source_types)
    params["limit"] = limit
    sql = text(
        f"""
        SELECT company_name, COUNT(*) AS job_count
        FROM vw_job_postings_enriched
        WHERE {where_sql}
          AND company_name IS NOT NULL
          AND company_name <> 'Undisclosed Company'
        GROUP BY company_name
        ORDER BY job_count DESC
        LIMIT :limit;
        """
    )
    return pd.read_sql(sql, get_engine(), params=params)
