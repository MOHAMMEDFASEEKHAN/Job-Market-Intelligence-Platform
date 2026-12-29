"""Tests for skill gap calculations, report generation, and DB failure handling."""

from pathlib import Path
import pandas as pd

from analytics.report_generator import build_career_intelligence_markdown
from analytics.skill_analysis import compute_skill_gap_from_demand
from database.connection import check_db_connection


def test_compute_skill_gap_from_demand():
    demand_df = pd.DataFrame(
        [
            {"skill_name": "SQL", "skill_category": "Technical", "job_count": 80, "demand_pct": 80.0},
            {"skill_name": "Power BI", "skill_category": "Technical", "job_count": 60, "demand_pct": 60.0},
            {"skill_name": "Python", "skill_category": "Technical", "job_count": 60, "demand_pct": 60.0},
        ]
    )
    result = compute_skill_gap_from_demand(["SQL", "Power BI"], demand_df, total_matching_jobs=100)
    assert result.matched_skills == ["SQL", "Power BI"]
    assert list(result.missing_skills["skill_name"]) == ["Python"]
    # (80 + 60) / (80 + 60 + 60) * 100 = 70.0%
    assert result.market_readiness_score == 70.0


def test_compute_skill_gap_empty_dataset():
    empty_df = pd.DataFrame(columns=["skill_name", "skill_category", "job_count", "demand_pct"])
    result = compute_skill_gap_from_demand(["SQL"], empty_df, total_matching_jobs=0)
    assert result.total_matching_jobs == 0
    assert result.market_readiness_score == 0.0
    assert result.missing_skills.empty


def test_build_career_intelligence_markdown():
    kpis = {"total_postings": 100, "unique_companies": 40, "entry_level_pct": 75.0, "remote_share_pct": 20.0, "salary_disclosed_pct": 10.0}
    skills_df = pd.DataFrame([{"skill_name": "SQL", "skill_category": "Technical", "job_count": 80, "demand_pct": 80.0}])
    loc_df = pd.DataFrame([{"target_region": "Bengaluru", "is_remote": False, "job_count": 50}])
    sal_df = pd.DataFrame()

    md = build_career_intelligence_markdown(kpis, skills_df, loc_df, sal_df)
    assert "Career Intelligence Report" in md
    assert "SQL" in md
    assert "Bengaluru" in md
    assert "No disclosed salary records available" in md


def test_db_connection_failure_returns_graceful_status(monkeypatch):
    import database.connection as db_conn

    monkeypatch.setattr(db_conn, "_engine", None)
    monkeypatch.setenv("DATABASE_URL", "postgresql+psycopg2://invalid:invalid@127.0.0.1:59999/nonexistent")
    ok, msg = check_db_connection()
    assert ok is False
    assert "Database connection failed" in msg


def test_streamlit_entrypoint_compiles():
    app_source = Path("app.py").read_text(encoding="utf-8")
    compile(app_source, "app.py", "exec")


def test_get_database_url_normalizes_schemes(monkeypatch):
    from config.settings import get_database_url

    monkeypatch.setenv("DATABASE_URL", "postgres://user:pass@ep-demo.neon.tech/neondb?sslmode=require")
    assert get_database_url() == "postgresql+psycopg2://user:pass@ep-demo.neon.tech/neondb?sslmode=require"

    monkeypatch.setenv("DATABASE_URL", "postgresql://user:pass@ep-demo.neon.tech/neondb?sslmode=require")
    assert get_database_url() == "postgresql+psycopg2://user:pass@ep-demo.neon.tech/neondb?sslmode=require"

    monkeypatch.setenv("DATABASE_URL", "postgresql+psycopg2://user:pass@localhost:5432/db")
    assert get_database_url() == "postgresql+psycopg2://user:pass@localhost:5432/db"
