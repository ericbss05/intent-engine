"""Routes CV. POST /cv/parse ne stocke RIEN : le PDF reste en mémoire le temps de l'analyse.

Pourquoi le PDF arrive en CORPS BRUT (Content-Type: application/pdf) et pas en multipart ?
Les frameworks (Starlette inclus) écrivent dans un fichier temporaire les envois multipart
au-delà d'un seuil. Lire le corps brut nous garantit qu'aucun octet du CV ne touche le disque (R1).
"""

import logging
import threading
import time

from fastapi import APIRouter, Depends, Request
from starlette.concurrency import run_in_threadpool

from app.core.config import Settings, get_settings
from app.core.errors import ApiError
from app.core.security import CurrentUser
from app.domain.cv import CvParseResult
from app.interfaces.cv import CvError, CvParser
from app.routers.deps import require_onboarded

logger = logging.getLogger("app.cv")
router = APIRouter(prefix="/cv", tags=["cv"])

_STATUS = {
    "cv_not_pdf": 415,
    "cv_too_large": 413,
    "cv_too_many_pages": 422,
    "cv_no_text": 422,
    "cv_unreadable": 422,
    "cv_timeout": 422,
}
_MESSAGES = {
    "cv_not_pdf": "The file must be a PDF",
    "cv_too_large": "The file is too large",
    "cv_too_many_pages": "The PDF has too many pages",
    "cv_no_text": "No text found in the PDF (scanned or image-only file)",
    "cv_unreadable": "The PDF could not be read",
    "cv_timeout": "The PDF took too long to analyse",
}
_slots: threading.BoundedSemaphore | None = None
_slots_lock = threading.Lock()


def _get_slots(settings: Settings) -> threading.BoundedSemaphore:
    global _slots  # noqa: PLW0603 - un seul sémaphore pour tout le processus
    with _slots_lock:
        if _slots is None:
            _slots = threading.BoundedSemaphore(settings.cv_max_concurrent_parses)
        return _slots


def _fail(code: str) -> ApiError:
    return ApiError(_STATUS[code], code, _MESSAGES[code])


async def _read_pdf_body(request: Request, limit: int) -> bytes:
    """Lit le corps en mémoire en s'arrêtant dès que la limite est dépassée."""
    declared = request.headers.get("content-length")
    if declared is not None and declared.isdigit() and int(declared) > limit:
        raise _fail("cv_too_large")
    chunks: list[bytes] = []
    total = 0
    async for chunk in request.stream():
        total += len(chunk)
        if total > limit:
            raise _fail("cv_too_large")
        chunks.append(chunk)
    return b"".join(chunks)


def get_cv_parser(request: Request) -> CvParser:
    parser: CvParser = request.app.state.cv_parser
    return parser


@router.post("/parse", response_model=CvParseResult)
async def parse_cv(
    request: Request,
    _user: CurrentUser = Depends(require_onboarded),
    parser: CvParser = Depends(get_cv_parser),
    settings: Settings = Depends(get_settings),
) -> CvParseResult:
    content_type = request.headers.get("content-type", "").split(";")[0].strip().lower()
    if content_type != "application/pdf":
        raise _fail("cv_not_pdf")
    # Réponses et logs : jamais de donnée du CV, seulement un code technique.
    slots = _get_slots(settings)
    if not slots.acquire(blocking=False):
        raise ApiError(429, "cv_busy", "Too many analyses in progress, retry shortly")
    started = time.perf_counter()
    try:
        data = await _read_pdf_body(request, settings.cv_max_bytes)
        result = await run_in_threadpool(parser.parse, data)
    except CvError as exc:
        logger.info(
            f"cv_parse_failed_{exc.code}",
            extra={"event": f"cv_parse_failed_{exc.code}"},
        )
        raise _fail(exc.code if exc.code in _STATUS else "cv_unreadable") from None
    finally:
        slots.release()
    logger.info(
        "cv_parsed",
        extra={"event": "cv_parsed", "duration_ms": round((time.perf_counter() - started) * 1000)},
    )
    return result
