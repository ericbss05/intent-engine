"""Termes à NE PAS masquer : compétences, outils, écoles courantes, mots de titre.

Sans cette liste, le détecteur de noms prend « Excel » ou « HEC » pour des personnes. Liste
volontairement générale (écoles et outils connus), pas calquée sur un jeu de mesure.
"""

import re
import unicodedata

SCHOOLS = (
    "HEC Paris", "ESSEC", "ESCP", "EDHEC", "Sciences Po", "Dauphine", "emlyon", "EM Lyon", "KEDGE",
    "Audencia", "Skema", "NEOMA", "Grenoble École de Management", "TBS", "Toulouse Business School",
    "ICN", "IESEG", "IÉSEG", "INSEEC", "ISC Paris", "ESC", "Rennes School of Business", "BEM",
    "Montpellier Business School", "Burgundy School of Business", "EDC", "IAE", "IUT", "BUT",
    "Sorbonne", "Panthéon-Assas", "Université", "Business School", "École", "Ecole", "Institut",
    "Master", "Licence", "Bachelor", "MBA", "BTS", "DUT",
)  # fmt: skip
TITLE_WORDS = (
    "stage", "stagiaire", "alternance", "alternant", "alternante", "étudiant", "étudiante", "cv",
    "curriculum", "vitae", "recherche", "assistant", "assistante", "chargé", "chargée", "analyste",
    "responsable", "master", "licence", "finance", "marketing", "digital", "commerce", "gestion",
    "management", "supply", "chain", "data", "business", "développeur", "consultant", "consultante",
    "ingénieur", "profil", "contact", "expériences", "formation", "compétences", "langues",
    "loisirs", "tutrice", "tuteur", "tutrice", "référent", "référente", "manager", "encadrant",
    "encadrante", "maître", "stagiaire", "projet", "projets", "fin", "études", "mission", "ressources", "humaines",  # noqa: E501
)  # fmt: skip


def fold(text: str) -> str:
    """Minuscules sans accents, pour comparer."""
    text = unicodedata.normalize("NFD", text.lower())
    return "".join(c for c in text if unicodedata.category(c) != "Mn")


class AllowList:
    def __init__(self, extra_terms: set[str] | None = None) -> None:
        phrases = set(SCHOOLS) | set(extra_terms or ())
        self._phrases = {fold(p) for p in phrases}
        self._words = {
            w for p in self._phrases for w in re.findall(r"[a-z0-9+#]+", p) if len(w) > 1
        }
        # has_word() ne regarde que les mots de titre : « Paris » (dans « HEC Paris ») ne doit
        # pas empêcher de reconnaître « Paris 11e » comme une ville.
        self._title_words = {fold(w) for w in TITLE_WORDS}
        self._words |= self._title_words

    def covers(self, text: str) -> bool:
        """Vrai si le texte entier est un terme autorisé, ou ne contient que des mots autorisés."""
        key = fold(text).strip()
        if key in self._phrases:
            return True
        words = re.findall(r"[a-z0-9+#]+", key)
        return bool(words) and all(w in self._words for w in words)

    def has_word(self, text: str) -> bool:
        return any(w in self._title_words for w in re.findall(r"[a-z0-9+#]+", fold(text)))
