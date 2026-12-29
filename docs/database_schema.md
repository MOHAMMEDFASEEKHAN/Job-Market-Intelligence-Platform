# Database Schema Documentation

The PostgreSQL schema (`database/schema.sql`) uses 8 normalized tables:

1. **`data_sources`**: Tracks provenance (`source_name`, `source_type` = `historical_dataset` | `live_api`, `license_name`, `source_url`).
2. **`companies`**: Normalized company names (`normalized_name` UNIQUE).
3. **`locations`**: Standardized Indian target regions (`target_region`, `city`, `is_remote`).
4. **`job_roles`**: Seeded with the 6 target roles (`Data Analyst`, `Junior Data Analyst`, `BI Analyst`, `Business Analyst`, `Data Analytics Intern`, `Data Analytics Trainee`).
5. **`job_postings`**: Core fact table with `content_hash` UNIQUE constraint, experience bounds, salary bounds, and `is_salary_disclosed` flag.
6. **`skills_catalog`**: Canonical skills grouped into `Technical`, `Data & Analytics`, and `Soft & Additional`.
7. **`job_skills`**: Many-to-many bridge `(job_id, skill_id)` recording `extraction_method`.
8. **`etl_runs`**: Pipeline audit log (`started_at`, `finished_at`, `status`, `records_fetched`, `records_valid`, `records_inserted`, `records_skipped`, `error_message`).
