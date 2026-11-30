"""Langues et niveaux (regex). Le niveau est une PROPOSITION : l'étudiant le corrige."""

import re

from app.adapters.cv.text_utils import normalize
from app.domain.cv import LanguageItem

_LANGS = {
    "fr": ("francais", "french", "francais"),
    "en": ("anglais", "english"),
    "es": ("espagnol", "spanish"),
    "de": ("allemand", "german", "deutsch"),
    "it": ("italien", "italian"),
    "pt": ("portugais", "portuguese"),
    "zh": ("chinois", "mandarin", "chinese"),
    "ar": ("arabe", "arabic"),
    "ru": ("russe", "russian"),
    "ja": ("japonais", "japanese"),
    "nl": ("neerlandais", "dutch", "flamand"),
}
_LANG_RE = re.compile(
    r"(?<![a-z])(" + "|".join(w for ws in _LANGS.values() for w in ws) + r")(?![a-z])"
)
_WORD_TO_CODE = {w: code for code, ws in _LANGS.items() for w in ws}

_CEFR = re.compile(r"(?<![a-z0-9])([abc][12])(?![a-z0-9])", re.IGNORECASE)
# Correspondance approximative mots -> niveau CECRL. C'est une convention (pas une mesure) :
# elle est documentée dans l'ADR et l'étudiant la corrige à l'écran de validation.
_WORDS = (
    ("langue maternelle", "natif"),
    ("maternelle", "natif"),
    ("native", "natif"),
    ("natif", "natif"),
    ("bilingue", "C2"),
    ("courant", "C1"),
    ("fluent", "C1"),
    ("professionnel", "B2"),
    ("proficient", "C1"),
    ("avance", "B2"),
    ("advanced", "B2"),
    ("intermediaire", "B1"),
    ("intermediate", "B1"),
    ("scolaire", "A2"),
    ("notions", "A1"),
    ("debutant", "A1"),
    ("basic", "A2"),
    ("elementary", "A2"),
)


def _level_in(norm_segment: str, original_segment: str) -> str | None:
    m = _CEFR.search(original_segment)
    if m:
        return m.group(1).upper()
    for word, level in _WORDS:
        if word in norm_segment:
            return level
    return None


def detect_languages(lines: list[str], *, strict: bool) -> list[LanguageItem]:
    """`lines` : lignes de la section langues. strict=True (pas de section dédiée) :
    on exige alors un niveau sur la ligne, pour ne pas lire « reporting en anglais »."""
    found: dict[str, str | None] = {}
    for line in lines:
        norm = normalize(line)
        matches = list(_LANG_RE.finditer(norm))
        for i, m in enumerate(matches):
            # Le niveau est cherché entre cette langue et la suivante sur la ligne.
            end = matches[i + 1].start() if i + 1 < len(matches) else len(line)
            level = _level_in(norm[m.start() : end], line[m.start() : end])
            if strict and level is None:
                continue
            code = _WORD_TO_CODE[m.group(1)]
            if found.get(code) is None:
                found[code] = level
    return [LanguageItem(lang=c, level=lvl) for c, lvl in found.items()]
