"""Anonymiseur : cas difficiles, propagation, robustesse (ReDoS), aucun réseau, aucune fuite."""

import hashlib
import socket
import time
from pathlib import Path

import pytest

from app.adapters.anonymizer.presidio_anonymizer import PresidioAnonymizer
from app.interfaces.anonymizer import AnonymizationError

FROZEN = Path(__file__).resolve().parents[3] / "data" / "eval" / "anonymization" / "test"


@pytest.fixture(scope="module")
def anon() -> PresidioAnonymizer:
    return PresidioAnonymizer(allow_terms={"Excel", "SQL", "Power BI", "Python", "SAP"})


def assert_no_leak(captured: str, secrets: list[str]) -> None:
    """Détecteur de fuite réutilisé par les tests ; testé lui-même plus bas."""
    for secret in secrets:
        assert secret.lower() not in captured.lower(), "leak detected"


def run(anon: PresidioAnonymizer, text: str) -> str:
    return anon.anonymize(text).text


@pytest.mark.parametrize(
    ("text", "secrets"),
    [
        ("Jean-Baptiste de la Fontaine\nÉtudiant\nEXPÉRIENCES\nStage", ["Fontaine", "Baptiste"]),
        ("Thi Mai Nguyen\nÉtudiante\nEXPÉRIENCES\nStage", ["Nguyen", "Thi Mai"]),
        ("DURAND Camille\nÉtudiante\nEXPÉRIENCES\nStage", ["DURAND", "Camille"]),
        ("Camille DURAND\nÉtudiante\nEXPÉRIENCES\nStage", ["DURAND", "Camille"]),
        ("LUCIE MARTIN\nÉtudiante\nEXPÉRIENCES\nStage", ["MARTIN", "LUCIE"]),
        ("Anna Kowalski\nEXPÉRIENCES\nStage", ["Kowalski"]),
    ],
)
def test_hard_names(anon: PresidioAnonymizer, text: str, secrets: list[str]) -> None:
    out = run(anon, text)
    assert_no_leak(out, secrets)
    assert "[NOM]" in out


@pytest.mark.parametrize(
    ("text", "secret"),
    [
        ("camille.durand@gmail.com", "durand"),
        ("c.durand+stage@outlook.fr", "durand"),
        ("https://www.linkedin.com/in/camille-durand-12", "durand"),
        ("github.com/cdurand", "cdurand"),
        ("06 12 34 56 78", "12 34 56"),
        ("06.12.34.56.78", "12.34.56"),
        ("+33 6 12 34 56 78", "12 34 56"),
        ("+33 (0)6 12 34 56 78", "12 34 56"),
        ("0612345678", "12345678"),
        ("N° sécu : 2 04 08 06 983 550 88", "983 550"),
        ("IBAN : FR76 3000 6000 0112 3456 7890 189", "3456 7890"),
        ("Né le 22/10/2003 à Lille", "22/10/2003"),
        ("Née le 3 mars 2002", "mars 2002"),
    ],
)
def test_patterns(anon: PresidioAnonymizer, text: str, secret: str) -> None:
    assert_no_leak(run(anon, text), [secret])


def test_multiline_address_and_header_city(anon: PresidioAnonymizer) -> None:
    text = (
        "Camille Durand\nÉtudiante\n12 rue des Lilas\n69003 Lyon\nParis 11e\n"
        "camille@free.fr\nEXPÉRIENCES\nStagiaire - Danone, Nantes\n"
    )
    out = run(anon, text)
    assert_no_leak(out, ["Lilas", "69003", "Lyon", "Paris"])
    assert "Nantes" in out and "Danone" in out  # les villes hors en-tête restent


def test_overseas_postcode(anon: PresidioAnonymizer) -> None:
    out = run(anon, "Camille Durand\n3 allée Basse, 97232 Le Lamentin\nEXPÉRIENCES\n")
    assert_no_leak(out, ["97232", "Lamentin"])


def test_skills_tools_and_schools_are_kept(anon: PresidioAnonymizer) -> None:
    text = (
        "Camille Durand\nCOMPÉTENCES\nExcel, SQL, Power BI, Python, SAP\n"
        "FORMATION\nHEC Paris, ESSEC\n"
    )
    out = run(anon, text)
    for kept in ("Excel", "SQL", "Power BI", "Python", "SAP", "HEC Paris", "ESSEC"):
        assert kept in out


def test_name_found_in_header_is_masked_everywhere(anon: PresidioAnonymizer) -> None:
    """Propagation : le nom du candidat, repéré en en-tête, est masqué partout ailleurs."""
    text = (
        "Camille DURAND\nÉtudiante\nPROFIL\nJe m'appelle Camille. Durand est mon nom de famille.\n"
        "EXPÉRIENCES\nStagiaire - Danone\n- Camille a géré le reporting (DURAND, C.)\n"
    )
    out = run(anon, text)
    assert "camille" not in out.lower() and "durand" not in out.lower()
    assert "Danone" in out


def test_cue_word_keeps_third_party_names_masked(anon: PresidioAnonymizer) -> None:
    out = run(anon, "EXPÉRIENCES\nStagiaire - Danone\nTutrice de stage : Anouk Delattre\n")
    assert_no_leak(out, ["Delattre", "Anouk"])
    out = run(anon, "EXPÉRIENCES\nStagiaire - Danone\nEncadré par Marc Lefèvre\n")
    assert_no_leak(out, ["Lefèvre", "Marc"])


@pytest.mark.parametrize(
    ("line", "ent", "expected"),
    [
        ("Stagiaire - Hugo Boss, Paris", "Hugo Boss", True),
        ("Assistant | Yves Rocher", "Yves Rocher", True),
        ("Mission chez Pierre Fabre", "Pierre Fabre", True),
        ("Tutrice - Anouk Delattre", "Anouk Delattre", False),  # mot-indice avant : on masque
        ("Anouk Delattre, directrice", "Anouk Delattre", False),
    ],
)
def test_employer_position_rule(line: str, ent: str, expected: bool) -> None:
    pos = line.index(ent)
    got = PresidioAnonymizer._is_employer_position(line, pos, in_header=False)
    assert got is expected
    assert not PresidioAnonymizer._is_employer_position(line, pos, in_header=True)


def test_counts_hold_numbers_only(anon: PresidioAnonymizer) -> None:
    result = anon.anonymize("Camille Durand\ncamille@free.fr\n06 12 34 56 78\nEXPÉRIENCES\n")
    assert all(isinstance(v, int) for v in result.counts.values())
    assert result.counts["emails"] == 1 and result.counts["phones"] == 1
    assert "camille" not in result.model_dump_json().lower().replace("[nom]", "")


# --- Robustesse : entrées pathologiques (ReDoS, très longues lignes) ---------------------------

N = 40_000
PATHOLOGICAL = {
    "digits": "1" * N,
    "letters": "a" * N,
    "capitals": "A" * N,
    "dot_pairs": "a." * (N // 2),
    "dash_pairs": "a-" * (N // 2),
    "no_at_email": "x" * 100 + ("." + "y" * 50) * 300,
    "capital_words": "Ab " * (N // 3),
    "postcode_chain": "75001 " + "Ab-" * (N // 3),
    "http_chain": "http://" + "a" * N,
    "www_chain": "www." * (N // 4),
    "phone_like": "+" + "1 " * (N // 2),
    "iban_like": "FR76" + " ABCD" * (N // 5),
    "cue_chain": "tuteur " + "Ab " * (N // 3),
    "many_newlines": "\n" * N,
    "one_huge_line": "Camille Durand, " * 2_000,
}


@pytest.mark.parametrize("name", sorted(PATHOLOGICAL))
def test_pathological_inputs_finish_quickly(anon: PresidioAnonymizer, name: str) -> None:
    started = time.perf_counter()
    try:
        anon.anonymize(PATHOLOGICAL[name])
    except AnonymizationError as exc:  # refus propre autorisé (plafond, délai), jamais un blocage
        assert exc.code in {"anonymization_too_long", "anonymization_timeout"}
    assert time.perf_counter() - started < 6.0


def test_length_cap_is_checked_before_processing() -> None:
    small = PresidioAnonymizer(max_chars=100)
    with pytest.raises(AnonymizationError) as exc:
        small.anonymize("x" * 101)
    assert exc.value.code == "anonymization_too_long"


def test_deadline_stops_the_processing() -> None:
    impatient = PresidioAnonymizer(timeout_s=0.0)
    with pytest.raises(AnonymizationError) as exc:
        impatient.anonymize("Camille Durand\nEXPÉRIENCES\nStage\n")
    assert exc.value.code == "anonymization_timeout"


# --- Aucun accès réseau, démarrage ET traitement ---------------------------------------------


def test_no_network_during_startup_and_processing(monkeypatch: pytest.MonkeyPatch) -> None:
    def forbidden(*_a: object, **_k: object) -> None:
        raise AssertionError("network access is forbidden")

    for name in ("connect", "connect_ex", "sendto"):
        monkeypatch.setattr(socket.socket, name, forbidden)
    monkeypatch.setattr(socket, "getaddrinfo", forbidden)
    monkeypatch.setattr(socket, "gethostbyname", forbidden)
    fresh = PresidioAnonymizer()  # démarrage : chargement du modèle et des reconnaisseurs
    out = fresh.anonymize("Camille Durand\ncamille@free.fr\nhttps://exemple.fr/x\nEXPÉRIENCES\n")
    assert "[EMAIL]" in out.text


# --- Aucune fuite dans les erreurs et les journaux ---------------------------------------------


def test_leak_detector_detects_a_deliberate_leak() -> None:
    """Contrôle du contrôle : le détecteur DOIT échouer si une valeur fuit."""
    with pytest.raises(AssertionError):
        assert_no_leak("erreur pour Camille Durand", ["Durand"])


def test_internal_errors_carry_no_cv_text(
    anon: PresidioAnonymizer, monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    def boom(_self: object, text: str) -> None:
        raise ValueError(f"cannot process: {text}")  # fuite délibérée dans l'erreur d'origine

    monkeypatch.setattr(PresidioAnonymizer, "_anonymize", boom)
    with caplog.at_level("DEBUG"), pytest.raises(AnonymizationError) as exc:
        anon.anonymize("Camille Durand camille@free.fr")
    assert_no_leak(str(exc.value) + repr(exc.value) + caplog.text, ["Camille", "free.fr"])
    assert exc.value.__cause__ is None and exc.value.__suppress_context__


def test_anonymizer_does_not_log(
    anon: PresidioAnonymizer, caplog: pytest.LogCaptureFixture
) -> None:
    with caplog.at_level("DEBUG"):
        anon.anonymize("Camille Durand\ncamille@free.fr\nEXPÉRIENCES\n")
    assert_no_leak(caplog.text, ["Camille", "Durand", "free.fr"])


# --- Jeu de test gelé -------------------------------------------------------------------------


def test_frozen_test_set_is_unchanged() -> None:
    lines = (FROZEN / "FROZEN.sha256").read_text().splitlines()
    assert len(lines) == 16  # 8 CV x (cv.json + expected.json)
    for line in lines:
        digest, name = line.split("  ", 1)
        assert hashlib.sha256((FROZEN / name).read_bytes()).hexdigest() == digest, name
