"""RulesCvParser : parseur à règles (sans IA, sans réseau).

Référence à battre par l'IA (parties 4-5)
et mode de repli. Même entrée -> même sortie."""

from pathlib import Path

from app.adapters.cv.certifications import detect_certifications
from app.adapters.cv.entries import parse_education, parse_experiences
from app.adapters.cv.languages import detect_languages
from app.adapters.cv.pdf_text import PdfLimits, extract_text
from app.adapters.cv.sections import split_and_filter
from app.adapters.cv.skills import SkillMatcher, load_skills_file
from app.domain.cv import CvParseResult, CvProfile, SkillItem
from app.interfaces.cv import CvError


class RulesCvParser:
    def __init__(self, matcher: SkillMatcher, limits: PdfLimits | None = None) -> None:
        self._matcher = matcher
        self._limits = limits or PdfLimits()

    @classmethod
    def from_dictionary(cls, path: Path, limits: PdfLimits | None = None) -> "RulesCvParser":
        return cls(SkillMatcher(load_skills_file(path)), limits)

    def parse(self, pdf_bytes: bytes) -> CvParseResult:
        if not pdf_bytes.startswith(b"%PDF-"):
            raise CvError("cv_not_pdf")
        return self.parse_text(extract_text(pdf_bytes, self._limits))

    def extract_text(self, pdf_bytes: bytes) -> str:
        """Texte du PDF (mêmes contrôles et limites que parse). Utilisé par l'aperçu de
        l'anonymisation : texte en mémoire, à ne ni garder ni logger."""
        if not pdf_bytes.startswith(b"%PDF-"):
            raise CvError("cv_not_pdf")
        return extract_text(pdf_bytes, self._limits)

    def parse_text(self, text: str) -> CvParseResult:
        """Analyse d'un texte déjà extrait (testable sans PDF). Le texte n'est ni gardé ni loggé."""
        sections, removed = split_and_filter(text)
        warnings: list[str] = []
        if removed:
            warnings.append("sections_removed:" + ",".join(sorted(set(removed))))
        if all(s.kind == "unknown" for s in sections):
            warnings.append("no_section_titles")

        evidence: dict[str, str] = {}
        skills: list[SkillItem] = []
        for section in sections:
            # Un intitulé de diplôme (« Master Data Science ») n'est pas une compétence.
            if section.kind == "education":
                continue
            is_skills = section.kind == "skills"
            for hit in self._matcher.find("\n".join(section.lines), in_skills_section=is_skills):
                if hit.label not in evidence:
                    evidence[hit.label] = hit.found_term
                    skills.append(SkillItem(id=hit.skill_id, label=hit.label))

        by_kind: dict[str, list[str]] = {}
        for s in sections:
            by_kind.setdefault(s.kind, []).extend(s.lines)
        lang_lines = by_kind.get("languages")
        if lang_lines is not None:
            languages = detect_languages(lang_lines, strict=False)
        else:
            all_lines = [ln for s in sections for ln in s.lines]
            languages = detect_languages(all_lines, strict=True)
        others = [ln for s in sections if s.kind != "certifications" for ln in s.lines]
        certifications = detect_certifications(by_kind.get("certifications", []), others)

        profile = CvProfile(
            skills=skills[:100],
            languages=languages,
            certifications=certifications[:30],
            education=parse_education(by_kind.get("education", [])),
            experiences=parse_experiences(by_kind.get("experience", [])),
        )
        return CvParseResult(profile_draft=profile, evidence=evidence, warnings=warnings)
