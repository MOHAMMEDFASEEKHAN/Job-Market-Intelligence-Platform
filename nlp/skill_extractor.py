"""Boundary-aware regex skill extractor for job descriptions."""

import re
from typing import Dict, List, Pattern

from nlp.skill_dictionary import SKILL_DEFINITIONS, SkillDefinition


class SkillExtractor:
    """Extracts standardized skills from job description text using boundary-aware regex."""

    def __init__(self, definitions: List[SkillDefinition] | None = None) -> None:
        self.definitions = definitions or SKILL_DEFINITIONS
        self._compiled: Dict[str, List[Pattern[str]]] = {}
        self._compile_patterns()

    def _compile_patterns(self) -> None:
        for skill in self.definitions:
            patterns: List[Pattern[str]] = []
            for alias in skill.aliases:
                escaped = re.escape(alias)
                # Use strict alphanumeric boundaries so 'Java' does not match 'JavaScript'
                # and 'R' does not match inside 'Reporting' or 'Power'.
                if skill.name == "R" and alias == "R":
                    # Single-letter R stays case-sensitive and guarded from 'R&D' or 'HR'
                    regex = r"(?<![A-Za-z0-9_&/])R(?![A-Za-z0-9_&/])"
                    flags = 0
                else:
                    regex = rf"(?<![A-Za-z0-9]){escaped}(?![A-Za-z0-9])"
                    flags = 0 if skill.case_sensitive and len(alias) == 1 else re.IGNORECASE
                patterns.append(re.compile(regex, flags))
            self._compiled[skill.name] = patterns

    def extract(self, text: str) -> List[str]:
        """Return a sorted list of unique canonical skill names found in text."""
        if not text or not isinstance(text, str):
            return []

        matched: List[str] = []
        for skill in self.definitions:
            patterns = self._compiled[skill.name]
            if any(p.search(text) for p in patterns):
                matched.append(skill.name)

        return sorted(set(matched))

    def extract_with_categories(self, text: str) -> List[dict]:
        """Return matched skills along with their category and technical flag."""
        matched_names = set(self.extract(text))
        return [
            {
                "skill_name": s.name,
                "skill_category": s.category,
                "is_technical": s.is_technical,
            }
            for s in self.definitions
            if s.name in matched_names
        ]
