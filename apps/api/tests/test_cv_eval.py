"""Jeu de test GELÉ : empreintes vérifiées, et planchers de non-régression (mesure du 30 nov. 2026)."""

import hashlib
from pathlib import Path

import pytest

from app.adapters.cv.rules_parser import RulesCvParser
from tests.cv_factory import EVAL_DIR, build_pdf, load_expected, load_specs

DICTIONARY = EVAL_DIR.parents[1] / "skills_dictionary.json"


def test_test_set_is_frozen() -> None:
    folder = EVAL_DIR / "test"
    listed = {}
    for line in (folder / "FROZEN.sha256").read_text().splitlines():
        digest, name = line.split()
        listed[name] = digest
    actual = {p.name for p in folder.glob("*.json")}
    assert set(listed) == actual, "a file was added to or removed from the frozen test set"
    for name, digest in listed.items():
        assert hashlib.sha256((folder / name).read_bytes()).hexdigest() == digest, (
            f"{name} changed: the frozen test set must not be edited "
            "(add new CVs in a new set instead)"
        )


def test_no_real_files_in_eval_folders() -> None:
    allowed = {".json", ".sha256"}
    stray = [p for p in Path(EVAL_DIR).rglob("*") if p.is_file() and p.suffix not in allowed]
    assert stray == []


def test_frozen_set_does_not_regress() -> None:
    """Planchers = mesure réelle (rappel 80,3 %, précision 94,6 %) moins une marge de 2 points.
    Si le parseur s'AMÉLIORE, relever les planchers ; s'il régresse, ce test échoue."""
    parser = RulesCvParser.from_dictionary(DICTIONARY)
    tp = fp = fn = 0
    for spec in load_specs("test"):
        got = {s.id for s in parser.parse(build_pdf(spec)).profile_draft.skills}
        want = set(load_expected(spec["id"])["skills"])
        tp, fp, fn = tp + len(got & want), fp + len(got - want), fn + len(want - got)
    assert tp / (tp + fn) >= 0.78, "recall regression on the frozen test set"
    assert tp / (tp + fp) >= 0.92, "precision regression on the frozen test set"


@pytest.mark.parametrize("subset", ["tuning", "test"])
def test_expected_files_are_valid(subset: str) -> None:
    for spec in load_specs(subset):
        expected = load_expected(spec["id"])
        assert "skills" in expected and "languages" in expected
