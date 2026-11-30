"""Anonymiseur local : motifs (reconnaisseurs Presidio) + NER spaCy + règles d'en-tête.

Aucun accès réseau, aucun journal, aucune table de correspondance. Le modèle est chargé UNE
fois (au démarrage de l'application) puis réutilisé.
"""

import re
from dataclasses import dataclass

import spacy
from spacy.language import Language

from app.adapters.anonymizer.allowlist import AllowList
from app.adapters.anonymizer.patterns import (
    NAME_CUE,
    POSTCODE_CITY,
    STREET,
    build_pattern_recognizers,
)
from app.adapters.cv.sections import _title_kind
from app.interfaces.anonymizer import COUNT_KEYS, AnonymizationError, AnonymizedText

DEFAULT_MODEL = "fr_core_news_md"
_LABELS = {
    "names": "[NOM]", "emails": "[EMAIL]", "phones": "[TELEPHONE]", "urls": "[URL]",
    "addresses": "[ADRESSE]", "birth_dates": "[DATE_NAISSANCE]", "nir": "[NIR]", "iban": "[IBAN]",
}  # fmt: skip
_ENTITY_TO_KEY = {
    "EMAIL": "emails", "URL": "urls", "PHONE": "phones", "NIR": "nir", "IBAN": "iban",
    "BIRTH_DATE": "birth_dates", "STREET": "addresses", "POSTCODE_CITY": "addresses",
    "PO_BOX": "addresses", "NAME": "names", "CITY": "addresses",
}  # fmt: skip
# Plus petit nombre = plus prioritaire quand deux types se chevauchent.
_PRIORITY = {"nir": 0, "iban": 1, "emails": 2, "urls": 3, "phones": 4, "birth_dates": 5,
             "addresses": 6, "names": 7}  # fmt: skip
_UP = "A-ZÀ-ÝŒ"
_PARTICLES = {"de", "du", "des", "la", "le", "van", "von", "den", "el", "al", "ben", "d'", "l'"}
_WORD = re.compile(r"[\wÀ-ÿŒœ'’\-]+")
_CITY_LINE = re.compile(
    rf"^\W*[{_UP}][\wÀ-ÿŒœ'’\-]+(?:[ \-]+[{_UP}\w][\wÀ-ÿŒœ'’\-]*){{0,2}}(?:\s+\d{{1,2}}(?:e|er|ème)?)?\W*$"  # noqa: E501
)


@dataclass(frozen=True)
class _Span:
    start: int
    end: int
    key: str


def _looks_like_name(line: str, allow: AllowList) -> bool:
    """« Prénom NOM », « NOM Prénom », « PRÉNOM NOM » (2 à 4 mots, lettres seulement)."""
    words = line.strip().split()
    if not 2 <= len(words) <= 4 or re.search(r"[\d@:/|,]", line) or allow.has_word(line):
        return False
    return all(
        w.lower() in _PARTICLES or re.fullmatch(rf"[{_UP}][\wÀ-ÿŒœ'’\-]*", w) for w in words
    ) and any(w.lower() not in _PARTICLES for w in words)


class PresidioAnonymizer:
    def __init__(self, model: str = DEFAULT_MODEL, allow_terms: set[str] | None = None) -> None:
        self._nlp: Language = spacy.load(
            model, exclude=["lemmatizer", "parser", "morphologizer", "attribute_ruler", "senter"]
        )
        self._recognizers = build_pattern_recognizers()
        self._allow = AllowList(allow_terms)

    # --- API publique -------------------------------------------------------------------
    def anonymize(self, text: str) -> AnonymizedText:
        try:
            return self._anonymize(text)
        except Exception:  # noqa: BLE001 - le message d'origine pourrait contenir du texte du CV
            raise AnonymizationError() from None

    # --- implémentation ----------------------------------------------------------------
    def _anonymize(self, text: str) -> AnonymizedText:
        lines = self._lines(text)
        header_end = self._header_end(lines)
        spans = self._pattern_spans(text)
        spans += self._address_fragments(lines, header_end)
        names = self._name_spans(text, lines, header_end)
        spans += names
        spans += self._propagated_names(text, names)
        spans += self._header_cities(lines, header_end, spans)
        return self._apply(text, spans)

    @staticmethod
    def _lines(text: str) -> list[tuple[int, str]]:
        out, pos = [], 0
        for line in text.split("\n"):
            out.append((pos, line))
            pos += len(line) + 1
        return out

    @staticmethod
    def _header_end(lines: list[tuple[int, str]]) -> int:
        """Index de la première ligne de titre de rubrique (sinon tout le texte est l'en-tête
        tant qu'il ne dépasse pas 12 lignes)."""
        for i, (_, line) in enumerate(lines):
            if line.strip() and _title_kind(line) is not None:
                return i
        return min(len(lines), 12)

    def _pattern_spans(self, text: str) -> list[_Span]:
        spans = []
        for rec in self._recognizers:
            for r in rec.analyze(text, [rec.supported_entities[0]]):
                spans.append(_Span(r.start, r.end, _ENTITY_TO_KEY[r.entity_type]))
        return spans

    def _address_fragments(self, lines: list[tuple[int, str]], header_end: int) -> list[_Span]:
        """Adresse coupée sur deux lignes : « 96 rue » / « Faivre, 75863 Ville »."""
        spans = []
        for i in range(1, header_end):
            prev_start, prev = lines[i - 1]
            start, line = lines[i]
            street = re.search(STREET, prev)
            if street and prev[street.end() :].strip() == "":
                m = re.search(POSTCODE_CITY, line)
                if m:
                    spans.append(_Span(start, start + m.end(), "addresses"))
                elif line.strip():
                    spans.append(_Span(start, start + len(line.rstrip()), "addresses"))
        return spans

    def _name_spans(self, text: str, lines: list[tuple[int, str]], header_end: int) -> list[_Span]:
        spans: list[_Span] = []
        # 1) en-tête : première ligne non vide qui ressemble à un nom, ou toute ligne de
        #    l'en-tête de la forme « NOM Prénom » / « Prénom NOM » (le NER prend DURAND pour
        #    une organisation).
        first_done = False
        for i in range(min(header_end, len(lines))):
            start, line = lines[i]
            if not line.strip():
                continue
            if _looks_like_name(line, self._allow) and (
                not first_done or self._has_upper_word(line)
            ):
                spans.append(_Span(start, start + len(line.rstrip()), "names"))
            first_done = True
        # 2) mots-indices (« tutrice : … »)
        for m in re.finditer(NAME_CUE, text):
            if not self._allow.covers(m.group(1)):
                spans.append(_Span(m.start(1), m.end(1), "names"))
        # 3) NER, ligne par ligne (les entités ne doivent pas franchir un saut de ligne)
        docs = self._nlp.pipe([line for _, line in lines])
        for (start, _), doc in zip(lines, docs, strict=True):
            for ent in doc.ents:
                if ent.label_ != "PER" or not re.search(rf"[{_UP}]", ent.text):
                    continue
                if re.search(r"\d", ent.text) or self._allow.covers(ent.text):
                    continue
                spans.append(_Span(start + ent.start_char, start + ent.end_char, "names"))
        return spans

    @staticmethod
    def _has_upper_word(line: str) -> bool:
        return any(len(w) > 1 and w.isupper() for w in line.split())

    def _propagated_names(self, text: str, names: list[_Span]) -> list[_Span]:
        """Un nom repéré une fois est masqué partout ailleurs dans CE texte (cas : « Camille »
        dans une phrase). Les mots viennent de CET appel seulement ; rien n'est conservé."""
        tokens = {
            w.lower()
            for s in names
            for w in _WORD.findall(text[s.start : s.end])
            if len(w) >= 3 and w.lower() not in _PARTICLES and not self._allow.covers(w)
        }
        spans = []
        for m in _WORD.finditer(text):
            if m.group().lower() in tokens:
                spans.append(_Span(m.start(), m.end(), "names"))
        return spans

    def _header_cities(
        self, lines: list[tuple[int, str]], header_end: int, spans: list[_Span]
    ) -> list[_Span]:
        """Ville de résidence : ligne d'en-tête réduite à un nom de ville, quand le bloc de
        contact contient une autre coordonnée (heuristique, voir docs/seuils §8.4)."""
        covered = [(s.start, s.end) for s in spans]
        out = []
        for i in range(1, header_end):
            start, line = lines[i]
            if not line.strip() or any(
                a <= start and start + len(line) <= b + 1 for a, b in covered
            ):
                continue
            if any(a < start + len(line) and b > start for a, b in covered):
                continue
            if _CITY_LINE.match(line) and not self._allow.has_word(line):
                out.append(_Span(start, start + len(line.rstrip()), "addresses"))
        return out

    @staticmethod
    def _apply(text: str, spans: list[_Span]) -> AnonymizedText:
        # 1) union des spans de même type qui se chevauchent
        merged: list[_Span] = []
        for s in sorted(spans, key=lambda x: (x.key, x.start)):
            if merged and merged[-1].key == s.key and s.start <= merged[-1].end:
                merged[-1] = _Span(merged[-1].start, max(merged[-1].end, s.end), s.key)
            else:
                merged.append(s)
        # 2) entre types différents, le plus prioritaire gagne ; un chevauchement partiel est
        #    étendu pour ne rien laisser dépasser
        kept: list[_Span] = []
        for s in sorted(merged, key=lambda x: (_PRIORITY[x.key], x.start)):
            hit = [k for k in kept if k.start < s.end and s.start < k.end]
            if not hit:
                kept.append(s)
            else:
                lo, hi = min(s.start, *(k.start for k in hit)), max(s.end, *(k.end for k in hit))
                best = min(hit + [s], key=lambda x: _PRIORITY[x.key])
                kept = [k for k in kept if k not in hit] + [_Span(lo, hi, best.key)]
        kept.sort(key=lambda x: x.start)
        # 3) deux adresses voisines (rue, puis code postal + ville) comptent pour une seule
        final: list[_Span] = []
        for s in kept:
            gap = text[final[-1].end : s.start] if final else "x"
            if (
                final
                and s.key == "addresses" == final[-1].key
                and re.fullmatch(r"[\s,;\-]{0,4}", gap)
            ):
                final[-1] = _Span(final[-1].start, s.end, "addresses")
            else:
                final.append(s)
        counts = dict.fromkeys(COUNT_KEYS, 0)
        out, pos = [], 0
        for s in final:
            out.append(text[pos : s.start])
            out.append(_LABELS[s.key])
            counts[s.key] += 1
            pos = s.end
        out.append(text[pos:])
        return AnonymizedText(text="".join(out), counts=counts)
