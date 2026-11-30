"""Mesure du parseur de CV à règles sur les CV SYNTHÉTIQUES de data/eval/cv/.

Usage (depuis la racine du dépôt) :
    uv run --project apps/api python scripts/eval_cv.py            # écrit docs/evaluation-cv.md
    uv run --project apps/api python scripts/eval_cv.py --check    # affiche seulement

Aucun réseau, aucun fichier PDF écrit : les PDF sont fabriqués en mémoire (tests/cv_factory.py).
Métriques sur les compétences (identifiants du dictionnaire) :
  rappel    = attendues retrouvées / attendues
  précision = détectées qui étaient attendues / détectées  (1 - taux de faux positifs)
"""

import argparse
import hashlib
import json
import sys
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "apps" / "api"))

from app.adapters.cv.rules_parser import RulesCvParser  # noqa: E402
from app.interfaces.cv import CvError  # noqa: E402
from tests.cv_factory import build_pdf, load_expected, load_specs  # noqa: E402

DICTIONARY = ROOT / "data" / "skills_dictionary.json"
REPORT = ROOT / "docs" / "evaluation-cv.md"


def _norm(s: str) -> str:
    return " ".join(s.lower().split())


@dataclass
class SetResult:
    name: str
    rows: list[str] = field(default_factory=list)
    tp: int = 0
    fp: int = 0
    fn: int = 0
    lang_ok: int = 0
    lang_total: int = 0
    cert_ok: int = 0
    cert_total: int = 0
    out_of_dictionary: int = 0
    errors_ok: int = 0
    errors: int = 0
    misses: list[str] = field(default_factory=list)
    false_pos: list[str] = field(default_factory=list)

    @property
    def recall(self) -> float:
        return self.tp / (self.tp + self.fn)

    @property
    def precision(self) -> float:
        return self.tp / (self.tp + self.fp)


def frozen_hashes_ok() -> bool:
    """Le jeu de test est GELÉ : ses fichiers doivent correspondre à FROZEN.sha256."""
    folder = ROOT / "data" / "eval" / "cv" / "test"
    for line in (folder / "FROZEN.sha256").read_text().splitlines():
        digest, name = line.split()
        if hashlib.sha256((folder / name).read_bytes()).hexdigest() != digest:
            return False
    return True


def evaluate(name: str, parser: RulesCvParser, dico: dict) -> SetResult:  # type: ignore[type-arg]
    label_to_id = {v["label"]: k for k, v in dico["skills"].items()}
    res = SetResult(name)
    for spec in load_specs(name):
        cv_id = spec["id"]
        expected = load_expected(cv_id)
        try:
            result = parser.parse(build_pdf(spec))
        except CvError as exc:
            res.errors += 1
            res.errors_ok += exc.code == expected.get("expected_error")
            res.rows.append(f"| {cv_id} | {spec['layout']} | erreur `{exc.code}` | — | — | — |")
            continue
        got = {s.id for s in result.profile_draft.skills}
        want = set(expected["skills"])
        t, f, m = len(got & want), len(got - want), len(want - got)
        res.tp, res.fp, res.fn = res.tp + t, res.fp + f, res.fn + m
        res.out_of_dictionary += len(expected.get("skills_out_of_dictionary", []))
        res.misses += [f"{cv_id} : {dico['skills'][i]['label']}" for i in sorted(want - got)]
        res.false_pos += [f"{cv_id} : {dico['skills'][i]['label']}" for i in sorted(got - want)]
        langs = {(x.lang, x.level) for x in result.profile_draft.languages}
        for x in expected["languages"]:
            res.lang_total += 1
            res.lang_ok += (x["lang"], x["level"]) in langs
        found_certs = [_norm(c) for c in result.profile_draft.certifications]
        for c in expected["certifications"]:
            res.cert_total += 1
            res.cert_ok += any(_norm(c) in f for f in found_certs)
        rec = t / len(want) if want else 1.0
        prec = t / len(got) if got else 1.0
        res.rows.append(
            f"| {cv_id} | {spec['layout']} | {len(want)} | {t} | {rec:.0%} | {prec:.0%} |"
        )
    del label_to_id
    return res


def section(res: SetResult, title: str) -> list[str]:
    return [
        f"## {title}",
        "",
        "| Mesure | Résultat |",
        "|---|---|",
        f"| **Rappel des compétences** | **{res.recall:.1%}** ({res.tp}/{res.tp + res.fn}) |",
        f"| **Précision des compétences** | **{res.precision:.1%}** ({res.tp}/{res.tp + res.fp}) |",
        f"| Langues (langue **et** niveau exacts) | {res.lang_ok}/{res.lang_total} |",
        f"| Certifications retrouvées | {res.cert_ok}/{res.cert_total} |",
        f"| Compétences annotées **hors dictionnaire** (non comptées) | {res.out_of_dictionary} |",
        f"| PDF image seul refusé | {res.errors_ok}/{res.errors} |",
        "",
        "| CV | Mise en page | Attendues | Retrouvées | Rappel | Précision |",
        "|---|---|---|---|---|---|",
        *res.rows,
        "",
        "Compétences **manquées** (faux négatifs) :",
        "",
        *(f"- {m}" for m in res.misses or ["aucune"]),
        "",
        "**Faux positifs** :",
        "",
        *(f"- {m}" for m in res.false_pos or ["aucun"]),
        "",
    ]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true", help="n'écrit pas le rapport")
    args = ap.parse_args()
    if not frozen_hashes_ok():
        sys.stderr.write("Le jeu de test gelé a été modifié (FROZEN.sha256) : mesure refusée.\n")
        return 1

    dico = json.loads(DICTIONARY.read_text(encoding="utf-8"))
    parser = RulesCvParser.from_dictionary(DICTIONARY)
    tuning = evaluate("tuning", parser, dico)
    test = evaluate("test", parser, dico)

    lines = [
        "# Évaluation du parseur de CV à règles (partie 3)",
        "",
        f"_Généré par `scripts/eval_cv.py` le {datetime.now(UTC):%Y-%m-%d} (UTC). "
        f"Dictionnaire : version `{dico['version']}` ({len(dico['skills'])} compétences)._",
        "",
        "## Comment lire ces chiffres",
        "",
        "- Les CV sont **synthétiques** : inventés puis annotés par le même auteur (Claude Code), "
        "avec le même dictionnaire. Les chiffres sont donc un **plafond optimiste** ; "
        "**aucune mesure n'a été faite sur de vrais CV**. À re-mesurer avec des CV de volontaires "
        "(consentement explicite) avant toute affirmation de performance.",
        "- **Deux jeux séparés.** *Réglage* (11 CV + 1 scan) : utilisé pour ajuster les règles. "
        f"*Test* ({len(load_specs('test'))} CV) : annotations **gelées et commitées avant toute "
        "mesure** (empreintes SHA-256 dans `data/eval/cv/test/FROZEN.sha256`, vérifiées ici : "
        "le script refuse de mesurer si un fichier a changé), **mesuré une seule fois, sans "
        "ajustement des règles ensuite**. Seul le jeu de test donne une idée de la "
        "généralisation ; le jeu de réglage est forcément flatteur.",
        "- Règle d'annotation : sont attendues les compétences du dictionnaire que **le CV "
        "énonce**, dans les sections conservées (hors loisirs/associatif/infos personnelles, hors "
        "intitulés de diplômes), **même sous une forme dérivée** (« suivi budgétaire » compte "
        "pour budget) : ces manques sont donc de vrais manques du parseur.",
        "",
        "### Modifications d'annotations après la première exécution (jeu de réglage)",
        "",
        "Transparence : après une première mesure sur le jeu de réglage, **6 compétences ont été "
        "ajoutées** aux annotations (oublis évidents de l'annotateur, repérés comme faux "
        "positifs apparents). Cela affaiblit la mesure du jeu de réglage, d'où le jeu de test gelé.",
        "",
        "| CV | Compétence ajoutée |",
        "|---|---|",
        "| cv01_finance_1col | Tableaux de bord (« reporting ») |",
        "| cv02_marketing_2col | Marketing digital (« assistant marketing digital ») |",
        "| cv03_data_sidebar | Tableaux de bord ; Google Analytics (section certifications) |",
        "| cv04_sales_table | Vente B2C (« vente en magasin ») |",
        "| cv09_sans_titres | Rédaction (« rédaction de contrats ») |",
        "",
        "Deux règles du parseur ont aussi été ajustées sur ce jeu après la première exécution : "
        "ne pas chercher de compétences dans les intitulés de diplômes, et ne pas prendre les "
        "noms d'outils (Google Ads, HubSpot…) pour des certifications.",
        "",
        *section(test, "Jeu de TEST (gelé, mesuré une fois) — la mesure qui compte"),
        *section(tuning, "Jeu de réglage (flatteur : les règles y ont été ajustées)"),
        "## Limites connues",
        "",
        "- Un en-tête pleine largeur (bandeau) au-dessus de deux colonnes empêche la détection "
        "des colonnes : les lignes des deux colonnes se mélangent.",
        "- Les termes ambigus (C, R, Go, ML, Communication, Audit, Budget, Conseil…) ne comptent "
        "que dans une section « compétences » : on perd du rappel (« budget » écrit dans une "
        "expérience) pour gagner en précision. Choix assumé (ADR 0012).",
        "- Les formes dérivées ne sont pas reconnues (« budgétaire » ≠ « budget », « plan de "
        "formation » ≠ « formation professionnelle ») : pas de lemmatisation, volontairement.",
        "- Niveaux de langue : « courant » → C1, « avancé » → B2… est une convention, pas une "
        "mesure ; l'étudiant corrige.",
        "- Expériences/formations : heuristique sur les dates ; non mesurée ici (seulement le "
        "nombre de blocs dans les tests).",
        "",
    ]
    text = "\n".join(lines)
    sys.stdout.write(text + "\n")
    if not args.check:
        REPORT.write_text(text, encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
