# Data Dictionary

| Field / Metric | Type | Definition & Integrity Rule |
| :--- | :--- | :--- |
| `source_type` | `VARCHAR(30)` | `'historical_dataset'` or `'live_api'`. Keeps historical snapshots separate from live feeds. |
| `target_region` | `VARCHAR(50)` | Canonical region: `Hyderabad`, `Bengaluru`, `Pune`, `Mumbai`, `Delhi NCR`, `Remote India`, or `Other India`. |
| `is_entry_level` | `BOOLEAN` | `TRUE` if `experience_min_years <= 2` or title contains Intern, Trainee, Junior, Fresher, or Entry. |
| `salary_annual_avg_inr` | `NUMERIC(14,2)` | Annualized midpoint in INR. `NULL` whenever salary is undisclosed or unparseable. |
| `is_salary_disclosed` | `BOOLEAN` | `TRUE` only when explicit compensation was parsed from the source record. |
| `content_hash` | `CHAR(64)` | SHA-256 of normalized `(company, title, region, description[:300])` for deduplication. |
| `Market Readiness Score` | `FLOAT (%)` | Weighted skill-match percentage against filtered postings. **Not** a hiring probability. |
