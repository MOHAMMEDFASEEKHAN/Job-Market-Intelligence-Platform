# Job Market Intelligence Platform (India)

A modular, SQL-backed analytics platform that analyzes real Indian job postings for entry-level analytics roles and helps candidates measure their skill readiness against actual market demand.

---

## 1. Problem Statement & Objectives
Aspiring Data Analysts and Business Intelligence Analysts in India often face fragmented advice on which tools to learn, which cities offer entry-level opportunities, and what realistic salary transparency looks like.

**Objectives:**
- Analyze real Indian job postings across **Data Analyst**, **Junior Data Analyst**, **BI Analyst**, **Business Analyst**, **Data Analytics Intern**, and **Data Analytics Trainee** roles.
- Extract technical, analytical, and soft skills from raw job descriptions using transparent, boundary-aware regex/NLP rules.
- Store cleaned, deduplicated postings in a normalized **PostgreSQL** database with full data lineage (`data_sources` + `etl_runs`).
- Provide an interactive **Streamlit + Plotly** dashboard covering Market Overview, Skills Demand, Salary Intelligence, Location Trends, Skill Gap Analysis, and downloadable Career Intelligence Reports.
- Never fabricate job postings, salaries, dates, or hiring probabilities.

---

## 2. Technology Stack
- **Language:** Python 3.13.9
- **Data Processing:** Pandas, NumPy
- **NLP / Skill Extraction:** Boundary-aware Regular Expressions (`re`) + curated skill taxonomy (`nlp/skill_dictionary.py`)
- **Database:** PostgreSQL + SQLAlchemy + `psycopg2-binary`
- **Dashboard & Visualization:** Streamlit, Plotly
- **Configuration & Testing:** `python-dotenv`, `pytest`

---

## 3. Architecture & Database Design
The platform uses a clean 4-layer architecture (detailed in [docs/architecture.md](docs/architecture.md)):
1. **Data Sources (`data/raw/`):** Local historical datasets (kept out of Git via `.gitignore`).
2. **ETL & NLP Pipeline (`etl/`, `nlp/`):** Extracts CSV/JSON/JSONL/LDJSON files, normalizes roles/cities/salaries/experience, deduplicates via SHA-256 `content_hash`, extracts skills, and loads idempotently into PostgreSQL.
3. **PostgreSQL Storage (`database/`):** 8 normalized tables (`data_sources`, `companies`, `locations`, `job_roles`, `job_postings`, `skills_catalog`, `job_skills`, `etl_runs`) + 3 analytical views (`vw_job_postings_enriched`, `vw_skill_demand`, `vw_salary_summary`). See [docs/database_schema.md](docs/database_schema.md) and [docs/data_dictionary.md](docs/data_dictionary.md).
4. **Analytics & Dashboard (`analytics/`, `dashboard/`, `app.py`):** 6 interactive Streamlit modules powered by parameterized SQL queries.

---

## 4. Dashboard Modules
1. **Market Overview (`dashboard/pages/market_overview.py`):** Valid postings, unique companies, entry-level share, remote share, salary disclosure rate, role/city distributions, and historical trends.
2. **Skills Demand (`dashboard/pages/skills_demand.py`):** Top skills (% of postings), Technical vs. Analytics vs. Soft skills, and Role × Skill demand heatmap.
3. **Salary Intelligence (`dashboard/pages/salary_intelligence.py`):** Disclosed-only INR (LPA) distribution, role & region medians, and experience vs. salary scatter plot. Undisclosed salaries remain `NULL` and are never imputed.
4. **Location & Hiring Trends (`dashboard/pages/location_trends.py`):** City-wise demand across Hyderabad, Bengaluru, Pune, Mumbai, Delhi NCR, and Remote India, plus Remote vs. On-site split.
5. **Skill Gap Analyzer (`dashboard/pages/skill_gap_analyzer.py`):** Select skills or paste resume text to compute your **Market Readiness Score** (a transparent weighted skill-match percentage, **not** a hiring probability), matched skills, and prioritized learning gaps.
6. **Career Intelligence Report (`dashboard/pages/career_report.py`):** Generates and exports a Markdown (`.md`) career brief with dataset provenance and limitations.

---

## 5. Installation & Setup

### Prerequisites
- Python **3.13.9** (or 3.11+)
- **PostgreSQL** 14+ running locally

### Step 1: Clone & Create Virtual Environment
```powershell
git clone <your-repo-url>
cd Job_Market_Intelligence_Platform
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

### Step 2: Configure Environment Variables
Copy `.env.example` to `.env` and fill in your PostgreSQL credentials (never commit `.env`):
```powershell
Copy-Item .env.example .env
```

### Step 3: Initialize PostgreSQL Database
Create the database in PostgreSQL (`psql -U postgres`):
```sql
CREATE DATABASE job_market_intelligence;
```
Then initialize tables and views (or let `etl.pipeline` initialize them automatically):
```powershell
psql -U postgres -d job_market_intelligence -f database/schema.sql
psql -U postgres -d job_market_intelligence -f database/queries/views.sql
```

---

## 6. Running the ETL Pipeline & Dashboard

### Load an Approved Dataset
Place your approved local dataset file in `data/raw/` (gitignored) and run:
```powershell
python -m etl.pipeline --input data/raw/your_dataset.jsonl --source-name your_source_name --source-type historical_dataset --license CC-BY-NC-4.0
```

### Launch the Streamlit Dashboard
```powershell
streamlit run app.py
```

---

## 7. Running Tests
```powershell
pytest -v
```

---

## 8. Screenshots
*(Add screenshots of your Market Overview, Skills Demand, and Skill Gap Analyzer pages here after running locally.)*

---

## 9. Dataset Attribution, License & Limitations
- **Raw Data Policy:** Restricted or scraped raw job datasets are **never** committed to this repository (`data/raw/` is gitignored).
- **Supported Sources:** Designed for legally accessible historical datasets such as `muhammetakkurt/naukri-jobs-dataset` (`CC-BY-NC-4.0`, Hugging Face) or PromptCloud's `Indeed India Job Dataset` (`CC0`, Kaggle).
- **Limitations:**
  - Many Indian job postings omit salary ("Not Disclosed"); disclosed salary metrics reflect only postings that explicitly state compensation.
  - Historical datasets represent past market snapshots, not live 2026 hiring volume.
  - Regex-based skill extraction prioritizes low false positives (e.g., guarding `R` and `Java`) and may miss uncommon phrasing.
- **Future Improvements:** Add an authorized live REST API connector (e.g., Adzuna India API) tagged with `source_type = 'live_api'`, and expand manual validation samples.
