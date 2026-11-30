"""Profils CV validés : versions, concurrence, bornes, isolation (R3), lien avec le dictionnaire."""

import threading
from collections.abc import Callable
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine, func, select
from sqlalchemy.orm import Session, sessionmaker

from app.core.errors import ApiError
from app.domain.cv import CvProfile, SkillItem
from app.domain.models import CvProfileRecord
from app.services import cv_profiles
from tests.conftest import auth
from tests.cv_factory import get_matcher
from tests.test_cv_api import PREFS, _acknowledge_notice, _onboard  # noqa: F401

MATCHER = get_matcher()


def _profile(label: str = "Excel", skill_id: str | None = "excel") -> CvProfile:
    return CvProfile(skills=[SkillItem(id=skill_id, label=label)])


def _valid_body(**overrides: Any) -> dict[str, Any]:
    body: dict[str, Any] = {
        "skills": [{"id": "excel", "label": "Excel"}, {"id": None, "label": "Pilotage de KPI"}],
        "languages": [{"lang": "en", "level": "C1"}],
        "certifications": ["TOEIC 905"],
        "education": [{"degree": "Master Finance", "school": "ESC", "start": "2023", "end": None}],
        "experiences": [
            {"title": "Stagiaire", "company": "ACME", "start": "2024-06", "end": "2024-08",
             "summary": "Reporting mensuel."}
        ],
    }  # fmt: skip
    body.update(overrides)
    return body


@pytest.fixture()
def token(make_token: Callable[..., str]) -> str:
    return make_token("user_A")


# --- Service : versions et purge ---


def test_versions_increase_and_only_last_three_are_kept(db: Session) -> None:
    for _ in range(5):
        cv_profiles.save_profile(db, "user_A", _profile(), MATCHER)
        db.commit()
    versions = db.scalars(
        select(CvProfileRecord.version).where(CvProfileRecord.user_id == "user_A")
    ).all()
    assert sorted(versions) == [3, 4, 5]
    latest = cv_profiles.get_latest(db, "user_A")
    assert latest is not None and latest.version == 5
    assert latest.dictionary_version == MATCHER.version


def test_isolation_between_users(db: Session) -> None:
    cv_profiles.save_profile(db, "user_A", _profile(), MATCHER)
    cv_profiles.save_profile(db, "user_B", _profile("SQL", "sql"), MATCHER)
    db.commit()
    a, b = cv_profiles.get_latest(db, "user_A"), cv_profiles.get_latest(db, "user_B")
    assert a is not None and b is not None
    assert a.skills[0]["id"] == "excel" and b.skills[0]["id"] == "sql"
    assert cv_profiles.get_latest(db, "user_C") is None
    # Les versions sont numérotées PAR étudiant.
    assert a.version == 1 and b.version == 1


def test_concurrent_saves_never_duplicate_versions(engine: Engine, db: Session) -> None:
    factory = sessionmaker(engine, expire_on_commit=False)
    cv_profiles.save_profile(db, "user_A", _profile(), MATCHER)
    db.commit()
    barrier = threading.Barrier(3)
    outcomes: list[str] = []

    def worker() -> None:
        with factory() as session:
            barrier.wait()
            try:
                cv_profiles.save_profile(session, "user_A", _profile("SQL", "sql"), MATCHER)
                session.commit()
                outcomes.append("ok")
            except ApiError as exc:
                session.rollback()
                outcomes.append(exc.code)

    threads = [threading.Thread(target=worker) for _ in range(3)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert outcomes == ["ok"] * 3, outcomes  # rejouées après conflit, jamais d'erreur 500
    with factory() as session:
        versions = sorted(
            session.scalars(
                select(CvProfileRecord.version).where(CvProfileRecord.user_id == "user_A")
            ).all()
        )
    assert versions == [2, 3, 4]  # 4 enregistrements au total, 3 conservés, sans doublon


def test_persistent_conflict_returns_409_not_500(
    db: Session, monkeypatch: pytest.MonkeyPatch
) -> None:
    cv_profiles.save_profile(db, "user_A", _profile(), MATCHER)
    db.commit()
    monkeypatch.setattr(cv_profiles, "_next_version", lambda _db, _uid: 1)  # toujours en conflit
    with pytest.raises(ApiError) as exc:
        cv_profiles.save_profile(db, "user_A", _profile(), MATCHER)
    assert (exc.value.status_code, exc.value.code) == (409, "cv_profile_conflict")
    # La transaction reste utilisable après les échecs (points de sauvegarde).
    assert db.scalar(select(func.count()).select_from(CvProfileRecord)) == 1


# --- Service : lien avec le dictionnaire ---


def test_skill_ids_are_controlled_by_the_server(db: Session) -> None:
    profile = CvProfile(
        skills=[
            SkillItem(id="sql", label="un texte libre déguisé"),  # id connu : libellé officiel
            SkillItem(id=None, label="PostgreSQL"),  # synonyme -> même id : doublon retiré
            SkillItem(id=None, label="Pilotage de KPI"),  # ajout libre : id null
            SkillItem(id=None, label="power bi"),  # libellé du dictionnaire : id retrouvé
        ]
    )
    row = cv_profiles.save_profile(db, "user_A", profile, MATCHER)
    assert row.skills == [
        {"id": "sql", "label": "SQL"},
        {"id": None, "label": "Pilotage de KPI"},
        {"id": "power_bi", "label": "Power BI"},
    ]


def test_unknown_skill_id_is_refused(db: Session) -> None:
    with pytest.raises(ApiError) as exc:
        cv_profiles.save_profile(db, "user_A", _profile("X", "does_not_exist"), MATCHER)
    assert exc.value.code == "unknown_skill_id"


# --- API ---


def test_profile_routes_require_onboarding(client: TestClient, token: str) -> None:
    assert client.get("/cv/profile", headers=auth(token)).status_code == 403
    assert client.post("/cv/profile", json=_valid_body(), headers=auth(token)).status_code == 403
    assert client.get("/cv/profile").status_code == 401


def test_save_then_read_latest_profile(client: TestClient, token: str) -> None:
    _onboard(client, token)
    assert client.get("/cv/profile", headers=auth(token)).status_code == 404
    first = client.post("/cv/profile", json=_valid_body(), headers=auth(token))
    assert first.status_code == 201 and first.json()["version"] == 1
    second_body = _valid_body(certifications=[])
    assert client.post("/cv/profile", json=second_body, headers=auth(token)).json()["version"] == 2
    latest = client.get("/cv/profile", headers=auth(token)).json()
    assert latest["version"] == 2 and latest["profile"]["certifications"] == []
    assert latest["dictionary_version"] == MATCHER.version
    assert {"id": None, "label": "Pilotage de KPI"} in latest["profile"]["skills"]


def test_other_user_cannot_read_my_profile(
    client: TestClient, make_token: Callable[..., str], token: str
) -> None:
    _onboard(client, token)
    client.post("/cv/profile", json=_valid_body(), headers=auth(token))
    other = make_token("user_B")
    _onboard(client, other)
    assert client.get("/cv/profile", headers=auth(other)).status_code == 404


def test_server_owned_fields_cannot_be_sent(client: TestClient, token: str) -> None:
    _onboard(client, token)
    for extra in ({"dictionary_version": "x"}, {"evidence": {"SQL": "x"}}, {"version": 99}):
        resp = client.post("/cv/profile", json=_valid_body(**extra), headers=auth(token))
        assert resp.status_code == 422, extra


@pytest.mark.parametrize(
    "field",
    ["name", "email", "phone", "address", "birth_date", "photo", "raw_text", "nationality"],
)
def test_identifying_fields_are_refused(client: TestClient, token: str, field: str) -> None:
    _onboard(client, token)
    resp = client.post("/cv/profile", json=_valid_body(**{field: "x"}), headers=auth(token))
    assert resp.status_code == 422
    # Le message nomme le champ refusé, jamais la valeur reçue.
    assert resp.json()["message"] == f"Invalid profile: {field}"


def _exp(**kw: Any) -> dict[str, Any]:
    return {"title": "Stagiaire", **kw}


@pytest.mark.parametrize(
    ("override"),
    [
        {"skills": [{"id": None, "label": f"skill {i}"} for i in range(101)]},
        {"experiences": [_exp(summary="ok") for _ in range(21)]},
        {"certifications": [f"cert {i}" for i in range(31)]},
        {"education": [{"degree": f"d{i}"} for i in range(16)]},
        {"languages": [{"lang": "en", "level": "C1"}] * 16},
        {"skills": [{"id": None, "label": "x" * 121}]},
        {"experiences": [_exp(summary="x" * 301)]},
        {"experiences": [_exp(title="x" * 121)]},
        {"experiences": [_exp(start="2024")]},  # expérience : AAAA-MM obligatoire
        {"experiences": [_exp(start="2024-13")]},
        {"experiences": [_exp(start="06/2024")]},
        {"education": [{"degree": "d", "start": "2024-6"}]},
        {"languages": [{"lang": "english", "level": "C1"}]},
        {"languages": [{"lang": "en", "level": "expert"}]},
        {"skills": [{"id": None, "label": "<script>alert(1)</script>"}]},
        {"skills": [{"id": "Bad Id!", "label": "x"}]},
        {"skills": [{"id": None, "label": "SQL"}, {"id": None, "label": "sql"}]},  # doublon
        {"skills": [{"id": None, "label": ""}]},
    ],
)
def test_bounds_and_formats(client: TestClient, token: str, override: dict[str, Any]) -> None:
    _onboard(client, token)
    resp = client.post("/cv/profile", json=_valid_body(**override), headers=auth(token))
    assert resp.status_code == 422, resp.text
    assert resp.json()["code"] == "validation_error"


def test_limits_are_accepted_at_the_boundary(client: TestClient, token: str) -> None:
    _onboard(client, token)
    body = _valid_body(
        skills=[{"id": None, "label": f"s{i}"} for i in range(100)],
        experiences=[_exp(summary="x" * 300, start="2024-01", end=None)] * 20,
    )
    assert client.post("/cv/profile", json=body, headers=auth(token)).status_code == 201


def test_oversized_body_is_refused(client: TestClient, token: str) -> None:
    _onboard(client, token)
    big = '{"skills": [], "certifications": ["' + "x" * (70 * 1024) + '"]}'
    resp = client.post(
        "/cv/profile",
        content=big,
        headers={**auth(token), "Content-Type": "application/json"},
    )
    assert resp.status_code == 413


def test_wrong_content_type_is_refused(client: TestClient, token: str) -> None:
    _onboard(client, token)
    resp = client.post(
        "/cv/profile", content="{}", headers={**auth(token), "Content-Type": "text/plain"}
    )
    assert resp.status_code == 415


def test_dates_must_be_strict_in_model() -> None:
    from pydantic import ValidationError

    with pytest.raises(ValidationError):
        CvProfile.model_validate({"experiences": [{"title": "t", "start": "2024"}]})
    assert CvProfile.model_validate({"experiences": [{"title": "t", "start": None}]})
