"""Découpe du CV en sections par détection de titres, et suppression des sections inutiles.

Pourquoi supprimer avant de détecter ? (1) minimisation (R2) : loisirs, associatif et infos
personnelles n'ont rien à faire dans un profil professionnel ; (2) précision : « photographie »
ou « gestion de projet » cités dans un loisir ne sont pas des compétences.
"""

import re
from dataclasses import dataclass

from app.adapters.cv.text_utils import clean_line, normalize

# Kind -> titres reconnus (normalisés). Un titre = une ligne COURTE qui ne contient que ça.
_TITLES: dict[str, tuple[str, ...]] = {
    "skills": (
        "competences",
        "competences techniques",
        "competences cles",
        "skills",
        "technical skills",
        "outils",
        "logiciels",
        "informatique",
        "outils et logiciels",
        "technologies",
        "savoir-faire",
        "tools",
        "key skills",
        "core skills",
        "competences et outils",
    ),
    "experience": (
        "experience",
        "experiences",
        "experience professionnelle",
        "experiences professionnelles",
        "parcours professionnel",
        "work experience",
        "professional experience",
        "stages",
        "stages et experiences",
        "employment",
        "experience(s) professionnelle(s)",
        "alternances",
        "emplois",
    ),
    "education": (
        "formation",
        "formations",
        "education",
        "parcours academique",
        "etudes",
        "parcours scolaire",
        "diplomes",
        "cursus",
        "academic background",
    ),
    "languages": ("langues", "languages", "langue", "competences linguistiques"),
    "certifications": (
        "certifications",
        "certification",
        "certificats",
        "certificates",
        "certifications et formations",
        "diplomes et certifications",
    ),
    # --- sections supprimées avant toute détection ---
    "interests": (
        "loisirs",
        "centres d'interet",
        "centres d interet",
        "interets",
        "hobbies",
        "interests",
        "activites extra-professionnelles",
        "passions",
        "divers",
        "autres",
    ),
    "volunteering": (
        "associatif",
        "vie associative",
        "engagements",
        "engagement associatif",
        "benevolat",
        "activites associatives",
        "volunteering",
        "extracurricular activities",
        "engagement",
        "experiences associatives",
        "associations",
    ),
    "personal": (
        "informations personnelles",
        "etat civil",
        "contact",
        "coordonnees",
        "personal details",
        "personal information",
        "contacts",
        "informations",
        "a propos",
        "renseignements",
        "references",
    ),
    "summary": ("profil", "resume", "summary", "objectif", "about me", "profile", "presentation"),
}
DROPPED_KINDS = frozenset({"interests", "volunteering", "personal"})

_TITLE_INDEX = {t: kind for kind, titles in _TITLES.items() for t in titles}
_TITLE_CHARS = re.compile(r"[^a-z' \-()/&]")


@dataclass
class Section:
    kind: str  # clé de _TITLES, ou « header » (texte avant le premier titre)
    lines: list[str]


def _title_kind(line: str) -> str | None:
    stripped = clean_line(line).rstrip(":").strip()
    if not stripped or len(stripped) > 45:
        return None
    key = _TITLE_CHARS.sub("", normalize(stripped)).strip()
    key = re.sub(r"\s+", " ", key)
    return _TITLE_INDEX.get(key)


def split_sections(text: str) -> list[Section]:
    sections = [Section("header", [])]
    for raw in text.splitlines():
        if not raw.strip():
            continue
        kind = _title_kind(raw)
        if kind is not None:
            sections.append(Section(kind, []))
        else:
            sections[-1].lines.append(raw.strip())
    return sections


def split_and_filter(text: str) -> tuple[list[Section], list[str]]:
    """Retourne (sections conservées, types de sections supprimées).

    L'en-tête (avant le premier titre) contient en général nom, email, téléphone : il n'est
    PAS analysé pour les compétences ; on ne l'utilise pas du tout.
    """
    kept: list[Section] = []
    removed: list[str] = []
    all_sections = split_sections(text)
    if len(all_sections) == 1:
        # Aucun titre reconnu : on analyse tout (l'étudiant corrigera), sans compter les
        # termes ambigus (qui exigent une section « compétences »).
        return [Section("unknown", all_sections[0].lines)], []
    for section in all_sections:
        if section.kind == "header":
            continue
        if section.kind in DROPPED_KINDS:
            removed.append(section.kind)
        else:
            kept.append(section)
    return kept, removed
