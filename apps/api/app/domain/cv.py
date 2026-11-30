"""Modèle du profil CV (docs/06). Toutes les valeurs sont validées : texte du parseur ET saisies.

R2 (minimisation) : AUCUN champ identifiant (nom, email, téléphone, adresse, photo, date de
naissance). `extra="forbid"` refuse tout champ inconnu, donc un client ne peut pas en glisser un.
Le texte brut du CV n'a pas de place ici : on ne garde que des éléments courts, validés.
"""

import re
from typing import Annotated

from pydantic import AfterValidator, BaseModel, ConfigDict, Field, StringConstraints

# Pas de caractères de contrôle ni de chevrons : ces textes seront réaffichés plus tard.
_SAFE_TEXT = re.compile(r"^[^\x00-\x08\x0b-\x1f<>]*$")
_YEAR_MONTH = re.compile(r"^\d{4}(-(0[1-9]|1[0-2]))?$")  # « 2023 » ou « 2023-06 »
_LANG_CODE = re.compile(r"^[a-z]{2}$")

MAX_SUMMARY_CHARS = 300


def _safe(value: str) -> str:
    if not _SAFE_TEXT.match(value):
        raise ValueError("forbidden characters")
    return value


def _year_month(value: str | None) -> str | None:
    if value is not None and not _YEAR_MONTH.match(value):
        raise ValueError("date must be YYYY or YYYY-MM")
    return value


Short = Annotated[
    str,
    StringConstraints(strip_whitespace=True, min_length=1, max_length=120),
    AfterValidator(_safe),
]
Summary = Annotated[
    str,
    StringConstraints(strip_whitespace=True, max_length=MAX_SUMMARY_CHARS),
    AfterValidator(_safe),
]
DateStr = Annotated[str | None, AfterValidator(_year_month)]


def _lang_code(value: str) -> str:
    if not _LANG_CODE.match(value):
        raise ValueError("lang must be a 2-letter code")
    return value


def _level(value: str | None) -> str | None:
    if value is not None and value not in {"A1", "A2", "B1", "B2", "C1", "C2", "natif"}:
        raise ValueError("level must be A1..C2 or 'natif'")
    return value


class LanguageItem(BaseModel):
    model_config = ConfigDict(extra="forbid")

    lang: Annotated[str, AfterValidator(_lang_code)]
    level: Annotated[str | None, AfterValidator(_level)] = None


class EducationItem(BaseModel):
    model_config = ConfigDict(extra="forbid")

    degree: Short
    school: Short | None = None
    start: DateStr = None
    end: DateStr = None


class ExperienceItem(BaseModel):
    """Expérience en RÉSUMÉ (≤ 300 caractères) : jamais le texte complet du CV."""

    model_config = ConfigDict(extra="forbid")

    title: Short
    company: Short | None = None
    start: DateStr = None
    end: DateStr = None  # None = en cours (ou inconnue)
    summary: Summary = ""


class CvProfile(BaseModel):
    model_config = ConfigDict(extra="forbid")

    skills: Annotated[list[Short], Field(max_length=100)] = []
    languages: Annotated[list[LanguageItem], Field(max_length=15)] = []
    certifications: Annotated[list[Short], Field(max_length=30)] = []
    education: Annotated[list[EducationItem], Field(max_length=15)] = []
    experiences: Annotated[list[ExperienceItem], Field(max_length=20)] = []


class CvParseResult(BaseModel):
    """Proposition à valider par l'étudiant. N'est JAMAIS stockée."""

    profile_draft: CvProfile
    # compétence -> terme trouvé dans le CV (ex. « SQL » -> « PostgreSQL »). Volontairement
    # un terme du dictionnaire, pas un extrait de phrase : moins de texte du CV qui circule.
    evidence: dict[str, str]
    warnings: list[str]
