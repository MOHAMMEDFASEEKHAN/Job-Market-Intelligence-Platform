"""Maintainable skill taxonomy with categories, aliases, and regex patterns."""

from dataclasses import dataclass
from typing import List


@dataclass(frozen=True)
class SkillDefinition:
    """Represents a canonical skill and its matching rules."""

    name: str
    category: str  # 'Technical' | 'Data & Analytics' | 'Soft & Additional'
    is_technical: bool
    aliases: List[str]
    case_sensitive: bool = False


SKILL_DEFINITIONS: List[SkillDefinition] = [
    # --- Technical Skills ---
    SkillDefinition(
        name="Python",
        category="Technical",
        is_technical=True,
        aliases=["python", "pandas", "numpy", "scikit-learn", "sklearn"],
    ),
    SkillDefinition(
        name="SQL",
        category="Technical",
        is_technical=True,
        aliases=["sql", "postgresql", "postgres", "mysql", "tsql", "t-sql", "pl/sql", "sqlite", "sql server"],
    ),
    SkillDefinition(
        name="Excel",
        category="Technical",
        is_technical=True,
        aliases=["excel", "ms excel", "microsoft excel", "vlookup", "xlookup", "pivot tables", "pivot table"],
    ),
    SkillDefinition(
        name="Power BI",
        category="Technical",
        is_technical=True,
        aliases=["power bi", "powerbi", "ms power bi", "dax", "power query"],
    ),
    SkillDefinition(
        name="Tableau",
        category="Technical",
        is_technical=True,
        aliases=["tableau", "tableau desktop", "tableau server"],
    ),
    SkillDefinition(
        name="R",
        category="Technical",
        is_technical=True,
        aliases=["R", "RStudio", "R programming"],
        case_sensitive=True,  # Prevents matching lowercase 'r' or random substrings
    ),
    SkillDefinition(
        name="Java",
        category="Technical",
        is_technical=True,
        aliases=["java"],  # Boundary check prevents matching 'JavaScript'
    ),
    SkillDefinition(
        name="Statistics",
        category="Technical",
        is_technical=True,
        aliases=[
            "statistics",
            "statistical analysis",
            "hypothesis testing",
            "probability",
            "regression analysis",
            "a/b testing",
            "ab testing",
        ],
    ),
    SkillDefinition(
        name="Machine Learning",
        category="Technical",
        is_technical=True,
        aliases=["machine learning", "predictive modeling", "supervised learning", "classification", "clustering"],
    ),
    SkillDefinition(
        name="Git",
        category="Technical",
        is_technical=True,
        aliases=["git", "github", "gitlab", "version control"],
    ),
    SkillDefinition(
        name="Looker",
        category="Technical",
        is_technical=True,
        aliases=["looker", "looker studio", "google data studio"],
    ),
    # --- Data & Analytics Skills ---
    SkillDefinition(
        name="Data Cleaning",
        category="Data & Analytics",
        is_technical=True,
        aliases=["data cleaning", "data cleansing", "data wrangling", "data preparation", "data preprocessing"],
    ),
    SkillDefinition(
        name="Data Visualization",
        category="Data & Analytics",
        is_technical=True,
        aliases=["data visualization", "data visualisation", "visualizing data", "storytelling with data"],
    ),
    SkillDefinition(
        name="Data Analysis",
        category="Data & Analytics",
        is_technical=True,
        aliases=["data analysis", "data analytics", "quantitative analysis", "analytical skills"],
    ),
    SkillDefinition(
        name="Exploratory Data Analysis",
        category="Data & Analytics",
        is_technical=True,
        aliases=["exploratory data analysis", "eda"],
    ),
    SkillDefinition(
        name="Reporting",
        category="Data & Analytics",
        is_technical=True,
        aliases=["reporting", "mis reporting", "ad-hoc reporting", "management reporting", "kpi reporting"],
    ),
    SkillDefinition(
        name="Dashboarding",
        category="Data & Analytics",
        is_technical=True,
        aliases=["dashboarding", "dashboards", "dashboard creation", "interactive dashboards"],
    ),
    SkillDefinition(
        name="Business Intelligence",
        category="Data & Analytics",
        is_technical=True,
        aliases=["business intelligence", "bi tools", "bi reporting"],
    ),
    SkillDefinition(
        name="Data Modeling",
        category="Data & Analytics",
        is_technical=True,
        aliases=["data modeling", "data modelling", "dimensional modeling", "star schema", "etl"],
    ),
    # --- Soft & Additional Skills ---
    SkillDefinition(
        name="Communication",
        category="Soft & Additional",
        is_technical=False,
        aliases=["communication", "verbal communication", "written communication", "presentation skills"],
    ),
    SkillDefinition(
        name="Problem Solving",
        category="Soft & Additional",
        is_technical=False,
        aliases=["problem solving", "problem-solving", "analytical thinking", "root cause analysis"],
    ),
    SkillDefinition(
        name="Critical Thinking",
        category="Soft & Additional",
        is_technical=False,
        aliases=["critical thinking", "strategic thinking", "decision making"],
    ),
    SkillDefinition(
        name="Stakeholder Management",
        category="Soft & Additional",
        is_technical=False,
        aliases=["stakeholder management", "stakeholder communication", "cross-functional collaboration"],
    ),
]


def get_skill_catalog_rows() -> List[dict]:
    """Return skill metadata formatted for seeding PostgreSQL skills_catalog."""
    return [
        {
            "skill_name": s.name,
            "skill_category": s.category,
            "is_technical": s.is_technical,
        }
        for s in SKILL_DEFINITIONS
    ]
