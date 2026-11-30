"""Dates et périodes (regex). Sortie au format « YYYY-MM » ou « YYYY »."""

import re
from dataclasses import dataclass

from app.adapters.cv.text_utils import normalize

_MONTHS = {
    "janvier": 1, "janv": 1, "january": 1, "jan": 1,
    "fevrier": 2, "fev": 2, "february": 2, "feb": 2,
    "mars": 3, "march": 3, "mar": 3,
    "avril": 4, "avr": 4, "april": 4, "apr": 4,
    "mai": 5, "may": 5,
    "juin": 6, "june": 6, "jun": 6,
    "juillet": 7, "juil": 7, "july": 7, "jul": 7,
    "aout": 8, "august": 8, "aug": 8,
    "septembre": 9, "sept": 9, "sep": 9, "september": 9,
    "octobre": 10, "oct": 10, "october": 10,
    "novembre": 11, "nov": 11, "november": 11,
    "decembre": 12, "dec": 12, "december": 12,
}  # fmt: skip
_MONTH_NAMES = "|".join(sorted(_MONTHS, key=len, reverse=True))
# Une date : « 06/2023 », « juin 2023 », « 2023 ».
_YEAR = r"(?:19|20)\d{2}"
_DATE = rf"(?:(?:0?[1-9]|1[0-2])[/.]{_YEAR}|(?:{_MONTH_NAMES})\.?\s+{_YEAR}|{_YEAR})"
_PRESENT = r"(?:present|aujourd'hui|aujourdhui|en cours|current|now|ce jour|actuel)"
_SEP = r"\s*(?:-|–|—|a|to|au|jusqu'a)\s*"
RANGE_RE = re.compile(rf"(?<![0-9])({_DATE}){_SEP}({_DATE}|{_PRESENT})(?![0-9])")
SINGLE_RE = re.compile(rf"(?<![0-9/.])({_DATE})(?![0-9])")


def to_year_month(token: str) -> str | None:
    """« juin 2023 » -> « 2023-06 » ; « 06/2023 » -> « 2023-06 » ; « 2023 » -> « 2023 »."""
    token = token.strip()
    m = re.fullmatch(r"(0?[1-9]|1[0-2])[/.]((?:19|20)\d{2})", token)
    if m:
        return f"{m.group(2)}-{int(m.group(1)):02d}"
    m = re.fullmatch(r"([a-z]+)\.?\s+((?:19|20)\d{2})", token)
    if m and m.group(1) in _MONTHS:
        return f"{m.group(2)}-{_MONTHS[m.group(1)]:02d}"
    if re.fullmatch(r"(?:19|20)\d{2}", token):
        return token
    return None


@dataclass(frozen=True)
class Period:
    start: str | None
    end: str | None  # None = en cours
    span: tuple[int, int]  # position dans la ligne (pour retirer la date du titre)


def find_period(line: str) -> Period | None:
    norm = normalize(line)
    m = RANGE_RE.search(norm)
    if m:
        end_token = m.group(2)
        end = None if re.fullmatch(_PRESENT, end_token) else to_year_month(end_token)
        return Period(to_year_month(m.group(1)), end, m.span())
    return None
