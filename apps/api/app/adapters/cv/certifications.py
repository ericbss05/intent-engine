"""Certifications : section dédiée + examens/certifications connus (regex)."""

import re

from app.adapters.cv.text_utils import clean_line, normalize

# Examens et certifications courants pour un profil école de commerce. Liste courte et lisible ;
# une certification absente sera ajoutée à la main. Les NOMS D'OUTILS (Google Ads, HubSpot…)
# n'en font pas partie : savoir utiliser un outil n'est pas une certification.
_KNOWN = re.compile(
    r"(?<![a-z0-9])("
    r"toeic|toefl|ielts|linguaskill|cambridge|delf|dalf|goethe|testdaf|hsk|"
    r"certificat voltaire|projet voltaire|cfa|pmp|prince2|itil|"
    r"bloomberg market concepts|certification amf|az-900|az-104|tosa"
    r")(?![a-z0-9])(?:\s*[0-9][0-9.,/]*)?"
)
_GENERIC = re.compile(r"(?<![a-z])(certified|certifie|certifiee|certification)(?![a-z])")
_MAX_LEN = 120


def detect_certifications(section_lines: list[str], other_lines: list[str]) -> list[str]:
    out: list[str] = []

    def add(text: str) -> None:
        cleaned = clean_line(text)[:_MAX_LEN].strip()
        key = normalize(cleaned)
        if len(cleaned) < 3:
            return
        # « TOEIC 905 » est déjà couvert par « TOEIC 905/990 (2024) » (et inversement).
        for i, existing in enumerate(out):
            ekey = normalize(existing)
            if key in ekey:
                return
            if ekey in key:
                out[i] = cleaned
                return
        out.append(cleaned)

    for line in section_lines:
        add(line)
    for line in other_lines:
        norm = normalize(line)
        if len(line) > _MAX_LEN:
            continue
        for m in _KNOWN.finditer(norm):
            add(line[m.start() : m.end()])
        if _GENERIC.search(norm):
            add(line)
    return out
