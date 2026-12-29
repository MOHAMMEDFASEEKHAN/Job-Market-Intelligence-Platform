"""Tests for ETL extraction, cleaning, salary parsing, and duplicate detection."""

import json
import pytest
import pandas as pd

from etl.extract import extract_from_file
from etl.transform import (
    clean_description,
    normalize_location,
    normalize_role,
    parse_experience,
    parse_posted_date,
    parse_salary,
    transform_dataframe,
)


def test_extract_csv_and_jsonl(tmp_path):
    csv_file = tmp_path / "sample.csv"
    csv_file.write_text(
        "Job Title,Company,Location,Description,Salary\n"
        "Data Analyst,Acme Corp,Bengaluru,SQL and Python required,5 - 7 LPA\n",
        encoding="utf-8",
    )
    df_csv = extract_from_file(csv_file)
    assert len(df_csv) == 1
    assert df_csv.iloc[0]["raw_title"] == "Data Analyst"

    jsonl_file = tmp_path / "sample.jsonl"
    jsonl_file.write_text(
        json.dumps({"title": "BI Analyst", "company": "Beta", "location": "Pune", "description": "Power BI"}) + "\n",
        encoding="utf-8",
    )
    df_jsonl = extract_from_file(jsonl_file)
    assert len(df_jsonl) == 1
    assert df_jsonl.iloc[0]["raw_title"] == "BI Analyst"


def test_extract_missing_file_raises():
    with pytest.raises(FileNotFoundError):
        extract_from_file("nonexistent_file.csv")


def test_normalize_role():
    assert normalize_role("Junior Data Analyst - Fresher") == "Junior Data Analyst"
    assert normalize_role("Business Intelligence Analyst") == "BI Analyst"
    assert normalize_role("Data Analytics Intern") == "Data Analytics Intern"
    assert normalize_role("Senior Java Backend Engineer") is None


def test_normalize_location():
    assert normalize_location("Bangalore, Karnataka")["target_region"] == "Bengaluru"
    assert normalize_location("Gurugram / Noida")["target_region"] == "Delhi NCR"
    remote_loc = normalize_location("Work from Home (India)")
    assert remote_loc["target_region"] == "Remote India"
    assert remote_loc["is_remote"] is True
    csv_remote = normalize_location("Pune", is_remote_flag="true")
    assert csv_remote["is_remote"] is True


def test_parse_salary_variants():
    mixed = parse_salary("50,000-3 Lacs PA")
    assert mixed.is_disclosed is True
    assert mixed.min_inr == 50000.0
    assert mixed.max_inr == 300000.0
    assert mixed.annual_avg_inr == 175000.0
    assert mixed.period == "annual"

    lpa = parse_salary("6-8 Lacs PA")
    assert lpa.is_disclosed is True
    assert lpa.min_inr == 600000.0
    assert lpa.max_inr == 800000.0
    assert lpa.period == "annual"

    high_lpa = parse_salary("30-45 Lacs PA")
    assert high_lpa.is_disclosed is True
    assert high_lpa.min_inr == 3000000.0
    assert high_lpa.max_inr == 4500000.0
    assert high_lpa.period == "annual"

    monthly = parse_salary("12,000/month")
    assert monthly.is_disclosed is True
    assert monthly.annual_avg_inr == 144000.0
    assert monthly.period == "monthly"

    missing = parse_salary("Not Disclosed by Recruiter")
    assert missing.is_disclosed is False
    assert missing.annual_avg_inr is None
    assert missing.period == "unknown"


def test_parse_experience():
    low, high, is_entry = parse_experience("0-2 Yrs", "Data Analyst")
    assert (low, high, is_entry) == (0.0, 2.0, True)


def test_parse_posted_date_handles_epoch_sentinel():
    from datetime import date

    assert parse_posted_date("1970-01-01 00:00:00") is None
    assert parse_posted_date("1970-01-01") is None
    assert parse_posted_date("2015-05-12 08:30:00") == date(2015, 5, 12)
    assert parse_posted_date("2024-12-23 06:51:32") == date(2024, 12, 23)
    assert parse_posted_date("not-a-date") is None


def test_transform_deduplicates_and_filters():
    raw = pd.DataFrame(
        [
            {
                "raw_title": "Data Analyst",
                "company_name": "Acme",
                "raw_location": "Hyderabad",
                "description": "<p>Need SQL and Python</p>",
            },
            {
                "raw_title": "Data Analyst",
                "company_name": "Acme",
                "raw_location": "Hyderabad",
                "description": "Need SQL and Python",
            },
            {
                "raw_title": "Data Analyst",
                "company_name": "Acme",
                "raw_location": "Hyderabad",
                "description": "   ",
            },
            {
                "raw_title": "HR Manager",
                "company_name": "Acme",
                "raw_location": "Mumbai",
                "description": "Hiring HR",
            },
        ]
    )
    cleaned, stats = transform_dataframe(raw)
    assert len(cleaned) == 1
    assert stats["skipped_duplicates"] == 1
    assert stats["skipped_empty_description"] == 1
    assert stats["skipped_non_target_role"] == 1
    assert clean_description("<p>Hello &amp; World</p>") == "Hello & World"
