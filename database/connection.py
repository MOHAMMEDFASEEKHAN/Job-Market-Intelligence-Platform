"""PostgreSQL database connection, health check, and schema initialization."""

from contextlib import contextmanager
from typing import Tuple

from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine
from sqlalchemy.exc import SQLAlchemyError

from config.logger import get_logger
from config.settings import SQL_SCHEMA_PATH, SQL_VIEWS_PATH, get_database_url

logger = get_logger(__name__)

_engine: Engine | None = None


def get_engine() -> Engine:
    """Return a singleton SQLAlchemy Engine for PostgreSQL."""
    global _engine
    if _engine is None:
        url = get_database_url()
        _engine = create_engine(url, pool_pre_ping=True, future=True)
    return _engine


@contextmanager
def get_connection():
    """Yield an active transactional SQLAlchemy connection."""
    engine = get_engine()
    with engine.begin() as conn:
        yield conn


def check_db_connection() -> Tuple[bool, str]:
    """Verify PostgreSQL connectivity. Returns (is_connected, status_message)."""
    try:
        engine = get_engine()
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        return True, "Connected to PostgreSQL"
    except SQLAlchemyError as exc:
        logger.error("PostgreSQL connection check failed: %s", exc)
        return False, f"Database connection failed: {exc}"


def init_database() -> None:
    """Execute schema.sql and views.sql idempotently to initialize the database."""
    engine = get_engine()
    schema_sql = SQL_SCHEMA_PATH.read_text(encoding="utf-8")
    views_sql = SQL_VIEWS_PATH.read_text(encoding="utf-8")

    with engine.begin() as conn:
        conn.exec_driver_sql(schema_sql)
        conn.exec_driver_sql(views_sql)

    logger.info("Database schema and analytical views initialized successfully.")
