"""POST /cv/anonymize-preview : désactivé par défaut, ne stocke rien, no-store, limite de débit."""

import logging
from collections.abc import Callable

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.adapters.anonymizer.presidio_anonymizer import PresidioAnonymizer
from app.core.config import Settings, get_settings
from app.core.rate_limit import RateLimiter
from tests.conftest import auth
from tests.cv_factory import build_pdf, load_specs
from tests.test_cv_api import PDF, _onboard

SPEC = next(s for s in load_specs() if s["id"] == "cv01_finance_1col")
URL = "/cv/anonymize-preview"


@pytest.fixture(scope="module")
def shared_anonymizer() -> PresidioAnonymizer:
    return PresidioAnonymizer()  # chargé une fois pour tout le module (≈ 2 s)


@pytest.fixture()
def token(make_token: Callable[..., str]) -> str:
    return make_token("user_A")


def enable(app: FastAPI, anonymizer: PresidioAnonymizer, per_minute: int = 5) -> None:
    app.dependency_overrides[get_settings] = lambda: Settings(
        app_env="test", _env_file=None, anonymization_preview_enabled=True
    )
    app.state.anonymizer = anonymizer
    app.state.preview_limiter = RateLimiter(per_minute)


def post(client: TestClient, token: str, body: bytes, ctype: str = PDF):  # type: ignore[no-untyped-def]
    return client.post(URL, content=body, headers={**auth(token), "Content-Type": ctype})


def test_disabled_by_default(client: TestClient, token: str) -> None:
    _onboard(client, token)
    resp = post(client, token, build_pdf(SPEC))
    assert (resp.status_code, resp.json()["code"]) == (404, "feature_disabled")


def test_requires_authentication_and_onboarding(
    client: TestClient, app: FastAPI, shared_anonymizer: PresidioAnonymizer, token: str
) -> None:
    enable(app, shared_anonymizer)
    assert client.post(URL, content=b"x", headers={"Content-Type": PDF}).status_code == 401
    assert post(client, token, build_pdf(SPEC)).status_code == 403


def test_preview_masks_and_is_not_cacheable(
    client: TestClient, app: FastAPI, shared_anonymizer: PresidioAnonymizer, token: str
) -> None:
    enable(app, shared_anonymizer)
    _onboard(client, token)
    resp = post(client, token, build_pdf(SPEC))
    assert resp.status_code == 200
    assert resp.headers["cache-control"] == "no-store"
    body = resp.json()
    assert "[NOM]" in body["text"] and body["counts"]["names"] >= 1
    assert body["counts"]["emails"] == 1 and "@" not in body["text"]
    assert set(body) == {
        "text",
        "counts",
    }  # pas de valeurs détectées, pas de table de correspondance


def test_preview_stores_nothing_and_logs_nothing_personal(
    client: TestClient,
    app: FastAPI,
    shared_anonymizer: PresidioAnonymizer,
    token: str,
    db: Session,
    caplog: pytest.LogCaptureFixture,
) -> None:
    enable(app, shared_anonymizer)
    _onboard(client, token)
    before = db.execute(text("select count(*) from cv_profiles")).scalar()
    with caplog.at_level(logging.DEBUG):
        assert post(client, token, build_pdf(SPEC)).status_code == 200
    assert db.execute(text("select count(*) from cv_profiles")).scalar() == before
    for secret in ("Camille", "Danone", "@"):
        assert secret not in caplog.text


def test_rate_limit_is_per_user(
    client: TestClient,
    app: FastAPI,
    shared_anonymizer: PresidioAnonymizer,
    token: str,
    make_token: Callable[..., str],
) -> None:
    enable(app, shared_anonymizer, per_minute=2)
    _onboard(client, token)
    pdf = build_pdf(SPEC)
    assert post(client, token, pdf).status_code == 200
    assert post(client, token, pdf).status_code == 200
    third = post(client, token, pdf)
    assert (third.status_code, third.json()["code"]) == (429, "rate_limited")
    assert third.headers["cache-control"] == "no-store"
    other = make_token("user_B")
    _onboard(client, other)
    assert post(client, other, pdf).status_code == 200  # le compteur est par utilisateur


def test_bad_inputs_are_refused(
    client: TestClient, app: FastAPI, shared_anonymizer: PresidioAnonymizer, token: str
) -> None:
    enable(app, shared_anonymizer)
    _onboard(client, token)
    assert post(client, token, b"%PDF-1.4", "text/plain").status_code == 415
    assert post(client, token, b"MZ not a pdf").status_code == 415
    too_big = b"%PDF-" + b"0" * (4 * 1024 * 1024 + 1)
    assert post(client, token, too_big).status_code == 413


def test_text_too_long_is_refused_cleanly(client: TestClient, app: FastAPI, token: str) -> None:
    enable(app, PresidioAnonymizer(max_chars=50))
    _onboard(client, token)
    resp = post(client, token, build_pdf(SPEC))
    assert (resp.status_code, resp.json()["code"]) == (422, "anonymization_too_long")


def test_rate_limiter_window() -> None:
    limiter = RateLimiter(2, window_s=0.05)
    assert limiter.allow("a") and limiter.allow("a") and not limiter.allow("a")
    import time

    time.sleep(0.06)
    assert limiter.allow("a")
