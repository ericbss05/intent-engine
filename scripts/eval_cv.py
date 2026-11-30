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
import json
import sys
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


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true", help="n'écrit pas le rapport")
    args = ap.parse_args()

    dico = json.loads(DICTIONARY.read_text(encoding="utf-8"))
    label_to_id = {v["label"]: k for k, v in dico["skills"].items()}
    parser = RulesCvParser.from_dictionary(DICTIONARY)

    rows: list[str] = []
    tp = fp = fn = 0
    lang_ok = lang_total = cert_ok = cert_total = ooc_total = 0
    misses: list[str] = []
    false_pos: list[str] = []
    errors_ok = 0

    for spec in load_specs():
        cv_id = spec["id"]
        expected = load_expected(cv_id)
        try:
            result = parser.parse(build_pdf(spec))
        except CvError as exc:
            good = exc.code == expected.get("expected_error")
            errors_ok += good
            rows.append(f"| {cv_id} | {spec['layout']} | erreur `{exc.code}` | — | — | — |")
            continue
        got = {label_to_id[s] for s in result.profile_draft.skills}
        want = set(expected["skills"])
        t, f, m = len(got & want), len(got - want), len(want - got)
        tp, fp, fn = tp + t, fp + f, fn + m
        ooc_total += len(expected.get("skills_out_of_dictionary", []))
        for i in sorted(want - got):
            misses.append(f"{cv_id} : {dico['skills'][i]['label']}")
        for i in sorted(got - want):
            false_pos.append(f"{cv_id} : {dico['skills'][i]['label']}")
        langs = {(x.lang, x.level) for x in result.profile_draft.languages}
        for x in expected["languages"]:
            lang_total += 1
            lang_ok += (x["lang"], x["level"]) in langs
        found_certs = [_norm(c) for c in result.profile_draft.certifications]
        for c in expected["certifications"]:
            cert_total += 1
            cert_ok += any(_norm(c) in f for f in found_certs)
        rec = t / len(want) if want else 1.0
        prec = t / len(got) if got else 1.0
        rows.append(f"| {cv_id} | {spec['layout']} | {len(want)} | {t} | {rec:.0%} | {prec:.0%} |")

    n_err = sum(1 for r in rows if "erreur" in r)
    recall = tp / (tp + fn)
    precision = tp / (tp + fp)
    lines = [
        "# Évaluation du parseur de CV à règles (partie 3)",
        "",
        f"_Généré par `scripts/eval_cv.py` le {datetime.now(UTC):%Y-%m-%d} (UTC). "
        f"Dictionnaire : version `{dico['version']}` ({len(dico['skills'])} compétences)._",
        "",
        "## ⚠️ Lire avant d'interpréter les chiffres",
        "",
        "- Les CV sont **synthétiques** (inventés par nous, puis annotés par nous) : la mesure est "
        "un **plafond optimiste**. Des vrais CV (fautes, mises en page exotiques, abréviations) "
        "donneront moins. Aucune mesure sur de vrais CV n'a été faite.",
        f"- **{len(rows) - n_err} CV lisibles** + {n_err} PDF image seule (refus attendu).",
        "- Règle d'annotation : sont attendues toutes les compétences du dictionnaire **nommées "
        "dans les sections conservées** (hors loisirs/associatif/infos personnelles et hors "
        "intitulés de diplômes). Six compétences ont été **ajoutées aux annotations après la première "
        "exécution** (oublis évidents de l'annotateur : « tableaux de bord », « vente en magasin »…) ; "
        "les vrais manques du parseur n'ont, eux, pas été retirés.",
        "- Le dictionnaire a été écrit par la même personne que les CV : les synonymes testés "
        "sont ceux que le dictionnaire connaît. C'est la limite principale.",
        "",
        "## Résultats globaux",
        "",
        "| Mesure | Résultat |",
        "|---|---|",
        f"| **Rappel des compétences** | **{recall:.1%}** ({tp}/{tp + fn}) — objectif de départ ≈ 80 % |",
        f"| **Précision des compétences** | **{precision:.1%}** ({tp}/{tp + fp}) |",
        f"| Langues (langue **et** niveau exacts) | {lang_ok}/{lang_total} |",
        f"| Certifications retrouvées | {cert_ok}/{cert_total} |",
        f"| Compétences annotées **hors dictionnaire** (non comptées ci-dessus) | {ooc_total} |",
        f"| PDF image seule refusé | {errors_ok}/{n_err} |",
        "",
        "## Par CV",
        "",
        "| CV | Mise en page | Attendues | Retrouvées | Rappel | Précision |",
        "|---|---|---|---|---|---|",
        *rows,
        "",
        "## Compétences manquées (faux négatifs)",
        "",
        *(f"- {m}" for m in misses or ["aucune"]),
        "",
        "## Faux positifs",
        "",
        *(f"- {m}" for m in false_pos or ["aucun"]),
        "",
        "## Limites connues",
        "",
        "- Un en-tête pleine largeur (bandeau) au-dessus de deux colonnes empêche la détection "
        "des colonnes : les lignes des deux colonnes se mélangent.",
        "- Les termes ambigus (C, R, Go, ML, Communication, Audit, Budget…) ne comptent que dans "
        "une section « compétences » : on perd du rappel (ex. « budget » écrit dans une "
        "expérience) pour gagner en précision. C'est un choix assumé (ADR 0012).",
        "- Les formes dérivées ne sont pas reconnues (« budgétaire » ≠ « budget », « plan de "
        "formation » ≠ « formation professionnelle ») : pas de lemmatisation, volontairement.",
        "- Niveaux de langue : « courant » → C1, « bilingue » → C2… est une convention, pas une "
        "mesure ; l'étudiant corrige.",
        "- Expériences/formations : heuristique sur les dates ; non mesurée ici (seulement le "
        "nombre de blocs dans les tests).",
        "",
    ]
    text = "\n".join(lines)
    print(text)
    if not args.check:
        REPORT.write_text(text, encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
