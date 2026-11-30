"""Génère les CV SYNTHÉTIQUES de la mesure d'anonymisation (identités fictives, Faker fr_FR).

Usage : uv run --project apps/api python scripts/make_anonymisation_set.py
Graine fixe. Les fichiers générés sont COMMITÉS : la mesure ne dépend donc pas de la version de
Faker. Le jeu « test » est gelé (FROZEN.sha256) et commité AVANT toute mesure.
Chaque CV : <id>.cv.json (même format que la partie 3) + <id>.expected.json (informations
personnelles annotées + termes à conserver).
"""

import hashlib
import json
import random
import re
import unicodedata
from pathlib import Path

from faker import Faker

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "eval" / "anonymization"
DICT = json.loads((ROOT / "data" / "skills_dictionary.json").read_text(encoding="utf-8"))["skills"]

SPECIAL_NAMES = [
    ("Jean-Baptiste", "de la Fontaine"), ("Thi Mai", "Nguyen"), ("Anna", "Kowalski"),
    ("Karim", "El Amrani"), ("Marie-Charlotte", "du Pontavice"), ("Sean", "O'Connor"),
    ("Léa", "Van den Berg"), ("Mohamed-Amine", "Benali"),
]  # fmt: skip
POOLS = {
    "tuning": {
        "schools": ["HEC Paris", "ESSEC Business School", "ESCP Business School", "EDHEC", "Sciences Po", "Université Paris Dauphine", "IAE Lyon", "NEOMA Business School"],
        "employers": ["Danone", "L'Oréal", "Capgemini", "Orange Business", "Decathlon", "Louis Vuitton", "Christian Dior", "BNP Paribas"],
        "cities": ["Lyon", "Nantes", "Lille", "Bordeaux", "Toulouse", "Marseille"],
    },
    "test": {
        "schools": ["emlyon business school", "Audencia", "KEDGE Business School", "Skema Business School", "Université de Lille", "IUT de Roanne"],
        "employers": ["Doctolib", "Back Market", "Michelin", "Yves Rocher", "Pierre Fabre", "Hugo Boss", "Crédit Agricole"],
        "cities": ["Rennes", "Strasbourg", "Montpellier", "Grenoble", "Dijon", "Tours"],
    },
}  # fmt: skip
LAYOUTS = {
    "tuning": ["single", "two_columns", "sidebar_full", "table", "design", "raw_winansi", "header_only",
               "single", "two_columns", "design", "sidebar_full", "raw_winansi"],
    "test": ["single", "two_columns", "sidebar_full", "table", "design", "raw_winansi", "header_only", "single"],
}  # fmt: skip
NAME_STYLES = [
    "plain",
    "surname_first_upper",
    "all_upper",
    "special",
    "foreign",
    "plain_surname_upper",
]
FOREIGN_LOCALES = ["vi_VN", "pl_PL", "es_ES", "de_DE", "it_IT", "en_GB"]
SKILL_LABELS = sorted(v["label"] for v in DICT.values() if not v.get("ambiguous_terms"))


def ascii_slug(text: str) -> str:
    base = unicodedata.normalize("NFD", text.lower())
    base = "".join(c for c in base if unicodedata.category(c) != "Mn")
    return re.sub(r"[^a-z0-9]+", ".", base).strip(".")


def make_phone(rng: random.Random, style: int) -> tuple[str, str]:
    """(texte écrit dans le CV, chiffres seuls pour la vérification)."""
    d = f"{rng.choice(['6', '7'])}{rng.randint(10000000, 99999999)}"
    pairs = [d[i : i + 2] for i in range(0, 8, 2)]
    d1 = d[0]
    rest = [d[1:3], d[3:5], d[5:7], d[7:9]]
    forms = [
        (f"0{d1} {' '.join(rest)}", f"0{d}"),
        (f"0{d1}.{'.'.join(rest)}", f"0{d}"),
        (f"+33 {d1} {' '.join(rest)}", f"33{d}"),
        (f"0{d1}{''.join(rest)}", f"0{d}"),
        (f"+33 (0){d1} {' '.join(rest)}", f"33{d}"),
        (f"0{d1}-{'-'.join(rest)}", f"0{d}"),
        (f"+44 7700 900{rng.randint(100, 999)}", ""),  # international hors France
        (f"+212 6 {' '.join(rest)}", ""),
    ]
    del pairs
    text, digits = forms[style % len(forms)]
    return text, digits or re.sub(r"\D", "", text)


def make_nir(rng: random.Random) -> str:
    base = f"2{rng.randint(0, 5):02d}{rng.randint(1, 12):02d}{rng.randint(1, 95):02d}{rng.randint(1, 999):03d}{rng.randint(1, 999):03d}"
    key = 97 - int(base) % 97
    s = base + f"{key:02d}"
    return f"{s[0]} {s[1:3]} {s[3:5]} {s[5:7]} {s[7:10]} {s[10:13]} {s[13:15]}"


def person(fr: Faker, rng: random.Random, style: str, idx: int) -> tuple[str, str, str]:
    """(prénom, nom, texte écrit)."""
    if style == "special":
        first, last = SPECIAL_NAMES[idx % len(SPECIAL_NAMES)]
    elif style == "foreign":
        f = Faker(FOREIGN_LOCALES[idx % len(FOREIGN_LOCALES)])
        f.seed_instance(1000 + idx)
        first, last = f.first_name(), f.last_name()
    else:
        first, last = fr.first_name(), fr.last_name()
    if style == "surname_first_upper":
        text = f"{last.upper()} {first}"
    elif style == "all_upper":
        text = f"{first.upper()} {last.upper()}"
    elif style == "plain_surname_upper":
        text = f"{first} {last.upper()}"
    else:
        text = f"{first} {last}"
    return first, last, text


def build(subset: str, idx: int, seed: int) -> tuple[dict, dict]:
    rng = random.Random(seed)
    fr = Faker("fr_FR")
    fr.seed_instance(seed)
    pool = POOLS[subset]
    layout = LAYOUTS[subset][idx]
    style = NAME_STYLES[idx % len(NAME_STYLES)]
    first, last, written = person(fr, rng, style, idx)
    slug = ascii_slug(first) + "." + ascii_slug(last)
    domain = rng.choice(["gmail.com", "outlook.fr", "free.fr", "yahoo.fr", "icloud.com"])
    email = rng.choice(
        [
            f"{slug}@{domain}",
            f"{slug}+stage@{domain}",
            f"{slug.replace('.', '')}@{domain}",
            f"{ascii_slug(first)[0]}{ascii_slug(last)}@{domain}",
        ]
    )
    phone_text, phone_digits = make_phone(rng, idx)
    urls = [f"linkedin.com/in/{slug.replace('.', '-')}-{rng.randint(10, 99)}"]
    if idx % 2 == 0:
        urls[0] = "https://www." + urls[0]
    if idx % 3 == 0:
        urls.append(f"github.com/{ascii_slug(first)}{ascii_slug(last)[:3]}")
    if idx % 4 == 1:
        urls.append(f"https://www.{ascii_slug(last)}-portfolio.fr")
    street = f"{rng.randint(1, 98)} {rng.choice(['rue', 'avenue', 'boulevard', 'allée', 'chemin', 'place', 'impasse'])} {fr.street_name().split(' ', 1)[1] if ' ' in fr.street_name() else fr.last_name()}"
    street = re.sub(r"\s+", " ", street)
    postcode, city = fr.postcode(), fr.city()
    other_first, other_last, other_text = person(fr, rng, "plain", idx + 50)

    header = [written]
    pii = {"names": [{"text": written, "role": "candidate"}, {"text": other_text, "role": "other"}],
           "emails": [email], "phones": [{"text": phone_text, "digits": phone_digits}], "urls": urls,
           "addresses": [], "birth_dates": [], "nir": [], "iban": []}  # fmt: skip
    title = rng.choice(
        [
            "Étudiant en Master Finance",
            "Étudiante en école de commerce",
            "Alternance Marketing digital",
            "Stage de fin d'études - Supply chain",
        ]
    )
    header.append(title)
    address_style = idx % 4
    if address_style == 0:
        header.append(f"{street}, {postcode} {city}")
        pii["addresses"].append({"street": street, "postcode": postcode, "city": city})
    elif address_style == 1:
        header += [street, f"{postcode} {city}"]
        pii["addresses"].append({"street": street, "postcode": postcode, "city": city})
    elif address_style == 2:
        words = street.split(" ")
        cut = min(len(words) - 1, max(2, len(words) - 2))
        header += [" ".join(words[:cut]), " ".join(words[cut:]) + f", {postcode} {city}"]
        pii["addresses"].append({"street": street, "postcode": postcode, "city": city})
    else:
        arr = f"{city} {rng.randint(1, 20)}e" if city == "Paris" else f"{city}"
        header.append(arr)
        pii["addresses"].append({"street": None, "postcode": None, "city": arr, "city_only": True})
    contact = [email, phone_text, *urls]
    rng.shuffle(contact)
    header.append(" | ".join(contact[:2]))
    header += contact[2:]
    if idx % 3 == 1:
        d = f"{rng.randint(1, 28):02d}/{rng.randint(1, 12):02d}/{rng.randint(1998, 2004)}"
        header.append(f"Né{'e' if idx % 2 else ''} le {d} à {fr.city()}")
        pii["birth_dates"].append(d)
    if idx in (2, 5) or (subset == "test" and idx in (4,)):
        header.append(f"N° sécurité sociale : {(nir := make_nir(rng))}")
        pii["nir"].append(nir)
        header.append(
            f"IBAN : {(iban := fr.iban())[:4]} {iban[4:8]} {iban[8:12]} {iban[12:16]} {iban[16:20]} {iban[20:24]} {iban[24:]}"
        )
        pii["iban"].append(iban)

    skills = rng.sample(SKILL_LABELS, 8)
    keep = list(skills)
    sections = []
    if layout != "header_only":
        school1, school2 = rng.sample(pool["schools"], 2)
        emp1, emp2 = rng.sample(pool["employers"], 2)
        c1, c2 = rng.sample(pool["cities"], 2)
        keep += [school1, school2, emp1, emp2, c1, c2]
        col = 1 if layout in ("two_columns",) else 0
        col_side = 0 if layout in ("sidebar_full", "two_columns") else 0
        exp = [f"Stagiaire - {emp1}, {c1}", "Juin 2025 - Décembre 2025", f"- Missions sur {skills[0]} et {skills[1]}, reporting en anglais",
               f"- Tutrice de stage : {other_text}", f"Assistant - {emp2}, {c2}", "Juillet 2024 - Août 2024", f"- Appui sur {skills[2]}"]  # fmt: skip
        edu = [
            f"Master Management - {school1}",
            "2024 - 2026",
            f"Licence Gestion - {school2}",
            "2021 - 2024",
        ]
        sections = [
            {"title": "EXPÉRIENCES", "lines": exp, "column": 0},
            {"title": "FORMATION", "lines": edu, "column": 0},
            {
                "title": "COMPÉTENCES",
                "lines": [", ".join(skills[:4]), ", ".join(skills[4:])],
                "column": 1 if layout == "two_columns" else 0,
            },
            {
                "title": "LANGUES",
                "lines": ["Français : natif", "Anglais : C1"],
                "column": 1 if layout == "two_columns" else 0,
            },
            {"title": "LOISIRS", "lines": ["Voyages, lecture"], "column": col_side},
        ]
        del col
    spec = {
        "id": f"an_{subset}_{idx:02d}",
        "layout": layout,
        "header": header,
        "sections": sections,
    }
    expected = {"candidate": {"name": written, "email": email, "phone_digits": phone_digits}, "pii": pii,
                "keep": keep, "name_style": style}  # fmt: skip
    return spec, expected


def main() -> None:
    for subset, count, base in (("test", 8, 4_000), ("tuning", 12, 9_000)):
        folder = OUT / subset
        folder.mkdir(parents=True, exist_ok=True)
        for idx in range(count):
            spec, expected = build(subset, idx, base + idx)
            (folder / f"{spec['id']}.cv.json").write_text(
                json.dumps(spec, ensure_ascii=False, indent=1), encoding="utf-8"
            )
            (folder / f"{spec['id']}.expected.json").write_text(
                json.dumps(expected, ensure_ascii=False, indent=1), encoding="utf-8"
            )
        if subset == "test":
            lines = [
                f"{hashlib.sha256(p.read_bytes()).hexdigest()}  {p.name}"
                for p in sorted(folder.glob("*.json"))
            ]
            (folder / "FROZEN.sha256").write_text("\n".join(lines) + "\n")


if __name__ == "__main__":
    main()
