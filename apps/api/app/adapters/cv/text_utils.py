"""Normalisation de texte pour la détection (sans accents, minuscules)."""

import unicodedata


def normalize(text: str) -> str:
    """Minuscules sans accents, EN CONSERVANT la longueur : l'indice d'un caractère dans le
    texte normalisé est le même que dans l'original (utile pour retrouver le terme trouvé)."""
    out: list[str] = []
    for ch in text:
        base = "".join(
            c for c in unicodedata.normalize("NFD", ch) if unicodedata.category(c) != "Mn"
        )
        folded = base.lower()
        out.append(folded if len(folded) == 1 else ch.lower()[:1] or " ")
    return "".join(out)


def clean_line(line: str) -> str:
    """Retire puces et espaces superflus d'une ligne."""
    return line.strip().lstrip("•▪◦●·*-–—►>").strip()
