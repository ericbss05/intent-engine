"""Endpoint POST /cv/parse : droits, limites, et surtout NON-STOCKAGE du CV (R1)."""

import json
import logging
import os
import tempfile
from collections.abc import Callable, Iterator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine, text
from sqlalchemy.orm import Session

from app.domain.cv import CvProfile
from tests.conftest import auth
from tests.cv_factory import build_pdf, load_specs

SPEC = next(s for s in load_specs() if s["id"] == "cv01_finance_1col")
PREFS = {
    "contract_type": "stage",
    "duration_months": 6,
    "target_role": "Contrôleur de gestion",
    "sectors": ["informatique_telecoms"],
    "zone": {"location": "75", "radius_km": 30},
    "company_size": ["50-249"],
}
PDF = "application/pdf"


@pytest.fixture()
def token(make_token: Callable[..., str]) -> str:
    return make_token("user_A")


def _acknowledge_notice(client: TestClient, token: str) -> None:
    version = client.get("/reference/consent-texts").json()["privacy_notice"]["version"]
    body = {"granted": True, "version_text": version}
    resp = client.put("/me/consents/privacy_notice", json=body, headers=auth(token))
    assert resp.status_code == 200


def _onboard(client: TestClient, token: str) -> None:
    """18 ans + notice de confidentialité + questionnaire (PAS le consentement IA)."""
    adult = client.post("/me/adult-confirmation", json={"confirmed": True}, headers=auth(token))
    assert adult.status_code == 200
    _acknowledge_notice(client, token)
    assert client.put("/me/preferences", json=PREFS, headers=auth(token)).status_code == 200


def _post(client: TestClient, token: str, body: bytes, content_type: str = PDF):  # type: ignore[no-untyped-def]
    return client.post(
        "/cv/parse", content=body, headers={**auth(token), "Content-Type": content_type}
    )


def test_requires_authentication(client: TestClient) -> None:
    assert client.post("/cv/parse", content=b"x", headers={"Content-Type": PDF}).status_code == 401


def test_requires_adult_confirmation(client: TestClient, token: str) -> None:
    assert _post(client, token, build_pdf(SPEC)).status_code == 403


def test_requires_privacy_notice(client: TestClient, token: str) -> None:
    client.post("/me/adult-confirmation", json={"confirmed": True}, headers=auth(token))
    client.put("/me/preferences", json=PREFS, headers=auth(token))
    resp = _post(client, token, build_pdf(SPEC))
    assert (resp.status_code, resp.json()["code"]) == (403, "onboarding_required")


def test_requires_questionnaire(client: TestClient, token: str) -> None:
    h = auth(token)
    client.post("/me/adult-confirmation", json={"confirmed": True}, headers=h)
    version = client.get("/reference/consent-texts").json()["privacy_notice"]["version"]
    client.put(
        "/me/consents/privacy_notice", json={"granted": True, "version_text": version}, headers=h
    )
    resp = _post(client, token, build_pdf(SPEC))
    assert (resp.status_code, resp.json()["code"]) == (403, "onboarding_required")


def test_ai_consent_is_not_required(client: TestClient, token: str) -> None:
    _onboard(client, token)  # ne donne PAS le consentement IA
    assert _post(client, token, build_pdf(SPEC)).status_code == 200


def test_parse_returns_a_draft(client: TestClient, token: str) -> None:
    _onboard(client, token)
    resp = _post(client, token, build_pdf(SPEC))
    assert resp.status_code == 200
    body = resp.json()
    assert {"id": "excel", "label": "Excel"} in body["profile_draft"]["skills"]
    assert body["evidence"]["Excel"]
    CvProfile.model_validate(body["profile_draft"])  # le brouillon respecte le schéma


@pytest.mark.parametrize(
    ("body", "content_type", "status", "code"),
    [
        (b"%PDF-1.4 fake", "text/plain", 415, "cv_not_pdf"),
        (b"MZ not a pdf", PDF, 415, "cv_not_pdf"),  # bon type MIME déclaré, mauvaise signature
        (b"%PDF-1.4\n" + b"0" * 100, PDF, 422, None),  # signature OK, contenu invalide
    ],
)
def test_rejects_bad_files(
    client: TestClient, token: str, body: bytes, content_type: str, status: int, code: str | None
) -> None:
    _onboard(client, token)
    resp = _post(client, token, body, content_type)
    assert resp.status_code == status
    if code:
        assert resp.json()["code"] == code


def test_rejects_scanned_pdf(client: TestClient, token: str) -> None:
    _onboard(client, token)
    scan = next(s for s in load_specs() if s["layout"] == "image_only")
    resp = _post(client, token, build_pdf(scan))
    assert (resp.status_code, resp.json()["code"]) == (422, "cv_no_text")


def test_rejects_files_over_4_mb(client: TestClient, token: str) -> None:
    _onboard(client, token)
    resp = _post(client, token, b"%PDF-" + b"0" * (4 * 1024 * 1024))
    assert (resp.status_code, resp.json()["code"]) == (413, "cv_too_large")


def _all_database_text(engine: Engine) -> str:
    """Tout le contenu de toutes les tables, sérialisé en texte (pour y chercher un intrus)."""
    parts: list[str] = []
    with engine.connect() as conn:
        tables = conn.execute(
            text("select tablename from pg_tables where schemaname = 'public'")
        ).scalars()
        for name in tables.all():
            rows = conn.execute(text(f'select row_to_json(t)::text from "{name}" t')).scalars()  # noqa: S608
            parts.extend(rows.all())
    return "\n".join(parts)


def _files_under(*roots: str) -> set[str]:
    """Fichiers existant sous ces dossiers (dossiers illisibles ignorés)."""
    found: set[str] = set()
    for root in roots:
        for dirpath, _dirs, files in os.walk(root, onerror=lambda _e: None):
            found.update(os.path.join(dirpath, f) for f in files)
    return found


# Dossiers où un CV pourrait « fuiter » : temporaire du système (varie selon l'OS : /tmp sous
# Linux, /var/folders/... sous macOS), /tmp, /var/tmp, et le dossier courant.
WATCHED = sorted({tempfile.gettempdir(), "/tmp", "/var/tmp", str(Path.cwd())})  # noqa: S108


@pytest.fixture()
def canary_pdf() -> Iterator[tuple[bytes, list[str]]]:
    """CV dont certains mots sont uniques : on les cherchera partout après l'analyse."""
    spec = json.loads(json.dumps(SPEC))
    canaries = ["QZXCANARYALPHA", "QZXCANARYBETA"]
    spec["sections"][1]["lines"][0] = f"Stagiaire {canaries[0]} - Entreprise {canaries[1]}"
    yield build_pdf(spec), canaries


def test_cv_is_neither_stored_nor_logged(
    client: TestClient,
    token: str,
    engine: Engine,
    db: Session,
    canary_pdf: tuple[bytes, list[str]],
    caplog: pytest.LogCaptureFixture,
    capfd: pytest.CaptureFixture[str],
) -> None:
    pdf, canaries = canary_pdf
    _onboard(client, token)
    before = _files_under(*WATCHED)
    with caplog.at_level(logging.DEBUG):
        resp = _post(client, token, pdf)
    assert resp.status_code == 200
    assert canaries[0] in resp.text  # preuve que le texte a bien été lu...

    # 1) Base : aucune table ne contient le texte (ni le PDF).
    database = _all_database_text(engine)
    assert not any(c in database for c in canaries)
    assert "%PDF" not in database
    # 2) Disque : aucun nouveau fichier dans les dossiers surveillés.
    created = {f for f in _files_under(*WATCHED) - before if "__pycache__" not in f}
    assert created == set(), f"files written to disk: {created}"
    # 3) Logs (journaux Python ET sortie standard/erreur, y compris du processus fils).
    logged = caplog.text + "".join(capfd.readouterr())
    assert not any(c in logged for c in canaries)
    assert "Camille" not in logged and "Danone" not in logged
    assert "cv_parsed" in logged  # on logge l'événement, pas le contenu


def test_error_messages_do_not_contain_cv_text(
    client: TestClient, token: str, caplog: pytest.LogCaptureFixture
) -> None:
    _onboard(client, token)
    broken = build_pdf(SPEC)[:300]
    with caplog.at_level(logging.DEBUG):
        resp = _post(client, token, broken)
    assert resp.status_code == 422
    assert "Camille" not in resp.text and "Danone" not in resp.text
    assert "Camille" not in caplog.text and "Danone" not in caplog.text


def test_parse_leaves_database_unchanged(client: TestClient, token: str, engine: Engine) -> None:
    _onboard(client, token)
    before = _all_database_text(engine)
    assert _post(client, token, build_pdf(SPEC)).status_code == 200
    assert _all_database_text(engine) == before
