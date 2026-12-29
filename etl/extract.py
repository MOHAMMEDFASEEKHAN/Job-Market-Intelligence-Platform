"""Extract raw job postings from local CSV, JSON, or JSONL/LDJSON files."""

import json
from pathlib import Path
from typing import Dict, List

import pandas as pd

from config.logger import get_logger

logger = get_logger(__name__)

# Canonical column mapping from common Indian job dataset schemas
COLUMN_ALIASES: Dict[str, List[str]] = {
    "external_job_id": ["jobId", "job_id", "uniq_id", "Uniq Id", "id"],
    "raw_title": ["title", "jobTitle", "job_title", "Job Title", "Job Role"],
    "company_name": ["companyName", "company_name", "company", "Company"],
    "raw_location": ["location", "Location", "city", "job_location"],
    "description": ["jobDescription", "job_description", "description", "Description"],
    "experience_raw": ["experience", "Experience", "Job Experience Required", "experienceText"],
    "salary_raw": ["salary", "Salary", "Job Salary", "Salary per annual", "salaryText"],
    "posted_date_raw": ["postedDate", "post_date", "posted_date", "Posted on", "createdDate"],
    "job_url": ["jdURL", "url", "job_url", "Apply link", "apply_url"],
    "employment_type": ["jobType", "job_type", "Job Type", "employment_type"],
    "seniority_level": ["seniority_level", "seniority"],
    "is_remote_raw": ["is_remote", "workFromHome", "remote"],
}


def _pick_first_present(row: dict, candidates: List[str]):
    """Return the first non-empty value found among candidate field names."""
    for key in candidates:
        if key in row and row[key] is not None and str(row[key]).strip() != "":
            return row[key]
    return None


def _normalize_raw_record(record: dict) -> dict:
    """Map heterogeneous source keys into a unified raw dictionary."""
    normalized = {
        target: _pick_first_present(record, aliases)
        for target, aliases in COLUMN_ALIASES.items()
    }

    # Handle Naukri JSONL nested 'placeholders' list (e.g. location/salary/experience)
    placeholders = record.get("placeholders")
    if isinstance(placeholders, list):
        for item in placeholders:
            if not isinstance(item, dict):
                continue
            ptype = str(item.get("type", "")).lower()
            label = item.get("label")
            if not label:
                continue
            if ptype == "location" and not normalized["raw_location"]:
                normalized["raw_location"] = label
            elif ptype == "salary" and not normalized["salary_raw"]:
                normalized["salary_raw"] = label
            elif ptype == "experience" and not normalized["experience_raw"]:
                normalized["experience_raw"] = label

    return normalized


def extract_from_file(file_path: str | Path) -> pd.DataFrame:
    """Read a CSV, JSON, or JSONL/LDJSON file into a standardized raw DataFrame."""
    path = Path(file_path)
    if not path.exists():
        raise FileNotFoundError(f"Dataset file not found: {path}")

    suffix = path.suffix.lower()
    raw_records: List[dict] = []

    if suffix == ".csv":
        df = pd.read_csv(path, dtype=str, keep_default_na=False)
        raw_records = df.to_dict(orient="records")
    elif suffix in {".jsonl", ".ldjson"}:
        with path.open("r", encoding="utf-8") as fh:
            for line_num, line in enumerate(fh, start=1):
                stripped = line.strip()
                if not stripped:
                    continue
                try:
                    raw_records.append(json.loads(stripped))
                except json.JSONDecodeError as exc:
                    logger.warning("Skipping malformed JSON at line %d: %s", line_num, exc)
    elif suffix == ".json":
        with path.open("r", encoding="utf-8") as fh:
            payload = json.load(fh)
            if isinstance(payload, list):
                raw_records = payload
            elif isinstance(payload, dict) and "data" in payload:
                raw_records = payload["data"]
            else:
                raise ValueError("Unsupported JSON root structure; expected list or {'data': [...]}.")
    else:
        raise ValueError(f"Unsupported file format '{suffix}'. Use .csv, .json, .jsonl, or .ldjson.")

    normalized_rows = [_normalize_raw_record(r) for r in raw_records]
    logger.info("Extracted %d raw records from %s", len(normalized_rows), path.name)
    return pd.DataFrame(normalized_rows)
