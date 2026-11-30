"""Non-régression du parseur à règles sur les CV synthétiques (data/eval/cv/)."""

import json
from pathlib import Path

import pytest

from app.adapters.cv.dates import find_period, to_year_month
from app.adapters.cv.pdf_text import PdfLimits
from app.adapters.cv.rules_parser import RulesCvParser
from app.adapters.cv.skills import SkillMatcher, load_skills_file
from app.interfaces.cv import CvError
from tests.cv_factory import build_pdf, load_expected, load_specs

DICTIONARY = Path(__file__).resolve().parents[3] / "data" / "skills_dictionary.json"
SPECS = {s["id"]: s for s in load_specs()}
READABLE = sorted(i for i, s in SPECS.items() if s["layout"] != "image_only")

# Manques CONNUS (voir docs/evaluation-cv.md) : si le parseur s'améliore, retire l'entrée ;
# s'il régresse, un autre test échoue. On ne « tolère » rien d'autre.
KNOWN_MISSES = {
    "cv01_finance_1col": {"budgeting"},
    "cv05_supply_accents": {"budgeting"},
    "cv08_rh_atypique": {"training"},
}


@pytest.fixture(scope="module")
def parser() -> RulesCvParser:
    return RulesCvParser.from_dictionary(DICTIONARY)


@pytest.fixture(scope="module")
def labels() -> dict[str, str]:
    return {k: v.label for k, v in load_skills_file(DICTIONARY).skills.items()}


@pytest.mark.parametrize("cv_id", READABLE)
def test_skills_match_annotations(
    parser: RulesCvParser, labels: dict[str, str], cv_id: str
) -> None:
    expected = load_expected(cv_id)
    got = set(parser.parse(build_pdf(SPECS[cv_id])).profile_draft.skills)
    want = {labels[i] for i in expected["skills"]}
    missing = want - got - {labels[i] for i in KNOWN_MISSES.get(cv_id, set())}
    assert not missing, f"regression: missing {missing}"
    assert not (got - want), f"false positives: {got - want}"


@pytest.mark.parametrize("cv_id", READABLE)
def test_languages_and_certifications(parser: RulesCvParser, cv_id: str) -> None:
    expected = load_expected(cv_id)
    draft = parser.parse(build_pdf(SPECS[cv_id])).profile_draft
    assert {(x.lang, x.level) for x in draft.languages} == {
        (x["lang"], x["level"]) for x in expected["languages"]
    }
    for cert in expected["certifications"]:
        assert any(cert.lower() in c.lower() for c in draft.certifications)
    if not expected["certifications"]:
        assert draft.certifications == []


@pytest.mark.parametrize("cv_id", READABLE)
def test_education_and_experience_counts(parser: RulesCvParser, cv_id: str) -> None:
    expected = load_expected(cv_id)
    draft = parser.parse(build_pdf(SPECS[cv_id])).profile_draft
    assert len(draft.education) == expected["education_count"]
    assert len(draft.experiences) == expected["experience_count"]
    assert all(len(e.summary) <= 300 for e in draft.experiences)


def test_experience_fields_are_extracted(parser: RulesCvParser) -> None:
    draft = parser.parse(build_pdf(SPECS["cv01_finance_1col"])).profile_draft
    first = draft.experiences[0]
    assert first.title.startswith("Stagiaire Contrôle de gestion")
    assert first.company == "Danone"
    assert (first.start, first.end) == ("2024-06", "2024-08")
    assert "Excel" in first.summary
    assert draft.education[0].degree.startswith("Master Finance")
    assert (draft.education[0].start, draft.education[0].end) == ("2023-09", "2025-06")


def test_useless_sections_are_removed_before_detection(parser: RulesCvParser) -> None:
    result = parser.parse(build_pdf(SPECS["cv10_infos_sensibles"]))
    # « Excel, Python, SQL » n'est écrit que dans INFORMATIONS PERSONNELLES ;
    # « SEO », « marketing digital » que dans LOISIRS : aucun ne doit ressortir.
    assert not {"Excel", "Python", "SQL", "SEO", "Marketing digital"} & set(
        result.profile_draft.skills
    )
    assert "sections_removed:interests,personal" in result.warnings
    dumped = result.model_dump_json()
    assert "2002" not in dumped and "Célibataire" not in dumped


def test_volunteering_section_removed(parser: RulesCvParser) -> None:
    result = parser.parse(build_pdf(SPECS["cv07_luxe_design"]))
    assert "SEO" not in result.profile_draft.skills  # ne figurait que dans « associatif »


def test_accents_oe_and_euro_are_read(parser: RulesCvParser) -> None:
    result = parser.parse(build_pdf(SPECS["cv05_supply_accents"]))
    dumped = result.model_dump_json()
    assert "Cœur d'Alsace" in dumped  # « œ » correctement extrait
    assert "Supply chain" in result.profile_draft.skills


def test_evidence_shows_the_term_found(parser: RulesCvParser) -> None:
    result = parser.parse(build_pdf(SPECS["cv03_data_sidebar"]))
    assert result.evidence["SQL"].lower() == "sql" or "postgres" in result.evidence["SQL"].lower()
    assert result.evidence["Machine Learning"] == "Machine learning"


def test_scanned_pdf_is_refused(parser: RulesCvParser) -> None:
    with pytest.raises(CvError) as exc:
        parser.parse(build_pdf(SPECS["cv12_scanne_image"]))
    assert exc.value.code == "cv_no_text"


def test_not_a_pdf_is_refused(parser: RulesCvParser) -> None:
    with pytest.raises(CvError) as exc:
        parser.parse(b"MZ\x90\x00 this is not a pdf")
    assert exc.value.code == "cv_not_pdf"


def test_corrupted_pdf_is_unreadable_without_leaking_content(parser: RulesCvParser) -> None:
    pdf = build_pdf(SPECS["cv01_finance_1col"])
    with pytest.raises(CvError) as exc:
        parser.parse(pdf[:200])  # PDF tronqué : signature valide, contenu cassé
    assert exc.value.code in {"cv_unreadable", "cv_no_text"}
    assert "Camille" not in str(exc.value) and "Danone" not in repr(exc.value)


def test_too_many_pages_is_refused() -> None:
    small = RulesCvParser.from_dictionary(DICTIONARY, PdfLimits(max_pages=1))
    spec = dict(SPECS["cv01_finance_1col"])
    spec["sections"] = spec["sections"] * 6  # beaucoup de texte -> plusieurs pages
    with pytest.raises(CvError) as exc:
        small.parse(build_pdf(spec))
    assert exc.value.code == "cv_too_many_pages"


def test_timeout_kills_the_worker() -> None:
    impatient = RulesCvParser.from_dictionary(DICTIONARY, PdfLimits(timeout_s=0.0))
    with pytest.raises(CvError) as exc:
        impatient.parse(build_pdf(SPECS["cv01_finance_1col"]))
    assert exc.value.code == "cv_timeout"


# --- Détails du dictionnaire et des regex (sans PDF) ---


@pytest.fixture(scope="module")
def matcher() -> SkillMatcher:
    return SkillMatcher(load_skills_file(DICTIONARY))


def test_ambiguous_terms_count_only_in_skills_section(matcher: SkillMatcher) -> None:
    text = "Je suis fort en communication et en R, mon go-to est le budget"
    assert matcher.find(text, in_skills_section=False) == []
    labels = {h.label for h in matcher.find("R, Go, Communication", in_skills_section=True)}
    assert {"R", "Go", "Communication"} <= labels


def test_short_ambiguous_terms_need_capital_letter(matcher: SkillMatcher) -> None:
    assert matcher.find("r, go", in_skills_section=True) == []


def test_c_is_not_found_inside_other_terms(matcher: SkillMatcher) -> None:
    labels = {h.label for h in matcher.find("C++, C#, C", in_skills_section=True)}
    assert labels == {"C++", "C#", "C"}
    assert matcher.find("rapport, cours", in_skills_section=True) == []


def test_synonym_reports_found_term(matcher: SkillMatcher) -> None:
    (hit,) = matcher.find("Base PostgreSQL", in_skills_section=False)
    assert (hit.label, hit.found_term) == ("SQL", "PostgreSQL")


def test_dictionary_has_no_duplicate_terms_and_valid_ambiguous_terms() -> None:
    data = load_skills_file(DICTIONARY)
    SkillMatcher(data)  # lève une erreur en cas de doublon
    assert len(data.skills) >= 200
    raw = json.loads(DICTIONARY.read_text(encoding="utf-8"))
    assert raw["version"] and raw["status"]


@pytest.mark.parametrize(
    ("line", "start", "end"),
    [
        ("Juin 2023 - Août 2023", "2023-06", "2023-08"),
        ("06/2023 – 09/2024", "2023-06", "2024-09"),
        ("2021 - 2024", "2021", "2024"),
        ("Septembre 2024 - Présent", "2024-09", None),
        ("March 2022 to Present", "2022-03", None),
    ],
)
def test_period_regex(line: str, start: str, end: str | None) -> None:
    period = find_period(line)
    assert period is not None
    assert (period.start, period.end) == (start, end)


def test_to_year_month() -> None:
    assert to_year_month("juin 2023") == "2023-06"
    assert to_year_month("hello") is None
