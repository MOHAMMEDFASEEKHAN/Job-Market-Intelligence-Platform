# Architecture Documentation

## 4-Layer Design
1. **Ingestion (`etl/extract.py`):** Reads `.csv`, `.json`, `.jsonl`, and `.ldjson` files and normalizes heterogeneous field names into a common schema.
2. **Transformation & NLP (`etl/transform.py`, `nlp/skill_extractor.py`):**
   - Maps raw titles to 6 canonical entry-level analytics roles.
   - Standardizes Indian cities into `Hyderabad`, `Bengaluru`, `Pune`, `Mumbai`, `Delhi NCR`, `Remote India`, or `Other India`.
   - Parses LPA, monthly, and stipend salaries into annual-equivalent INR while preserving `NULL` for undisclosed salaries.
   - Computes SHA-256 `content_hash` for idempotent deduplication.
   - Extracts skills with boundary-aware regular expressions.
3. **PostgreSQL Storage (`database/schema.sql`, `database/queries/views.sql`):** Stores normalized entities, many-to-many `job_skills`, and `etl_runs` audit logs.
4. **Presentation (`app.py`, `dashboard/pages/`, `analytics/`):** Serves interactive Plotly visualizations and downloadable Markdown reports.
