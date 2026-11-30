"""Détection de compétences par dictionnaire (data/skills_dictionary.json, versionné)."""

import json
import re
from dataclasses import dataclass
from pathlib import Path

from pydantic import BaseModel, ConfigDict, Field

from app.adapters.cv.text_utils import normalize


class SkillEntry(BaseModel):
    model_config = ConfigDict(extra="forbid")

    label: str
    category: str
    synonyms: list[str] = Field(default_factory=list)
    ambiguous_terms: list[str] = Field(default_factory=list)


class SkillsFile(BaseModel):
    model_config = ConfigDict(extra="ignore")

    version: str
    status: str
    skills: dict[str, SkillEntry]


@dataclass(frozen=True)
class SkillHit:
    skill_id: str
    label: str
    found_term: str  # tel qu'écrit dans le CV (ex. « PostgreSQL »)


def load_skills_file(path: Path) -> SkillsFile:
    # Validé au démarrage : un dictionnaire invalide empêche l'application de démarrer.
    return SkillsFile.model_validate(json.loads(path.read_text(encoding="utf-8")))


# Un terme ne doit pas être collé à une lettre, un chiffre, « + » ou « # » (sinon « c » dans
# « c++ » ou « r » dans « rapport »). « c++ » et « c# » sont, eux, des termes entiers.
_BEFORE = r"(?<![a-z0-9+#])"
_AFTER = r"(?![a-z0-9+#])"


class SkillMatcher:
    def __init__(self, data: SkillsFile) -> None:
        self.version = data.version
        self._labels: dict[str, str] = {}
        self._term_to_id: dict[str, str] = {}
        ambiguous: set[str] = set()
        for skill_id, entry in data.skills.items():
            self._labels[skill_id] = entry.label
            terms = {normalize(entry.label), *(normalize(s) for s in entry.synonyms)}
            for term in terms:
                if self._term_to_id.setdefault(term, skill_id) != skill_id:
                    raise ValueError(f"duplicate dictionary term: {term}")
            ambiguous |= {normalize(a) for a in entry.ambiguous_terms}
        self._ambiguous = ambiguous
        self._regex = self._compile(set(self._term_to_id))

    def lookup(self, label: str) -> str | None:
        """Identifiant du dictionnaire si `label` est exactement un libellé ou un synonyme."""
        return self._term_to_id.get(normalize(label.strip()))

    def label_of(self, skill_id: str) -> str | None:
        return self._labels.get(skill_id)

    @staticmethod
    def _compile(terms: set[str]) -> re.Pattern[str]:
        # Les plus longs d'abord : « machine learning » doit gagner sur « ml »/« learning ».
        ordered = sorted(terms, key=len, reverse=True)
        return re.compile(_BEFORE + "(" + "|".join(re.escape(t) for t in ordered) + ")" + _AFTER)

    def find(self, text: str, *, in_skills_section: bool) -> list[SkillHit]:
        """Cherche les compétences dans `text`. Les termes ambigus ne comptent que si
        `in_skills_section` est vrai (C, R, Go, ML, Communication…)."""
        norm = normalize(text)
        hits: dict[str, SkillHit] = {}
        for m in self._regex.finditer(norm):
            term = m.group(1)
            original = text[m.start() : m.end()]
            if term in self._ambiguous:
                if not in_skills_section:
                    continue
                # Un terme de 1-2 lettres doit être écrit en majuscule initiale (« R », « Go »),
                # pas « r » ou « go » au milieu d'une phrase.
                if len(term) <= 2 and not original[:1].isupper():
                    continue
            skill_id = self._term_to_id[term]
            hits.setdefault(skill_id, SkillHit(skill_id, self._labels[skill_id], original))
        return list(hits.values())
