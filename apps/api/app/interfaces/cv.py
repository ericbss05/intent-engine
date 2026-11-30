from typing import Protocol

from app.domain.cv import CvParseResult


class CvError(Exception):
    """Échec de lecture d'un CV. Ne porte QUE un code technique : jamais de texte du CV
    (ni dans le message, ni dans les logs)."""

    def __init__(self, code: str) -> None:
        super().__init__(code)
        self.code = code


class CvParser(Protocol):
    """Transforme un PDF en proposition de profil. En mémoire : aucun fichier, aucun stockage."""

    def parse(self, pdf_bytes: bytes) -> CvParseResult:
        """Lève CvError (codes : cv_not_pdf, cv_too_many_pages, cv_no_text, cv_unreadable,
        cv_timeout)."""
        ...
