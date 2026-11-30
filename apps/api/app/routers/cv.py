"""Routes CV. POST /cv/parse ne stocke RIEN : le PDF reste en mémoire le temps de l'analyse.

Pourquoi le PDF arrive en CORPS BRUT (Content-Type: application/pdf) et pas en multipart ?
Les frameworks (Starlette inclus) écrivent dans un fichier temporaire les envois multipart
au-delà d'un seuil. Lire le corps brut nous garantit qu'aucun octet du CV ne touche le disque (R1).
"""

import asyncio
import logging
import threading
import time
from datetime import datetime

from fastapi import APIRouter, Depends, Request, Response
from pydantic import BaseModel, ValidationError
from sqlalchemy.orm import Session
from starlette.concurrency import run_in_threadpool

from app.adapters.cv.skills import SkillMatcher
from app.core.config import Settings, get_settings
from app.core.db import get_db
from app.core.errors import ApiError
from app.core.rate_limit import RateLimiter
from app.core.security import CurrentUser
from app.domain.cv import CvParseResult, CvProfile
from app.domain.models import CvProfileRecord
from app.interfaces.anonymizer import AnonymizationError, AnonymizedText, Anonymizer
from app.interfaces.cv import CvError, CvParser
from app.routers.deps import require_onboarded
from app.services import cv_profiles as service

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


async def _read_body(request: Request, limit: int) -> bytes:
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
        data = await _read_body(request, settings.cv_max_bytes)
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


_ANON_STATUS = {
    "anonymization_too_long": (422, "The CV text is too long to be anonymised"),
    "anonymization_timeout": (504, "The anonymisation took too long"),
    "anonymization_failed": (500, "The anonymisation failed"),
}


@router.post("/anonymize-preview", response_model=AnonymizedText)
async def anonymize_preview(
    request: Request,
    response: Response,
    user: CurrentUser = Depends(require_onboarded),
    settings: Settings = Depends(get_settings),
) -> AnonymizedText:
    """Montre ce qui serait envoyé à une IA : le texte du CV avec les masques. Ne stocke RIEN
    (ni PDF, ni texte, ni résultat) et n'appelle aucune IA. Désactivé par défaut."""
    if not settings.anonymization_preview_enabled:
        raise ApiError(404, "feature_disabled", "This feature is not enabled")
    response.headers["Cache-Control"] = "no-store"
    response.headers["Pragma"] = "no-cache"
    limiter: RateLimiter = request.app.state.preview_limiter
    if not limiter.allow(user.user_id):
        raise ApiError(429, "rate_limited", "Too many previews, retry in a minute")
    content_type = request.headers.get("content-type", "").split(";")[0].strip().lower()
    if content_type != "application/pdf":
        raise _fail("cv_not_pdf")
    slots = _get_slots(settings)
    if not slots.acquire(blocking=False):
        raise ApiError(429, "cv_busy", "Too many analyses in progress, retry shortly")
    anonymizer: Anonymizer = request.app.state.anonymizer
    try:
        data = await _read_body(request, settings.cv_max_bytes)
        text = await run_in_threadpool(request.app.state.cv_parser.extract_text, data)
        try:
            result = await asyncio.wait_for(
                run_in_threadpool(anonymizer.anonymize, text), settings.anonymization_timeout_s + 1
            )
        except TimeoutError:
            raise AnonymizationError("anonymization_timeout") from None
    except CvError as exc:
        logger.info("anonymize_preview_failed", extra={"event": f"cv_parse_failed_{exc.code}"})
        raise _fail(exc.code if exc.code in _STATUS else "cv_unreadable") from None
    except AnonymizationError as exc:
        code = exc.code if exc.code in _ANON_STATUS else "anonymization_failed"
        logger.info("anonymize_preview_failed", extra={"event": code})
        status, message = _ANON_STATUS[code]
        raise ApiError(status, code, message) from None
    finally:
        slots.release()
    logger.info("anonymize_preview", extra={"event": "anonymize_preview"})
    return result


class CvProfileOut(BaseModel):
    version: int
    dictionary_version: str
    created_at: datetime
    profile: CvProfile


def _to_out(row: CvProfileRecord) -> CvProfileOut:
    # Validé de nouveau à la sortie : une ligne corrompue devient une erreur, pas une fuite.
    return CvProfileOut(
        version=row.version,
        dictionary_version=row.dictionary_version,
        created_at=row.created_at,
        profile=CvProfile.model_validate(
            {
                "skills": row.skills,
                "languages": row.languages,
                "certifications": row.certifications,
                "education": row.education,
                "experiences": row.experiences,
            }
        ),
    )


@router.post("/profile", response_model=CvProfileOut, status_code=201)
async def save_profile(
    request: Request,
    user: CurrentUser = Depends(require_onboarded),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> CvProfileOut:
    """Enregistre le profil VALIDÉ par l'étudiant (nouvelle version). Le corps est borné :
    sans cela, ces champs pourraient servir à stocker du texte arbitraire."""
    content_type = request.headers.get("content-type", "").split(";")[0].strip().lower()
    if content_type != "application/json":
        raise ApiError(415, "unsupported_media_type", "Send application/json")
    raw = await _read_body(request, settings.cv_profile_max_bytes)
    try:
        profile = CvProfile.model_validate_json(raw)
    except ValidationError as exc:
        # Seulement les emplacements des champs invalides, jamais les valeurs reçues.
        fields = sorted({".".join(str(p) for p in e["loc"]) for e in exc.errors()})
        raise ApiError(422, "validation_error", "Invalid profile: " + ", ".join(fields)) from None
    matcher: SkillMatcher = request.app.state.skill_matcher
    return _to_out(service.save_profile(db, user.user_id, profile, matcher))


@router.get("/profile", response_model=CvProfileOut)
def get_profile(
    user: CurrentUser = Depends(require_onboarded), db: Session = Depends(get_db)
) -> CvProfileOut:
    row = service.get_latest(db, user.user_id)
    if row is None:
        raise ApiError(404, "cv_profile_not_found", "No validated CV profile yet")
    return _to_out(row)
