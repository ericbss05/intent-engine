"""Motifs (regex) des informations identifiantes. Tout est LOCAL : aucun détecteur prédéfini de
Presidio n'est chargé (l'un d'eux, `UrlRecognizer`, télécharge la liste des suffixes de domaine
au démarrage via `tldextract` : accès réseau interdit ici).

Chaque motif est volontairement lisible. Priorité au RAPPEL (ne rien laisser fuir) : un
sur-masquage est mesuré à part et corrigeable, une fuite non.
"""

import re

from presidio_analyzer import Pattern, PatternRecognizer

_UP = "A-ZÀ-ÝŒ"
_LOW = "a-zà-ÿœ"
_WORD = r"[\wÀ-ÿŒœ'’\-]"
_URL_STOP = r"""\s<>"'()|,;"""

EMAIL = r"[\w.%+\-]+@[A-Za-z0-9\-]+(?:\.[A-Za-z0-9\-]+)+"

# 1) schéma explicite ; 2) sites de profils connus ; 3) domaine nu ; 4) identifiant « @pseudo ».
_PROFILE_SITES = (
    r"linkedin\.com|github\.com|gitlab\.com|bitbucket\.org|twitter\.com|x\.com|instagram\.com|"
    r"facebook\.com|behance\.net|dribbble\.com|medium\.com|malt\.fr|kaggle\.com|youtube\.com|"
    r"tiktok\.com|stackoverflow\.com|welcometothejungle\.com"
)
URL_SCHEME = rf"(?i)\b(?:https?://|www\.)[^{_URL_STOP}]*[^{_URL_STOP}.:!?]"
URL_PROFILE = (
    rf"(?i)\b(?:[a-z0-9\-]+\.)?(?:{_PROFILE_SITES})(?:/[^{_URL_STOP}]*[^{_URL_STOP}.:!?])?"
)
URL_BARE = (
    rf"(?i)(?<![\w@.\-])[a-z0-9][a-z0-9\-]{{1,60}}\.(?:fr|com|io|me|dev|eu|org|co|app)"
    rf"(?:/[^{_URL_STOP}]*[^{_URL_STOP}.:!?])?(?![\w@])"
)
URL_HANDLE = r"(?<![\w.@])@[A-Za-z0-9_]{3,30}\b"

# Téléphones : France (0X XX XX XX XX, séparateurs espace . -), +33 / 0033 (avec « (0) » éventuel),
# puis tout numéro international commençant par « + ».
PHONE_FR = (
    r"(?<![\w+])(?:(?:\+|00)\s?33[\s.\-]?(?:\(0\)[\s.\-]?)?|0)[1-9](?:[\s.\-]?\d{2}){4}(?!\d)"
)
PHONE_INTL = r"(?<![\w+])\+\d{1,3}[\s.\-]?(?:\(0\)[\s.\-]?)?\d(?:[\s.\-]?\d){7,12}(?!\d)"

# NIR (sécurité sociale) : 13 chiffres + clé de 2 chiffres, avec ou sans espaces.
NIR = (
    r"(?<!\d)[12][\s.]?\d{2}[\s.]?(?:0[1-9]|1[0-2]|[2-9]\d)[\s.]?(?:\d{2}|2[AB])"
    r"[\s.]?\d{3}[\s.]?\d{3}(?:[\s.]?\d{2})?(?!\d)"
)
IBAN = r"\b[A-Z]{2}\d{2}(?: ?[A-Z0-9]{4}){3,7}(?: ?[A-Z0-9]{1,3})?\b"

# Date de naissance : uniquement avec un indice (« né le », « date de naissance »), sinon on
# masquerait toutes les dates du CV. Le lieu de naissance (« à Lille ») est masqué avec.
_DATE = r"(?:\d{1,2}(?:er)?\s+[a-zéû]+\.?\s+\d{4}|\d{1,2}[/.\-]\d{1,2}[/.\-]\d{2,4})"
_BIRTHPLACE = (
    rf"(?:\s+(?:à|a|in)\s+[{_UP}][\wÀ-ÿŒœ'’\-]*(?:[ \-][{_UP}{_LOW}][\wÀ-ÿŒœ'’\-]*){{0,2}})?"
)
BIRTH_DATE = [
    rf"(?i)\b(?:n[ée]e?|born)(?:\s+(?:le|on))?\s+{_DATE}{_BIRTHPLACE}",
    rf"(?i)\b(?:date\s+de\s+naissance|date\s+of\s+birth|dob)\s*:?\s*{_DATE}",
]

# Adresses : numéro + type de voie + nom (jusqu'à une virgule, un chiffre ou une fin de ligne),
# code postal français + ville, boîtes postales.
_STREET_TYPES = (
    r"rue|avenue|av\.|boulevard|bd|chemin|impasse|all[ée]e|place|route|quai|cours|square|passage|"
    r"villa|cit[ée]|r[ée]sidence|esplanade|promenade|lotissement|hameau"
)
STREET = (
    rf"(?i)(?<!\d)\d{{1,3}}\s?(?:bis|ter)?[,\s]+(?:{_STREET_TYPES})(?![\wÀ-ÿ])[^\n,;|\d]{{0,45}}"
)
STREET_NO_NUMBER = (
    rf"(?i)\b(?:{_STREET_TYPES})\s+(?:de\s+la|de\s+l'|des|du|de|d')\s*[{_UP}][^\n,;|\d]{{1,40}}"
)
_CITY_EXTRA = rf"(?:[ \-]+(?:[{_UP}][\wÀ-ÿŒœ'’\-]*|sur|sous|en|de|la|le|les|du|lès|aux|d'|l'))"
POSTCODE_CITY = (
    rf"(?<!\d)(?:0[1-9]|[1-8]\d|9[0-5]|97[1-6]|98[4-9])\d{{3}}[ \t]+[{_UP}][\wÀ-ÿŒœ'’\-]*"
    rf"(?:{_CITY_EXTRA}){{0,3}}(?:[ \t]+CEDEX(?:[ \t]*\d{{1,2}})?)?"
)
PO_BOX = rf"(?i)\b(?:BP|CS|TSA)\s?\d{{2,5}}\b(?:\s+\d{{5}}\s+[{_UP}][\wÀ-ÿŒœ'’\-]+)?"
LONE_POSTCODE = r"(?<![\d/.])(?:0[1-9]|[1-8]\d|9[0-5]|97[1-6]|98[4-9])\d{3}(?![\d/])"

# Titres de civilité / mots-indices : le mot qui SUIT est un nom de personne.
NAME_CUE = (
    rf"(?i:\b(?:tuteur|tutrice|responsable|r[ée]f[ée]rent|r[ée]f[ée]rente|manager|encadrant|"
    rf"encadrante|ma[iî]tre\s+de\s+stage|contact|recommand[ée]\s+par|superviseur|"
    rf"M\.|Mme|Mlle|Mr|Monsieur|Madame)\b)[ \t]*(?:de\s+stage\s*|hi[ée]rarchique\s*)?:?[ \t]*"
    rf"(?i:(?:M\.|Mme|Mlle|Mr|Monsieur|Madame)[ \t]+)?"
    rf"((?:[{_UP}][\wÀ-ÿŒœ'’\-]+|(?:de|du|des|la|le|van|von|den|el|al|ben|d'|l')(?=[ \t]+[{_UP}]))"
    rf"(?:[ \t]+(?:[{_UP}][\wÀ-ÿŒœ'’\-]+|(?:de|du|des|la|le|van|von|den|el|al|ben|d'|l')"
    rf"(?=[ \t]+[{_UP}]))){{0,3}})"
)

PATTERNS: dict[str, list[str]] = {
    "EMAIL": [EMAIL],
    "URL": [URL_SCHEME, URL_PROFILE, URL_BARE, URL_HANDLE],
    "PHONE": [PHONE_FR, PHONE_INTL],
    "NIR": [NIR],
    "IBAN": [IBAN],
    "BIRTH_DATE": BIRTH_DATE,
    "STREET": [STREET, STREET_NO_NUMBER],
    "POSTCODE_CITY": [POSTCODE_CITY],
    "PO_BOX": [PO_BOX],
}
# Les regex sont déjà écrites avec leurs drapeaux (?i) quand il le faut.
_FLAGS = re.UNICODE | re.MULTILINE


def build_pattern_recognizers() -> list[PatternRecognizer]:
    recognizers = []
    for entity, regexes in PATTERNS.items():
        patterns = [
            Pattern(name=f"{entity}_{i}", regex=rx, score=0.9) for i, rx in enumerate(regexes)
        ]
        recognizers.append(
            PatternRecognizer(
                supported_entity=entity,
                patterns=patterns,
                supported_language="fr",
                global_regex_flags=_FLAGS,
            )
        )
    return recognizers
