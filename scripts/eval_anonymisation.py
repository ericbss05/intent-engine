"""Mesure de l'anonymisation sur des CV SYNTHÉTIQUES (data/eval/anonymization/).

Usage (depuis la racine) :
    uv run --project apps/api python scripts/eval_anonymisation.py --subset tuning [--model fr_core_news_sm]
    uv run --project apps/api python scripts/eval_anonymisation.py --subset test      # jeu gelé : UNE fois

Affiche PASS/FAIL face à data/eval/anonymization/thresholds.json. N'active RIEN.
Fuite = un élément annoté qui subsiste (même en partie) dans le texte anonymisé.
Les valeurs détectées ne sont jamais écrites dans le rapport (nombres et identifiants de CV
seulement) ; les détails de fuite ne s'affichent qu'avec --details, en local.
"""

import argparse
import hashlib
import json
import math
import re
import resource
import statistics
import sys
import time
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "apps" / "api"))

from app.adapters.anonymizer.presidio_anonymizer import PresidioAnonymizer  # noqa: E402
from app.adapters.cv.pdf_text import extract_text  # noqa: E402
from app.adapters.cv.rules_parser import RulesCvParser  # noqa: E402
from app.adapters.cv.skills import SkillMatcher, load_skills_file  # noqa: E402
from tests.cv_factory import build_pdf, load_expected, load_specs  # noqa: E402

BASE = ROOT / "data" / "eval" / "anonymization"
DICTIONARY = ROOT / "data" / "skills_dictionary.json"
PARTICLES = {"de", "du", "des", "la", "le", "van", "von", "den", "el", "al", "ben"}


def wilson(k: int, n: int, z: float = 1.96) -> tuple[float, float]:
    """Intervalle de Wilson à 95 % pour une proportion k/n."""
    if n == 0:
        return (0.0, 1.0)
    p = k / n
    d = 1 + z * z / n
    centre = (p + z * z / (2 * n)) / d
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (max(0.0, centre - half), min(1.0, centre + half))


def verify_frozen() -> None:
    folder = BASE / "test"
    for line in (folder / "FROZEN.sha256").read_text().splitlines():
        digest, name = line.split("  ", 1)
        if hashlib.sha256((folder / name).read_bytes()).hexdigest() != digest:
            sys.exit(f"ERREUR : le jeu de test gelé a été modifié ({name}).")


def squash(text: str) -> str:
    return re.sub(r"\s+", " ", text.lower())


def words(text: str) -> set[str]:
    return set(re.findall(r"[\wà-ÿœ'’]+", text.lower()))


def name_leaks(anon: str, name: str) -> bool:
    present = words(anon) | {w for p in re.findall(r"[\wà-ÿœ'’\-]+", anon.lower()) for w in [p]}
    return any(
        t in present
        for t in re.findall(r"[\wà-ÿœ'’\-]+", name.lower())
        if len(t) >= 3 and t not in PARTICLES
    )


def phone_leaks(anon: str, digits: str) -> bool:
    return digits[-8:] in re.sub(r"\D", "", anon)


def url_leaks(anon: str, url: str) -> bool:
    core = re.sub(r"^(https?://)?(www\.)?", "", url.lower())
    return core in squash(anon).replace(" ", "")


def address_leaks(anon: str, addr: dict[str, Any]) -> bool:
    flat = squash(anon)
    if addr.get("city_only"):
        return squash(addr["city"]) in flat
    street_words = [
        w for w in re.findall(r"[\wà-ÿ]+", addr["street"].lower())
        if len(w) >= 4 and not w.isdigit()
    ]  # fmt: skip
    return (
        addr["postcode"] in anon
        or squash(addr["city"]) in flat
        or any(w in words(anon) for w in street_words)
    )


def measure(subset: str, model: str, details: bool) -> dict[str, Any]:
    t0 = time.perf_counter()
    dico = load_skills_file(DICTIONARY)
    allow = {e.label for e in dico.skills.values()}
    for e in dico.skills.values():
        allow |= set(e.synonyms) | set(e.ambiguous_terms)
    anonymizer = PresidioAnonymizer(model=model, allow_terms=allow)
    startup = time.perf_counter() - t0

    kinds = ("names", "emails", "phones", "urls", "addresses", "birth_dates", "nir", "iban")
    tot = dict.fromkeys(kinds, 0)
    leak = dict.fromkeys(kinds, 0)
    keep_total = keep_masked = 0
    identity_leak_cvs: list[str] = []
    latencies: list[float] = []
    leak_details: list[str] = []
    for path in sorted((BASE / subset).glob("*.cv.json")):
        spec = json.loads(path.read_text(encoding="utf-8"))
        exp = json.loads(path.with_name(path.name.replace(".cv.", ".expected.")).read_text("utf-8"))
        text = extract_text(build_pdf(spec))
        s = time.perf_counter()
        anon = anonymizer.anonymize(text).text
        latencies.append(time.perf_counter() - s)
        pii = exp["pii"]
        found: dict[str, list[tuple[str, bool]]] = {
            "names": [(n["text"], name_leaks(anon, n["text"])) for n in pii["names"]],
            "emails": [(e, e.lower() in anon.lower()) for e in pii["emails"]],
            "phones": [(p["text"], phone_leaks(anon, p["digits"])) for p in pii["phones"]],
            "urls": [(u, url_leaks(anon, u)) for u in pii["urls"]],
            "addresses": [(a["city"], address_leaks(anon, a)) for a in pii["addresses"]],
            "birth_dates": [(d, d in anon) for d in pii["birth_dates"]],
            "nir": [(n, re.sub(r"\D", "", n)[:9] in re.sub(r"\D", "", anon)) for n in pii["nir"]],
            "iban": [(i, i[4:12] in anon.replace(" ", "")) for i in pii["iban"]],
        }
        for kind, items in found.items():
            for value, leaked in items:
                tot[kind] += 1
                leak[kind] += leaked
                if leaked and details:
                    leak_details.append(f"{spec['id']} {kind}: {value!r}")
        cand = exp["candidate"]
        if (
            name_leaks(anon, cand["name"])
            or cand["email"].lower() in anon.lower()
            or phone_leaks(anon, cand["phone_digits"])
        ):
            identity_leak_cvs.append(spec["id"])
        for term in exp["keep"]:
            if term.lower() in text.lower():
                keep_total += 1
                if term.lower() not in anon.lower():
                    keep_masked += 1
                    if details:
                        leak_details.append(f"{spec['id']} OVER-MASKED: {term!r}")
    peak_mb = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / (1024 * 1024)  # macOS : octets

    # Impact sur le parseur : jeu gelé de la partie 3, compétences avant/après anonymisation.
    parser = RulesCvParser(SkillMatcher(dico))
    impact = {}
    for p3 in ("test", "tuning"):
        a = {"before": [0, 0, 0], "after": [0, 0, 0]}
        for spec in load_specs(p3):
            if spec["layout"] == "image_only":
                continue
            want = set(load_expected(spec["id"])["skills"])
            raw = extract_text(build_pdf(spec))
            for label, txt in (("before", raw), ("after", anonymizer.anonymize(raw).text)):
                got = {s.id for s in parser.parse_text(txt).profile_draft.skills}
                a[label][0] += len(got & want)
                a[label][1] += len(got - want)
                a[label][2] += len(want - got)
        impact[p3] = {
            k: (v[0] / (v[0] + v[2]), v[0] / (v[0] + v[1]) if v[0] + v[1] else 1.0)
            for k, v in a.items()
        }
    return dict(tot=tot, leak=leak, keep=(keep_masked, keep_total), identity=identity_leak_cvs,
                n_cv=len(list((BASE / subset).glob("*.cv.json"))), latencies=latencies,
                startup=startup, peak=peak_mb, impact=impact, details=leak_details)  # fmt: skip


def report(subset: str, model: str, m: dict[str, Any]) -> bool:
    th = json.loads((BASE / "thresholds.json").read_text(encoding="utf-8"))
    ok = True
    print(f"# Anonymisation — jeu « {subset} », modèle {model} ({m['n_cv']} CV synthétiques)\n")
    print("| Type | Détectés / annotés | Rappel | IC Wilson 95 % | Seuil | Verdict |")
    print("|---|---|---|---|---|---|")
    for kind in ("names", "emails", "phones", "urls", "addresses", "birth_dates", "nir", "iban"):
        n, k = m["tot"][kind], m["tot"][kind] - m["leak"][kind]
        lo, hi = wilson(k, n)
        thr = th["recall_min"].get(kind)
        zero = th.get("max_leaks", {}).get(kind)
        verdict = "info"
        if thr is not None:
            good = k / n >= thr and (zero is None or m["leak"][kind] <= zero)
            verdict = "PASS" if good else "FAIL"
            ok &= good
        print(f"| {kind} | {k} / {n} | {k / n:.1%} | {lo:.1%} – {hi:.1%} | "
              f"{'≥ ' + format(thr, '.0%') if thr else '—'} | {verdict} |")  # fmt: skip
    ident = len(m["identity"])
    good = ident / m["n_cv"] <= th["candidate_identity_leak_rate_max"]
    ok &= good
    lo, hi = wilson(ident, m["n_cv"])
    print(f"\n- CV dont l'identité du candidat fuit : **{ident} / {m['n_cv']}** "
          f"(IC {lo:.0%}–{hi:.0%}) → {'PASS' if good else 'FAIL'} ; CV : {m['identity']}")  # fmt: skip
    masked, total = m["keep"]
    rate = masked / total
    good = rate <= th["over_masking_max"]
    ok &= good
    print(f"- Sur-masquage : **{masked} / {total}** termes à conserver masqués ({rate:.1%}) → "
          f"{'PASS' if good else 'FAIL'}")  # fmt: skip
    for p3, vals in m["impact"].items():
        (r0, p0), (r1, p1) = vals["before"], vals["after"]
        lim = th["parser_impact_max_loss"]
        good = (r0 - r1) <= lim["skills_recall"] and (p0 - p1) <= lim["skills_precision"]
        if p3 == "test":
            ok &= good
        print(f"- Parseur (partie 3, jeu {p3}) : rappel {r0:.1%} → {r1:.1%}, précision "
              f"{p0:.1%} → {p1:.1%} → {'PASS' if good else 'FAIL'}")  # fmt: skip
    lat = sorted(m["latencies"])
    p95 = lat[min(len(lat) - 1, math.ceil(0.95 * len(lat)) - 1)]
    for label, val, lim, unit in (("latence p95", p95, th["latency_p95_s_max"], "s"),
                                  ("démarrage", m["startup"], th["startup_s_max"], "s"),
                                  ("mémoire max", m["peak"], th["peak_rss_mb_max"], "Mo")):  # fmt: skip
        good = val <= lim
        ok &= good
        print(f"- {label} : {val:.2f} {unit} (max {lim}) → {'PASS' if good else 'FAIL'}")
    print(f"- latence médiane : {statistics.median(lat):.3f} s")
    for line in m["details"]:
        print("  DETAIL", line)
    print(f"\n**Verdict global : {'PASS' if ok else 'FAIL'}** (n'active rien)")
    return ok


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--subset", choices=("tuning", "test"), default="tuning")
    ap.add_argument("--model", default="fr_core_news_md")
    ap.add_argument("--details", action="store_true", help="liste les fuites (local seulement)")
    args = ap.parse_args()
    verify_frozen()
    report(args.subset, args.model, measure(args.subset, args.model, args.details))
