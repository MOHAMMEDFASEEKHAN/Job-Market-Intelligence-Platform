"""Application configuration loaded from environment variables."""

import os
from pathlib import Path
from urllib.parse import quote_plus

from dotenv import load_dotenv

# Base project directory
BASE_DIR = Path(__file__).resolve().parent.parent

# Load .env file if present (never commit real .env to Git)
load_dotenv(BASE_DIR / ".env")

# Directory paths
DATA_RAW_DIR = BASE_DIR / "data" / "raw"
DATA_PROCESSED_DIR = BASE_DIR / "data" / "processed"
LOGS_DIR = BASE_DIR / "logs"
REPORTS_DIR = BASE_DIR / "reports"
SQL_SCHEMA_PATH = BASE_DIR / "database" / "schema.sql"
SQL_VIEWS_PATH = BASE_DIR / "database" / "queries" / "views.sql"

# Ensure local runtime directories exist
for _dir in (DATA_RAW_DIR, DATA_PROCESSED_DIR, LOGS_DIR, REPORTS_DIR):
    _dir.mkdir(parents=True, exist_ok=True)

# Application settings
APP_ENV = os.getenv("APP_ENV", "development")
LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO").upper()

# Target job roles and locations for India-focused analytics
TARGET_ROLES = [
    "Data Analyst",
    "Junior Data Analyst",
    "BI Analyst",
    "Business Analyst",
    "Data Analytics Intern",
    "Data Analytics Trainee",
]

TARGET_LOCATIONS = [
    "Hyderabad",
    "Bengaluru",
    "Pune",
    "Mumbai",
    "Delhi NCR",
    "Remote India",
]


def _normalize_postgres_url(url: str) -> str:
    """Ensure postgres:// and postgresql:// URLs explicitly use the psycopg2 driver."""
    if url.startswith("postgres://"):
        return "postgresql+psycopg2://" + url[len("postgres://") :]
    if url.startswith("postgresql://"):
        return "postgresql+psycopg2://" + url[len("postgresql://") :]
    return url


def get_database_url() -> str:
    """Return the PostgreSQL SQLAlchemy connection URL from environment variables."""
    explicit_url = os.getenv("DATABASE_URL", "").strip()
    if explicit_url:
        return _normalize_postgres_url(explicit_url)

    host = os.getenv("DB_HOST", "localhost")
    port = os.getenv("DB_PORT", "5432")
    name = os.getenv("DB_NAME", "job_market_intelligence")
    user = os.getenv("DB_USER", "postgres")
    password = quote_plus(os.getenv("DB_PASSWORD", ""))

    return f"postgresql+psycopg2://{user}:{password}@{host}:{port}/{name}"
