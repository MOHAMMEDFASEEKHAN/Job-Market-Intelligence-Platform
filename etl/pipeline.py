"""End-to-end ETL orchestration with PostgreSQL etl_runs audit logging."""

import argparse
from pathlib import Path

from sqlalchemy import text

from config.logger import get_logger
from database.connection import get_connection, init_database
from etl.extract import extract_from_file
from etl.load import load_postings_and_skills, upsert_data_source
from etl.transform import transform_dataframe

logger = get_logger(__name__, log_file="etl.log")


def run_etl_pipeline(
    input_path: str | Path,
    source_name: str,
    source_type: str = "historical_dataset",
    license_name: str | None = None,
    source_url: str | None = None,
) -> dict:
    """Execute Extract -> Transform -> Load and record run metrics in etl_runs."""
    init_database()
    source_id = upsert_data_source(
        source_name=source_name,
        source_type=source_type,
        license_name=license_name,
        source_url=source_url,
    )

    with get_connection() as conn:
        run_id = conn.execute(
            text(
                "INSERT INTO etl_runs (source_id, status) VALUES (:sid, 'running') RETURNING run_id"
            ),
            {"sid": source_id},
        ).scalar_one()

    try:
        raw_df = extract_from_file(input_path)
        cleaned_df, transform_stats = transform_dataframe(raw_df)
        inserted, skipped_db = load_postings_and_skills(cleaned_df, source_id=source_id)

        total_skipped = (
            transform_stats["skipped_non_target_role"]
            + transform_stats["skipped_empty_description"]
            + transform_stats["skipped_duplicates"]
            + skipped_db
        )

        with get_connection() as conn:
            conn.execute(
                text(
                    """
                    UPDATE etl_runs
                    SET finished_at = NOW(),
                        status = 'success',
                        records_fetched = :fetched,
                        records_valid = :valid,
                        records_inserted = :inserted,
                        records_skipped = :skipped
                    WHERE run_id = :run_id
                    """
                ),
                {
                    "fetched": transform_stats["records_fetched"],
                    "valid": len(cleaned_df),
                    "inserted": inserted,
                    "skipped": total_skipped,
                    "run_id": run_id,
                },
            )

        summary = {
            "run_id": run_id,
            "status": "success",
            "records_fetched": transform_stats["records_fetched"],
            "records_valid": len(cleaned_df),
            "records_inserted": inserted,
            "records_skipped": total_skipped,
        }
        logger.info("ETL run %d completed: %s", run_id, summary)
        return summary

    except Exception as exc:
        logger.exception("ETL run %d failed: %s", run_id, exc)
        with get_connection() as conn:
            conn.execute(
                text(
                    """
                    UPDATE etl_runs
                    SET finished_at = NOW(),
                        status = 'failed',
                        error_message = :err
                    WHERE run_id = :run_id
                    """
                ),
                {"err": str(exc)[:1000], "run_id": run_id},
            )
        raise


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Run Job Market Intelligence ETL pipeline.")
    parser.add_argument("--input", required=True, help="Path to local CSV, JSON, or JSONL/LDJSON file.")
    parser.add_argument("--source-name", required=True, help="Identifier for the dataset source.")
    parser.add_argument(
        "--source-type",
        default="historical_dataset",
        choices=["historical_dataset", "live_api"],
        help="Distinguish historical datasets from live APIs.",
    )
    parser.add_argument("--license", default=None, help="License name (e.g., CC0, CC-BY-NC-4.0).")
    parser.add_argument("--url", default=None, help="Canonical dataset source URL.")
    args = parser.parse_args()

    result = run_etl_pipeline(
        input_path=args.input,
        source_name=args.source_name,
        source_type=args.source_type,
        license_name=args.license,
        source_url=args.url,
    )
    print(result)
