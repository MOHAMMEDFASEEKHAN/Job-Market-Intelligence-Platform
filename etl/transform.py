"""Transform, validate, deduplicate, and standardize raw job postings."""

import hashlib
import html
import re
from dataclasses import dataclass
from datetime import date
from typing import Optional, Tuple

import pandas as pd

from config.logger import get_logger

logger = get_logger(__name__)

# Ordered from most specific to most general so 'Junior Data Analyst' matches before 'Data Analyst'
ROLE_PATTERNS = [
    ("Data Analytics Intern", re.compile(r"\bdata\s+analytics?\s+intern(ship)?\b", re.I)),
    ("Data Analytics Trainee", re.compile(r"\bdata\s+analytics?\s+trainee\b", re.I)),
    ("Junior Data Analyst", re.compile(r"\b(junior|jr\.?|entry[- ]level|associate)\s+data\s+analyst\b", re.I)),
    ("BI Analyst", re.compile(r"\b(business\s+intelligence|bi)\s+analyst\b", re.I)),
    ("Business Analyst", re.compile(r"\bbusiness\s+analyst\b", re.I)),
    ("Data Analyst", re.compile(r"\bdata\s+analyst\b", re.I)),
]

REGION_RULES = [
    ("Bengaluru", re.compile(r"\b(bengaluru|bangalore)\b", re.I)),
    ("Hyderabad", re.compile(r"\b(hyderabad|secunderabad)\b", re.I)),
    ("Pune", re.compile(r"\bpune\b", re.I)),
    ("Mumbai", re.compile(r"\b(mumbai|navi\s+mumbai|thane)\b", re.I)),
    ("Delhi NCR", re.compile(r"\b(delhi|new\s+delhi|ncr|gurgaon|gurugram|noida|faridabad|ghaziabad)\b", re.I)),
    ("Remote India", re.compile(r"\b(remote|work\s+from\s+home|wfh)\b", re.I)),
]


@dataclass
class ParsedSalary:
    """Structured salary output; missing/undisclosed values remain None."""

    min_inr: Optional[float]
    max_inr: Optional[float]
    annual_avg_inr: Optional[float]
    currency: Optional[str]
    period: str  # 'annual' | 'monthly' | 'stipend' | 'unknown'
    is_disclosed: bool


def clean_description(text: Optional[str]) -> str:
    """Strip HTML tags, unescape entities, and collapse excess whitespace."""
    if not text or not isinstance(text, str):
        return ""
    unescaped = html.unescape(text)
    no_tags = re.sub(r"<[^>]+>", " ", unescaped)
    return re.sub(r"\s+", " ", no_tags).strip()


def normalize_role(raw_title: Optional[str]) -> Optional[str]:
    """Map raw job title to one of the 6 target roles, or None if out of scope."""
    if not raw_title or not isinstance(raw_title, str):
        return None
    for canonical_role, pattern in ROLE_PATTERNS:
        if pattern.search(raw_title):
            return canonical_role
    return None


def _parse_bool_flag(value: Optional[object]) -> bool:
    """Parse boolean or string flags ('true', 'yes', '1') safely."""
    if isinstance(value, bool):
        return value
    if value is None:
        return False
    return str(value).strip().lower() in {"true", "1", "yes", "y"}


def normalize_location(raw_location: Optional[str], is_remote_flag: Optional[object] = None) -> dict:
    """Standardize Indian city/region names into target_region and remote flag."""
    raw = str(raw_location).strip() if raw_location else "India"
    is_remote = _parse_bool_flag(is_remote_flag)
    if re.search(r"\b(remote|work\s+from\s+home|wfh)\b", raw, re.I):
        is_remote = True

    target_region = "Other India"
    for region, pattern in REGION_RULES:
        if pattern.search(raw):
            target_region = region
            break

    if is_remote and target_region == "Other India":
        target_region = "Remote India"

    city = target_region if target_region not in ("Remote India", "Other India") else raw.split(",")[0].strip()[:100]
    return {
        "raw_location": raw[:255],
        "city": city[:100] if city else None,
        "state": None,
        "country": "India",
        "target_region": target_region,
        "is_remote": is_remote,
    }


def parse_experience(exp_raw: Optional[str], clean_title: str) -> Tuple[Optional[float], Optional[float], bool]:
    """Extract (min_years, max_years, is_entry_level) from experience text."""
    is_entry = bool(re.search(r"\b(intern|trainee|junior|jr\.?|fresher|entry)\b", clean_title, re.I))
    if not exp_raw or not isinstance(exp_raw, str):
        return None, None, is_entry

    match = re.search(r"(\d+(?:\.\d+)?)\s*(?:-|to)\s*(\d+(?:\.\d+)?)", exp_raw, re.I)
    if match:
        low, high = float(match.group(1)), float(match.group(2))
        if high < low:
            low, high = high, low
        return low, high, is_entry or (low <= 2.0)

    single = re.search(r"(\d+(?:\.\d+)?)\s*\+?\s*(?:yrs?|years?)", exp_raw, re.I)
    if single:
        val = float(single.group(1))
        return val, val, is_entry or (val <= 2.0)

    if re.search(r"\bfresher\b", exp_raw, re.I):
        return 0.0, 1.0, True

    return None, None, is_entry


def _parse_endpoint_inr(segment: str, default_lpa: bool, is_monthly_or_stipend: bool) -> Optional[float]:
    """Convert a single salary endpoint string into annualized INR according to its own unit."""
    cleaned = segment.replace(",", "").strip()
    num_match = re.search(r"\d+(?:\.\d+)?", cleaned)
    if not num_match:
        return None

    val = float(num_match.group(0))
    has_k = bool(re.search(r"\d\s*k\b", cleaned, re.I))
    has_lpa = bool(re.search(r"\b(lpa|lacs?|lakhs?)\b", cleaned, re.I))

    if has_k and val < 1000:
        val *= 1000.0

    if is_monthly_or_stipend:
        return round(val * 12.0, 2)

    if has_lpa or (default_lpa and not has_k and val < 1000):
        return round(val * 100_000.0, 2)

    return round(val, 2)


def parse_salary(salary_raw: Optional[str]) -> ParsedSalary:
    """Parse Indian salary strings (LPA, monthly, stipend, mixed-unit) into annual INR without guessing."""
    if not salary_raw or not isinstance(salary_raw, str):
        return ParsedSalary(None, None, None, None, "unknown", False)

    text = salary_raw.strip()
    if not text or re.search(r"not\s+disclosed|unpaid|na|n/a|confidential", text, re.I):
        return ParsedSalary(None, None, None, None, "unknown", False)

    is_lpa = bool(re.search(r"\b(lpa|lacs?|lakhs?)\b", text, re.I))
    is_monthly = bool(re.search(r"\b(month|pm|p\.m\.|/m)\b", text, re.I))
    is_stipend = bool(re.search(r"\bstipend\b", text, re.I))

    # Split range endpoints so each endpoint is interpreted by its own unit (e.g. '50,000-3 Lacs PA')
    parts = re.split(r"\s*(?:-|to)\s*", text, maxsplit=1, flags=re.I)
    if len(parts) == 2:
        # Check if the raw string has a single unit suffix at the end (e.g. '6-8 Lacs PA')
        right_has_lpa = bool(re.search(r"\b(lpa|lacs?|lakhs?)\b", parts[1], re.I))
        default_lpa = is_lpa and right_has_lpa
    else:
        default_lpa = is_lpa

    # If no unit keyword at all and values are small (<= 100), treat as LPA
    if not is_lpa and not is_monthly and not is_stipend:
        raw_nums = [float(n) for n in re.findall(r"\d+(?:\.\d+)?", text.replace(",", ""))]
        if raw_nums and max(raw_nums) <= 100:
            default_lpa = True

    parsed_vals = [
        v
        for v in (
            _parse_endpoint_inr(part, default_lpa=default_lpa, is_monthly_or_stipend=(is_monthly or is_stipend))
            for part in parts
        )
        if v is not None
    ]
    if not parsed_vals:
        return ParsedSalary(None, None, None, None, "unknown", False)

    min_inr = min(parsed_vals)
    max_inr = max(parsed_vals)
    avg_inr = round((min_inr + max_inr) / 2.0, 2)

    if is_stipend:
        period = "stipend"
    elif is_monthly:
        period = "monthly"
    else:
        period = "annual"

    return ParsedSalary(min_inr, max_inr, avg_inr, "INR", period, True)


def parse_posted_date(date_raw: Optional[str]) -> Optional[date]:
    """Parse explicit ISO or standard date strings; returns None for 1970-01-01 epoch sentinel or invalid dates."""
    if not date_raw or not isinstance(date_raw, str):
        return None
    parsed = pd.to_datetime(date_raw, errors="coerce")
    if pd.isna(parsed):
        return None
    result = parsed.date()
    if result == date(1970, 1, 1):
        return None
    return result


def compute_content_hash(company: str, clean_title: str, target_region: str, description: str) -> str:
    """Create a deterministic SHA-256 hash to prevent duplicate job ingestion."""
    key = f"{company.lower().strip()}|{clean_title.lower().strip()}|{target_region.lower()}|{description[:300].lower()}"
    return hashlib.sha256(key.encode("utf-8")).hexdigest()


def transform_dataframe(raw_df: pd.DataFrame) -> Tuple[pd.DataFrame, dict]:
    """Clean, filter to target roles, and deduplicate raw job records."""
    stats = {
        "records_fetched": len(raw_df),
        "skipped_non_target_role": 0,
        "skipped_empty_description": 0,
        "skipped_duplicates": 0,
    }

    if raw_df.empty:
        return pd.DataFrame(), stats

    cleaned_rows = []
    seen_hashes = set()

    for _, row in raw_df.iterrows():
        raw_title = str(row.get("raw_title") or "").strip()
        role_name = normalize_role(raw_title)
        if not role_name:
            stats["skipped_non_target_role"] += 1
            continue

        desc_clean = clean_description(row.get("description"))
        if not desc_clean:
            stats["skipped_empty_description"] += 1
            continue

        company_name = str(row.get("company_name") or "Undisclosed Company").strip()[:255]
        loc_info = normalize_location(row.get("raw_location"), row.get("is_remote_raw"))
        content_hash = compute_content_hash(company_name, raw_title, loc_info["target_region"], desc_clean)

        if content_hash in seen_hashes:
            stats["skipped_duplicates"] += 1
            continue
        seen_hashes.add(content_hash)

        exp_min, exp_max, is_entry = parse_experience(row.get("experience_raw"), raw_title)
        sal = parse_salary(row.get("salary_raw"))
        posted_dt = parse_posted_date(row.get("posted_date_raw"))

        cleaned_rows.append(
            {
                "external_job_id": str(row.get("external_job_id"))[:255] if row.get("external_job_id") else None,
                "content_hash": content_hash,
                "role_name": role_name,
                "raw_title": raw_title[:300],
                "clean_title": re.sub(r"\s+", " ", raw_title)[:300],
                "company_name": company_name,
                "normalized_company": re.sub(r"\s+", " ", company_name.lower()),
                "raw_location": loc_info["raw_location"],
                "city": loc_info["city"],
                "state": loc_info["state"],
                "country": loc_info["country"],
                "target_region": loc_info["target_region"],
                "is_remote": loc_info["is_remote"],
                "description_clean": desc_clean,
                "experience_raw": str(row.get("experience_raw"))[:100] if row.get("experience_raw") else None,
                "experience_min_years": exp_min,
                "experience_max_years": exp_max,
                "employment_type": str(row.get("employment_type"))[:50] if row.get("employment_type") else None,
                "seniority_level": str(row.get("seniority_level"))[:50] if row.get("seniority_level") else None,
                "is_entry_level": is_entry,
                "salary_raw": str(row.get("salary_raw"))[:200] if row.get("salary_raw") else None,
                "salary_min_inr": sal.min_inr,
                "salary_max_inr": sal.max_inr,
                "salary_annual_avg_inr": sal.annual_avg_inr,
                "salary_currency": sal.currency,
                "salary_period": sal.period,
                "is_salary_disclosed": sal.is_disclosed,
                "posted_date": posted_dt,
                "job_url": str(row.get("job_url")) if row.get("job_url") else None,
            }
        )

    logger.info(
        "Transformed %d valid postings (non-target=%d, empty-desc=%d, dups=%d)",
        len(cleaned_rows),
        stats["skipped_non_target_role"],
        stats["skipped_empty_description"],
        stats["skipped_duplicates"],
    )
    return pd.DataFrame(cleaned_rows), stats
