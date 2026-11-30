import logging
import time
from collections.abc import Awaitable, Callable

from fastapi import FastAPI, Request, Response
from fastapi.middleware.cors import CORSMiddleware

from app.adapters.anonymizer.presidio_anonymizer import PresidioAnonymizer
from app.adapters.clerk import ClerkIdentityProvider
from app.adapters.cv.pdf_text import PdfLimits
from app.adapters.cv.rules_parser import RulesCvParser
from app.adapters.cv.skills import SkillMatcher, load_skills_file
from app.core.config import Settings, get_settings
from app.core.db import init_db
from app.core.errors import register_error_handlers
from app.core.logging import configure_logging
from app.core.rate_limit import RateLimiter
from app.core.security import JwksKeyProvider, TokenVerifier
from app.domain.reference import load_reference_data
from app.routers import admin, consents, cv, health, me, preferences, reference, webhooks

logger = logging.getLogger("app.request")


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or get_settings()
    configure_logging(settings.log_level)
    init_db(settings)

    # Pas de documentation interactive publique en production.
    docs_enabled = settings.app_env != "production"
    app = FastAPI(
        title="stage-finder API",
        docs_url="/docs" if docs_enabled else None,
        redoc_url=None,
        openapi_url="/openapi.json" if docs_enabled else None,
    )

    # CORS : le navigateur n'autorise le front à lire nos réponses que depuis
    # les origines listées. Les en-têtes autorisés sont restreints au strict nécessaire.
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.allowed_origins,
        allow_methods=["GET", "POST", "PUT", "DELETE"],
        allow_headers=["Authorization", "Content-Type"],
    )

    @app.middleware("http")
    async def log_requests(
        request: Request, call_next: Callable[[Request], Awaitable[Response]]
    ) -> Response:
        start = time.perf_counter()
        response = await call_next(request)
        if request.url.path == "/cv/anonymize-preview":
            # Même les erreurs (429, 422…) : rien de cette route ne doit être mis en cache.
            response.headers["Cache-Control"] = "no-store"
            response.headers["Pragma"] = "no-cache"
        logger.info(
            "request",
            extra={
                "method": request.method,
                "path": request.url.path,  # sans query string (pourrait contenir des données)
                "status_code": response.status_code,
                "duration_ms": round((time.perf_counter() - start) * 1000, 1),
            },
        )
        return response

    register_error_handlers(app)

    # Données de référence validées au démarrage (échec = l'application ne démarre pas).
    app.state.reference = load_reference_data(settings.resolved_data_dir)

    # Parseur de CV à règles : le dictionnaire est validé ici (échec = pas de démarrage).
    skills_file = load_skills_file(settings.resolved_data_dir / "skills_dictionary.json")
    skill_matcher = SkillMatcher(skills_file)
    app.state.skill_matcher = skill_matcher
    app.state.cv_parser = RulesCvParser(
        skill_matcher,
        PdfLimits(max_pages=settings.cv_max_pages, timeout_s=settings.cv_parse_timeout_s),
    )

    # Anonymisation : modèle chargé UNE fois ici, seulement si l'aperçu est activé.
    app.state.preview_limiter = RateLimiter(settings.anonymization_preview_per_minute)
    if settings.anonymization_preview_enabled:
        allow_terms = {e.label for e in skills_file.skills.values()}
        for entry in skills_file.skills.values():
            allow_terms |= set(entry.synonyms) | set(entry.ambiguous_terms)
        app.state.anonymizer = PresidioAnonymizer(
            model=settings.anonymization_model,
            allow_terms=allow_terms,
            max_chars=settings.anonymization_max_chars,
            timeout_s=settings.anonymization_timeout_s,
        )

    # Services externes, accrochés à l'application (remplaçables par des faux dans les tests).
    if settings.clerk_jwt_issuer:
        app.state.token_verifier = TokenVerifier(
            issuer=settings.clerk_jwt_issuer,
            authorized_parties=settings.allowed_origins,
            key_provider=JwksKeyProvider(settings.clerk_jwt_issuer),
        )
    if settings.clerk_webhook_secret:
        app.state.clerk_webhook_secret = settings.clerk_webhook_secret.get_secret_value()
    if settings.clerk_secret_key:
        app.state.identity_provider = ClerkIdentityProvider(
            settings.clerk_secret_key.get_secret_value()
        )

    app.include_router(health.router)
    app.include_router(me.router)
    app.include_router(admin.router)
    app.include_router(preferences.router)
    app.include_router(consents.router)
    app.include_router(cv.router)
    app.include_router(reference.router)
    app.include_router(webhooks.router)
    return app


app = create_app()
