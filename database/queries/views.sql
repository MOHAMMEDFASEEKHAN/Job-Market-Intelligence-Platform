-- =============================================================================
-- Analytical SQL Views for Dashboard Reporting
-- =============================================================================

-- 1. Enriched Job Postings View (joins dimensions cleanly for filtering)
CREATE OR REPLACE VIEW vw_job_postings_enriched AS
SELECT
    jp.job_id,
    ds.source_name,
    ds.source_type,
    ds.license_name,
    jr.role_name,
    jr.is_internship,
    c.company_name,
    l.city,
    l.target_region,
    l.is_remote,
    jp.raw_title,
    jp.clean_title,
    jp.experience_min_years,
    jp.experience_max_years,
    jp.is_entry_level,
    jp.employment_type,
    jp.seniority_level,
    jp.salary_min_inr,
    jp.salary_max_inr,
    jp.salary_annual_avg_inr,
    jp.salary_currency,
    jp.salary_period,
    jp.is_salary_disclosed,
    jp.posted_date,
    jp.job_url,
    jp.ingested_at
FROM job_postings jp
JOIN data_sources ds ON jp.source_id = ds.source_id
JOIN job_roles jr    ON jp.role_id = jr.role_id
LEFT JOIN companies c ON jp.company_id = c.company_id
LEFT JOIN locations l ON jp.location_id = l.location_id;

-- 2. Skills Demand Summary View
CREATE OR REPLACE VIEW vw_skill_demand AS
SELECT
    sc.skill_id,
    sc.skill_name,
    sc.skill_category,
    sc.is_technical,
    jr.role_name,
    l.target_region,
    ds.source_type,
    COUNT(DISTINCT js.job_id) AS job_count
FROM job_skills js
JOIN skills_catalog sc ON js.skill_id = sc.skill_id
JOIN job_postings jp   ON js.job_id = jp.job_id
JOIN job_roles jr      ON jp.role_id = jr.role_id
JOIN data_sources ds   ON jp.source_id = ds.source_id
LEFT JOIN locations l  ON jp.location_id = l.location_id
GROUP BY
    sc.skill_id,
    sc.skill_name,
    sc.skill_category,
    sc.is_technical,
    jr.role_name,
    l.target_region,
    ds.source_type;

-- 3. Disclosed Salary Summary by Role and Region (excludes NULL/undisclosed)
CREATE OR REPLACE VIEW vw_salary_summary AS
SELECT
    jr.role_name,
    l.target_region,
    jp.salary_period,
    jp.salary_currency,
    COUNT(*) AS sample_size,
    ROUND(MIN(jp.salary_annual_avg_inr), 2) AS min_annual_inr,
    ROUND(PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY jp.salary_annual_avg_inr)::NUMERIC, 2) AS median_annual_inr,
    ROUND(AVG(jp.salary_annual_avg_inr), 2) AS avg_annual_inr,
    ROUND(MAX(jp.salary_annual_avg_inr), 2) AS max_annual_inr
FROM job_postings jp
JOIN job_roles jr     ON jp.role_id = jr.role_id
LEFT JOIN locations l ON jp.location_id = l.location_id
WHERE jp.is_salary_disclosed = TRUE
  AND jp.salary_annual_avg_inr IS NOT NULL
GROUP BY jr.role_name, l.target_region, jp.salary_period, jp.salary_currency;
