-- =============================================================================
-- Job Market Intelligence Platform - Normalized PostgreSQL Schema (3NF)
-- =============================================================================

-- 1. Data Sources (provenance & historical vs. live distinction)
CREATE TABLE IF NOT EXISTS data_sources (
    source_id       SERIAL PRIMARY KEY,
    source_name     VARCHAR(150) NOT NULL UNIQUE,
    source_type     VARCHAR(30)  NOT NULL CHECK (source_type IN ('historical_dataset', 'live_api')),
    license_name    VARCHAR(100),
    source_url      TEXT,
    description     TEXT,
    created_at      TIMESTAMPTZ  NOT NULL DEFAULT NOW()
);

-- 2. Companies (normalized hiring organizations)
CREATE TABLE IF NOT EXISTS companies (
    company_id      SERIAL PRIMARY KEY,
    company_name    VARCHAR(255) NOT NULL,
    normalized_name VARCHAR(255) NOT NULL UNIQUE,
    industry        VARCHAR(150),
    created_at      TIMESTAMPTZ  NOT NULL DEFAULT NOW()
);

-- 3. Locations (standardized Indian target regions & remote indicator)
CREATE TABLE IF NOT EXISTS locations (
    location_id     SERIAL PRIMARY KEY,
    raw_location    VARCHAR(255) NOT NULL UNIQUE,
    city            VARCHAR(100),
    state           VARCHAR(100),
    country         VARCHAR(100) NOT NULL DEFAULT 'India',
    target_region   VARCHAR(50)  NOT NULL CHECK (
                        target_region IN (
                            'Hyderabad', 'Bengaluru', 'Pune',
                            'Mumbai', 'Delhi NCR', 'Remote India', 'Other India'
                        )
                    ),
    is_remote       BOOLEAN      NOT NULL DEFAULT FALSE
);

-- 4. Job Roles (the 6 target entry-level analytics roles)
CREATE TABLE IF NOT EXISTS job_roles (
    role_id         SERIAL PRIMARY KEY,
    role_name       VARCHAR(100) NOT NULL UNIQUE,
    is_internship   BOOLEAN      NOT NULL DEFAULT FALSE
);

-- Seed canonical target roles idempotently
INSERT INTO job_roles (role_name, is_internship) VALUES
    ('Data Analyst', FALSE),
    ('Junior Data Analyst', FALSE),
    ('BI Analyst', FALSE),
    ('Business Analyst', FALSE),
    ('Data Analytics Intern', TRUE),
    ('Data Analytics Trainee', TRUE)
ON CONFLICT (role_name) DO NOTHING;

-- 5. Job Postings (core fact table)
CREATE TABLE IF NOT EXISTS job_postings (
    job_id                  SERIAL PRIMARY KEY,
    source_id               INTEGER      NOT NULL REFERENCES data_sources(source_id) ON DELETE RESTRICT,
    company_id              INTEGER      REFERENCES companies(company_id) ON DELETE SET NULL,
    location_id             INTEGER      REFERENCES locations(location_id) ON DELETE SET NULL,
    role_id                 INTEGER      NOT NULL REFERENCES job_roles(role_id) ON DELETE RESTRICT,
    external_job_id         VARCHAR(255),
    content_hash            CHAR(64)     NOT NULL UNIQUE,
    raw_title               VARCHAR(300) NOT NULL,
    clean_title             VARCHAR(300) NOT NULL,
    description_clean       TEXT         NOT NULL,
    experience_raw          VARCHAR(100),
    experience_min_years    NUMERIC(4,1) CHECK (experience_min_years >= 0),
    experience_max_years    NUMERIC(4,1) CHECK (experience_max_years >= 0),
    employment_type         VARCHAR(50),
    seniority_level         VARCHAR(50),
    is_entry_level          BOOLEAN      NOT NULL DEFAULT FALSE,
    salary_raw              VARCHAR(200),
    salary_min_inr          NUMERIC(14,2) CHECK (salary_min_inr >= 0),
    salary_max_inr          NUMERIC(14,2) CHECK (salary_max_inr >= 0),
    salary_annual_avg_inr   NUMERIC(14,2) CHECK (salary_annual_avg_inr >= 0),
    salary_currency         VARCHAR(10),
    salary_period           VARCHAR(20)  NOT NULL DEFAULT 'unknown'
                            CHECK (salary_period IN ('annual', 'monthly', 'stipend', 'unknown')),
    is_salary_disclosed     BOOLEAN      NOT NULL DEFAULT FALSE,
    posted_date             DATE,
    job_url                 TEXT,
    ingested_at             TIMESTAMPTZ  NOT NULL DEFAULT NOW(),
    CONSTRAINT uq_source_external_id UNIQUE (source_id, external_job_id),
    CONSTRAINT chk_salary_bounds CHECK (
        salary_min_inr IS NULL OR salary_max_inr IS NULL OR salary_max_inr >= salary_min_inr
    ),
    CONSTRAINT chk_exp_bounds CHECK (
        experience_min_years IS NULL OR experience_max_years IS NULL OR experience_max_years >= experience_min_years
    )
);

-- 6. Skills Catalog (normalized skill taxonomy)
CREATE TABLE IF NOT EXISTS skills_catalog (
    skill_id        SERIAL PRIMARY KEY,
    skill_name      VARCHAR(100) NOT NULL UNIQUE,
    skill_category  VARCHAR(50)  NOT NULL CHECK (
                        skill_category IN ('Technical', 'Data & Analytics', 'Soft & Additional')
                    ),
    is_technical    BOOLEAN      NOT NULL DEFAULT TRUE
);

-- 7. Job Skills (many-to-many bridge between postings and extracted skills)
CREATE TABLE IF NOT EXISTS job_skills (
    job_id              INTEGER     NOT NULL REFERENCES job_postings(job_id) ON DELETE CASCADE,
    skill_id            INTEGER     NOT NULL REFERENCES skills_catalog(skill_id) ON DELETE CASCADE,
    extraction_method   VARCHAR(30) NOT NULL DEFAULT 'regex'
                        CHECK (extraction_method IN ('regex', 'phrase_matcher', 'manual_audit')),
    extracted_at        TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    PRIMARY KEY (job_id, skill_id)
);

-- 8. ETL Runs (audit log for pipeline execution & data lineage)
CREATE TABLE IF NOT EXISTS etl_runs (
    run_id              SERIAL PRIMARY KEY,
    source_id           INTEGER      REFERENCES data_sources(source_id) ON DELETE SET NULL,
    started_at          TIMESTAMPTZ  NOT NULL DEFAULT NOW(),
    finished_at         TIMESTAMPTZ,
    status              VARCHAR(30)  NOT NULL CHECK (status IN ('running', 'success', 'failed')),
    records_fetched     INTEGER      NOT NULL DEFAULT 0,
    records_valid       INTEGER      NOT NULL DEFAULT 0,
    records_inserted    INTEGER      NOT NULL DEFAULT 0,
    records_skipped     INTEGER      NOT NULL DEFAULT 0,
    error_message       TEXT
);

-- =============================================================================
-- Performance Indexes
-- =============================================================================
CREATE INDEX IF NOT EXISTS idx_job_postings_role_id      ON job_postings(role_id);
CREATE INDEX IF NOT EXISTS idx_job_postings_location_id  ON job_postings(location_id);
CREATE INDEX IF NOT EXISTS idx_job_postings_company_id   ON job_postings(company_id);
CREATE INDEX IF NOT EXISTS idx_job_postings_source_id    ON job_postings(source_id);
CREATE INDEX IF NOT EXISTS idx_job_postings_posted_date  ON job_postings(posted_date);
CREATE INDEX IF NOT EXISTS idx_job_postings_disclosed    ON job_postings(is_salary_disclosed);
CREATE INDEX IF NOT EXISTS idx_locations_target_region   ON locations(target_region);
CREATE INDEX IF NOT EXISTS idx_job_skills_skill_id       ON job_skills(skill_id);
CREATE INDEX IF NOT EXISTS idx_etl_runs_started_at       ON etl_runs(started_at DESC);
