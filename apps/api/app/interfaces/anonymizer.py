from typing import Protocol

from pydantic import BaseModel

COUNT_KEYS = ("names", "emails", "phones", "urls", "addresses", "birth_dates", "nir", "iban")


class AnonymizedText(BaseModel):
    """Texte masqué + NOMBRE de détections par type. Jamais les valeurs détectées, et aucune
    table de correspondance (« [NOM] » -> vrai nom) n'est conservée nulle part."""

    text: str
    counts: dict[str, int]


class AnonymizationError(Exception):
    """Échec de l'anonymisation. Message FIXE : jamais de texte du CV ni de valeur détectée.
    L'appelant doit échouer « fermé » : en cas d'erreur, rien ne part vers un LLM."""

    def __init__(self, code: str = "anonymization_failed") -> None:
        super().__init__(code)
        self.code = code  # « anonymization_failed » | « anonymization_too_long » | « anonymization_timeout »


class Anonymizer(Protocol):
    """Masque les informations identifiantes d'un texte de CV. En mémoire, sans réseau."""

    def anonymize(self, text: str) -> AnonymizedText:
        """Lève AnonymizationError (jamais une exception qui porte du texte)."""
        ...
