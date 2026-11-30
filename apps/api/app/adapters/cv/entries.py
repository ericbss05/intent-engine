"""Expériences et formations « en résumé » à partir des lignes d'une section.

Heuristique, pas magie : un bloc commence à chaque ligne contenant une période
(« juin 2023 - août 2023 »). Titre/entreprise = lignes voisines de la date. Quand on n'est pas
sûr, on laisse vide : l'étudiant complète à l'écran de validation.
"""

import re

from app.adapters.cv.dates import find_period
from app.adapters.cv.text_utils import clean_line, normalize
from app.domain.cv import MAX_SUMMARY_CHARS, EducationItem, ExperienceItem

_BULLETS = ("•", "▪", "◦", "●", "·", "*", "-", "–", "—", "►", ">")
_SPLIT_TITLE = re.compile(r"\s+(?:-|–|—|\||chez|at|@)\s+|\s*\|\s*|,\s+")
_DEGREE = re.compile(
    r"(?<![a-z])(master|licence|bachelor|bts|dut|but|mba|msc|bsc|ingenieur|diplome|"
    r"baccalaureat|bac|prepa|classe preparatoire|programme grande ecole|pge|cpge|llm|doctorat|"
    r"degree|b\.a|m\.a)(?![a-z])"
)
_SCHOOL = re.compile(
    r"(?<![a-z])(ecole|universite|university|business school|iut|institut|iae|school|college|"
    r"lycee|essec|hec|escp|edhec|emlyon|neoma|skema|audencia|kedge|grenoble|sciences po|"
    r"dauphine|sorbonne)(?![a-z])"
)


def _is_bullet(line: str) -> bool:
    return line.lstrip().startswith(_BULLETS)


def _strip_period(line: str, span: tuple[int, int]) -> str:
    return clean_line((line[: span[0]] + " " + line[span[1] :]).strip(" ,;:|()-–—"))


def _blocks(lines: list[str]) -> list[tuple[list[str], int]]:
    """Découpe en blocs. Retourne (lignes du bloc, index de la ligne de date dans le bloc).

    La ligne juste AVANT une date (non puce, courte) est l'intitulé du bloc : elle est
    rattachée au bloc de la date, pas au précédent."""
    dated = [i for i, line in enumerate(lines) if find_period(line)]
    blocks: list[tuple[list[str], int]] = []
    for n, i in enumerate(dated):
        start = i
        residual = _strip_period(lines[i], find_period(lines[i]).span)  # type: ignore[union-attr]
        prev_end = dated[n - 1] if n > 0 else -1
        if not residual and i - 1 > prev_end and not _is_bullet(lines[i - 1]):
            start = i - 1
        stop = dated[n + 1] if n + 1 < len(dated) else len(lines)
        # La ligne d'intitulé du bloc suivant ne doit pas finir dans celui-ci.
        if n + 1 < len(dated):
            nxt = dated[n + 1]
            nxt_res = _strip_period(lines[nxt], find_period(lines[nxt]).span)  # type: ignore[union-attr]
            if not nxt_res and nxt - 1 > i and not _is_bullet(lines[nxt - 1]):
                stop = nxt - 1
        blocks.append((lines[start:stop], i - start))
    return blocks


def _split_title_company(text: str) -> tuple[str, str | None]:
    parts = [p.strip() for p in _SPLIT_TITLE.split(text, maxsplit=1) if p.strip()]
    if len(parts) == 2:
        return parts[0][:120], parts[1][:120]
    return text[:120], None


def _month_or_none(value: str | None) -> str | None:
    return value if value is not None and len(value) == 7 else None


def parse_experiences(lines: list[str]) -> list[ExperienceItem]:
    items: list[ExperienceItem] = []
    for block, date_idx in _blocks(lines):
        period = find_period(block[date_idx])
        if period is None:
            continue
        head = [clean_line(x) for x in block if not _is_bullet(x)]
        residual = _strip_period(block[date_idx], period.span)
        header_lines = [h for h in head if h and find_period(h) is None]
        if residual:
            header_lines = [residual, *header_lines]
        if not header_lines:
            continue
        title, company = _split_title_company(header_lines[0])
        if company is None and len(header_lines) > 1 and len(header_lines[1]) <= 80:
            company = header_lines[1][:120]
            body = header_lines[2:]
        else:
            body = header_lines[1:]
        body += [clean_line(x) for x in block if _is_bullet(x)]
        summary = " ".join(b for b in body if b)[:MAX_SUMMARY_CHARS].strip()
        # Une année seule (« 2021 ») n'est pas un mois : on laisse vide plutôt que d'inventer.
        items.append(
            ExperienceItem(
                title=title,
                company=company,
                start=_month_or_none(period.start),
                end=_month_or_none(period.end),
                summary=summary,
            )
        )
    return items[:20]


def parse_education(lines: list[str]) -> list[EducationItem]:
    items: list[EducationItem] = []
    for block, date_idx in _blocks(lines):
        period = find_period(block[date_idx])
        texts = [clean_line(x) for x in block if clean_line(x)]
        cleaned: list[str] = []
        for t in texts:
            p = find_period(t)
            r = _strip_period(t, p.span) if p else t
            if r:
                cleaned.append(r)
        if not cleaned:
            continue
        degree = next((t for t in cleaned if _DEGREE.search(normalize(t))), cleaned[0])
        school = next(
            (t for t in cleaned if t != degree and _SCHOOL.search(normalize(t))),
            next((t for t in cleaned if t != degree), None),
        )
        if period is None:
            continue
        items.append(
            EducationItem(
                degree=degree[:120],
                school=school[:120] if school else None,
                start=period.start,
                end=period.end,
            )
        )
    return items[:15]
