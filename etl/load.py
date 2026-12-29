"""Idempotent PostgreSQL loader for cleaned job postings and extracted skills."""

from typing import Any, Dict, Tuple

import pandas as pd
from sqlalchemy import text

from config.logger import get_logger
from database.connection import get_connection
from nlp.skill_dictionary import get_skill_catalog_rows
from nlp.skill_extractor import SkillExtractor

logger = get_logger(__name__)


def _none_if_na(value: Any) -> Any:
    """Convert Pandas NaN/NaT values to Python None for clean PostgreSQL NULL binding."""
    if value is None or pd.isna(value):
        return None
    return value


def upsert_data_source(
    source_name: str,
    source_type: str,
    license_name: str | None = None,
    source_url: str | None = None,
    description: str | None = None,
) -> int:
    """Register or retrieve a data_sources.source_id."""
    sql = text(
        """
        INSERT INTO data_sources (source_name, source_type, license_name, source_url, description)
        VALUES (:source_name, :source_type, :license_name, :source_url, :description)
        ON CONFLICT (source_name) DO UPDATE
            SET source_type = EXCLUDED.source_type,
                license_name = COALESCE(EXCLUDED.license_name, data_sources.license_name),
                source_url = COALESCE(EXCLUDED.source_url, data_sources.source_url)
        RETURNING source_id;
        """
    )
    with get_connection() as conn:
        return conn.execute(
            sql,
            {
                "source_name": source_name,
                "source_type": source_type,
                "license_name": license_name,
                "source_url": source_url,
                "description": description,
            },
        ).scalar_one()


def seed_skills_catalog() -> Dict[str, int]:
    """Ensure all skills from skill_dictionary exist in skills_catalog and return name->id map."""
    rows = get_skill_catalog_rows()
    upsert_sql = text(
        """
        INSERT INTO skills_catalog (skill_name, skill_category, is_technical)
        VALUES (:skill_name, :skill_category, :is_technical)
        ON CONFLICT (skill_name) DO UPDATE
            SET skill_category = EXCLUDED.skill_category,
                is_technical = EXCLUDED.is_technical;
        """
    )
    with get_connection() as conn:
        for row in rows:
            conn.execute(upsert_sql, row)
        result = conn.execute(text("SELECT skill_id, skill_name FROM skills_catalog")).all()
    return {name: sid for sid, name in result}


def load_postings_and_skills(
    df: pd.DataFrame,
    source_id: int,
    extractor: SkillExtractor | None = None,
) -> Tuple[int, int]:
    """Insert cleaned job postings and extracted skills idempotently. Returns (inserted, skipped)."""
    if df.empty:
        return 0, 0

    extractor = extractor or SkillExtractor()
    skill_map = seed_skills_catalog()

    inserted_count = 0
    skipped_count = 0

    with get_connection() as conn:
        role_rows = conn.execute(text("SELECT role_id, role_name FROM job_roles")).all()
        role_map = {name: rid for rid, name in role_rows}

        company_sql = text(
            """
            INSERT INTO companies (company_name, normalized_name)
            VALUES (:company_name, :normalized_name)
            ON CONFLICT (normalized_name) DO UPDATE SET company_name = EXCLUDED.company_name
            RETURNING company_id;
            """
        )
        location_sql = text(
            """
            INSERT INTO locations (raw_location, city, state, country, target_region, is_remote)
            VALUES (:raw_location, :city, :state, :country, :target_region, :is_remote)
            ON CONFLICT (raw_location) DO UPDATE SET target_region = EXCLUDED.target_region
            RETURNING location_id;
            """
        )
        posting_sql = text(
            """
            INSERT INTO job_postings (
                source_id, company_id, location_id, role_id, external_job_id, content_hash,
                raw_title, clean_title, description_clean, experience_raw,
                experience_min_years, experience_max_years, employment_type, seniority_level,
                is_entry_level, salary_raw, salary_min_inr, salary_max_inr,
                salary_annual_avg_inr, salary_currency, salary_period, is_salary_disclosed,
                posted_date, job_url
            )
            VALUES (
                :source_id, :company_id, :location_id, :role_id, :external_job_id, :content_hash,
                :raw_title, :clean_title, :description_clean, :experience_raw,
                :experience_min_years, :experience_max_years, :employment_type, :seniority_level,
                :is_entry_level, :salary_raw, :salary_min_inr, :salary_max_inr,
                :salary_annual_avg_inr, :salary_currency, :salary_period, :is_salary_disclosed,
                :posted_date, :job_url
            )
            ON CONFLICT DO NOTHING
            RETURNING job_id;
            """
        )
        job_skill_sql = text(
            """
            INSERT INTO job_skills (job_id, skill_id, extraction_method)
            VALUES (:job_id, :skill_id, 'regex')
            ON CONFLICT (job_id, skill_id) DO NOTHING;
            """
        )

        for _, row in df.iterrows():
            role_id = role_map.get(row["role_name"])
            if role_id is None:
                skipped_count += 1
                continue

            company_id = conn.execute(
                company_sql,
                {
                    "company_name": row["company_name"],
                    "normalized_name": row["normalized_company"],
                },
            ).scalar_one()

            location_id = conn.execute(
                location_sql,
                {
                    "raw_location": row["raw_location"],
                    "city": row["city"],
                    "state": row["state"],
                    "country": row["country"],
                    "target_region": row["target_region"],
                    "is_remote": bool(row["is_remote"]),
                },
            ).scalar_one()

            job_id = conn.execute(
                posting_sql,
                {
                    "source_id": source_id,
                    "company_id": company_id,
                    "location_id": location_id,
                    "role_id": role_id,
                    "external_job_id": _none_if_na(row["external_job_id"]),
                    "content_hash": row["content_hash"],
                    "raw_title": row["raw_title"],
                    "clean_title": row["clean_title"],
                    "description_clean": row["description_clean"],
                    "experience_raw": _none_if_na(row["experience_raw"]),
                    "experience_min_years": _none_if_na(row["experience_min_years"]),
                    "experience_max_years": _none_if_na(row["experience_max_years"]),
                    "employment_type": _none_if_na(row["employment_type"]),
                    "seniority_level": _none_if_na(row["seniority_level"]),
                    "is_entry_level": bool(row["is_entry_level"]),
                    "salary_raw": _none_if_na(row["salary_raw"]),
                    "salary_min_inr": _none_if_na(row["salary_min_inr"]),
                    "salary_max_inr": _none_if_na(row["salary_max_inr"]),
                    "salary_annual_avg_inr": _none_if_na(row["salary_annual_avg_inr"]),
                    "salary_currency": _none_if_na(row["salary_currency"]),
                    "salary_period": row["salary_period"],
                    "is_salary_disclosed": bool(row["is_salary_disclosed"]),
                    "posted_date": _none_if_na(row["posted_date"]),
                    "job_url": _none_if_na(row["job_url"]),
                },
            ).scalar_one_or_none()

            if job_id is None:
                skipped_count += 1
                continue

            inserted_count += 1
            for skill_name in extractor.extract(row["description_clean"]):
                skill_id = skill_map.get(skill_name)
                if skill_id:
                    conn.execute(job_skill_sql, {"job_id": job_id, "skill_id": skill_id})

    logger.info("Loaded %d new postings (%d duplicates/existing skipped).", inserted_count, skipped_count)
    return inserted_count, skipped_count
