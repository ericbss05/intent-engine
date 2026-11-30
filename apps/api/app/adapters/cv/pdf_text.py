"""Extraction du texte d'un PDF, en mémoire, dans un processus séparé avec délai maximal.

Pourquoi un processus séparé ? Un thread Python ne peut pas être interrompu : un PDF piégé
(boucle de parsing) bloquerait le serveur. Un processus, lui, peut être tué à l'heure dite.
Les octets du PDF passent par un tube (pipe) mémoire : aucun fichier n'est créé (R1).
Seul le résultat (texte ou code d'erreur) revient par le tube. Le processus fils ne renvoie
JAMAIS le message d'une exception (il pourrait contenir du texte du CV).
"""

import io
import multiprocessing as mp
from dataclasses import dataclass
from multiprocessing.connection import Connection
from typing import Any

from app.interfaces.cv import CvError


@dataclass(frozen=True)
class PdfLimits:
    max_pages: int = 5
    timeout_s: float = 15.0
    min_text_chars: int = 80  # en dessous : PDF scanné ou vide


def _page_text(page: Any) -> str:
    """Texte d'une page, en gérant les mises en page à colonnes (voir `_split_x`)."""
    words = page.extract_words(keep_blank_chars=False, use_text_flow=False)
    if not words:
        return ""
    split = _split_x(words, float(page.width))
    if split is None:
        return str(page.extract_text() or "")
    parts = []
    for box in (
        (0, 0, split, page.height),
        (split, 0, page.width, page.height),
    ):
        parts.append(str(page.crop(box).extract_text() or ""))
    return "\n".join(parts)


def _split_x(words: list[dict[str, float]], width: float) -> float | None:
    """Trouve une « gouttière » verticale (x où presque aucun mot ne passe) qui sépare la page
    en deux colonnes (ou une colonne latérale). Sinon None (page en une colonne).

    Sans cela, l'extraction mélange les lignes des deux colonnes et les titres de sections
    ne sont plus détectables. Heuristique simple, volontairement : pas de calcul de mise en page.
    """
    n = len(words)
    if n < 30:
        return None
    best: tuple[int, float] | None = None
    step = width / 100
    x = width * 0.2
    while x <= width * 0.8:
        straddling = sum(1 for w in words if w["x0"] < x < w["x1"])
        left = sum(1 for w in words if w["x1"] <= x)
        right = sum(1 for w in words if w["x0"] >= x)
        if straddling == 0 and left >= n * 0.15 and right >= n * 0.15:
            # On préfère la gouttière la plus large : on mesure l'écart libre autour de x.
            gap = _free_gap(words, x)
            if gap >= width * 0.02 and (best is None or gap > best[0]):
                best = (int(gap * 100), x)
        x += step
    return best[1] if best else None


def _free_gap(words: list[dict[str, float]], x: float) -> float:
    left_edge = max((w["x1"] for w in words if w["x1"] <= x), default=x)
    right_edge = min((w["x0"] for w in words if w["x0"] >= x), default=x)
    return right_edge - left_edge


def _worker(conn: Connection, pdf_bytes: bytes, max_pages: int) -> None:
    # Import ici : le fils (lancé en « spawn ») ne charge pdfplumber que s'il en a besoin.
    try:
        import pdfplumber

        with pdfplumber.open(io.BytesIO(pdf_bytes)) as pdf:
            if len(pdf.pages) > max_pages:
                conn.send(("error", "cv_too_many_pages"))
                return
            text = "\n".join(_page_text(p) for p in pdf.pages)
        conn.send(("ok", text))
    except Exception:
        # Pas de message d'exception : il pourrait citer du contenu du CV.
        conn.send(("error", "cv_unreadable"))
    finally:
        conn.close()


def extract_text(pdf_bytes: bytes, limits: PdfLimits | None = None) -> str:
    limits = limits or PdfLimits()
    ctx = mp.get_context("spawn")  # « fork » dans un serveur multi-threads est risqué
    parent, child = ctx.Pipe(duplex=False)
    proc = ctx.Process(target=_worker, args=(child, pdf_bytes, limits.max_pages), daemon=True)
    proc.start()
    child.close()
    try:
        if not parent.poll(limits.timeout_s):
            raise CvError("cv_timeout")
        kind, value = parent.recv()
    except EOFError as exc:  # le fils est mort sans répondre (ex. plantage mémoire)
        raise CvError("cv_unreadable") from exc
    finally:
        if proc.is_alive():
            proc.kill()
        proc.join(timeout=2)
        parent.close()
    if kind == "error":
        raise CvError(value)
    if len(value.strip()) < limits.min_text_chars:
        raise CvError("cv_no_text")
    return str(value)
