"""Tests for boundary-aware NLP & regex skill extraction."""

from nlp.skill_extractor import SkillExtractor


def test_skill_extractor_boundary_accuracy():
    extractor = SkillExtractor()

    # 'JavaScript' must NOT match 'Java'; 'Reporting' must NOT match 'R'
    text = (
        "Looking for a Data Analyst proficient in SQL, PostgreSQL, MS Excel (VLOOKUP), "
        "Power BI, JavaScript, and automated reporting with strong communication."
    )
    skills = extractor.extract(text)

    assert "SQL" in skills
    assert "Excel" in skills
    assert "Power BI" in skills
    assert "Reporting" in skills
    assert "Communication" in skills
    assert "Java" not in skills
    assert "R" not in skills


def test_skill_extractor_matches_standalone_r():
    extractor = SkillExtractor()
    skills = extractor.extract("Experience with Python, R, and Tableau for data visualization.")
    assert "Python" in skills
    assert "R" in skills
    assert "Tableau" in skills
    assert "Data Visualization" in skills

    assert "R" in extractor.extract("Proficient in rstudio and r programming.")


def test_skill_extractor_handles_empty_input():
    extractor = SkillExtractor()
    assert extractor.extract("") == []
    assert extractor.extract(None) == []  # type: ignore[arg-type]
