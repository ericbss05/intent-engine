# Évaluation de l'anonymisation (partie 4)

> **Lecture honnête d'abord.** Les 20 CV sont **synthétiques** (identités Faker fr_FR, mises en page fabriquées par nos soins) : c'est un **plafond optimiste**, pas une promesse sur de vrais CV. **PASS ici = condition nécessaire, pas suffisante** : avant toute activation, contrôle manuel sur 3 à 5 vrais CV de volontaires (local, jamais dans Git). Avec 8 CV de test, un score parfait est compatible avec un vrai rappel d'environ 80 % pour les noms (borne basse de l'intervalle de Wilson).

## Protocole
1. Seuils validés par l'utilisateur **avant** toute mesure : `data/eval/anonymization/thresholds.json`, `docs/seuils-anonymisation.md`.
2. Jeu de **test gelé** (8 CV) généré et **commité en premier**, avec ses empreintes SHA-256 (`FROZEN.sha256`, vérifiées par le script et par `test_frozen_test_set_is_unchanged`). Puis jeu de **réglage** (12 CV).
3. Première mesure sur le réglage, puis arrêt pour validation (point b). **Une seule** itération de règles, décidée avec l'utilisateur.
4. Mesure **unique** sur le jeu gelé. **Aucune règle modifiée après.**
5. Définitions : **fuite** = un élément annoté qui subsiste, même en partie, dans le texte anonymisé ; **sur-masquage** = terme à conserver (compétence, école, employeur, ville d'expérience) présent dans le texte extrait mais absent après masquage ; **identité du candidat** = nom, e-mail, téléphone. Les valeurs détectées ne sont jamais écrites dans ce rapport.

## Première mesure — jeu de réglage (12 CV), avant toute retouche
| | md | sm | Seuil |
|---|---|---|---|
| noms | 24/24 | 24/24 | ≥ 95 % |
| e-mails / téléphones / URLs | 12/12 · 12/12 · 19/19 | idem | 0 fuite / 0 fuite / ≥ 95 % |
| adresses | 11/12 (91,7 %) | 11/12 | ≥ 90 % |
| CV dont l'identité du candidat fuit | 0/12 | 0/12 | 0 |
| **sur-masquage** | **7/149 (4,7 %) : FAIL** | 7/149 : FAIL | ≤ 2 % |
| parseur partie 3, jeu gelé : rappel | 80,3 % → 80,3 % | 80,3 % → 78,8 % | perte ≤ 3 pts |
| mémoire max / démarrage | ≈ 418 Mo / 2,4 s | ≈ 212 Mo / 1,9 s | 800 Mo / 10 s |

**Lecture** : sm et md se valent sur ces CV ; md reste retenu (choix fait avant mesure). Les 7 sur-masquages sont des marques à nom propre prises pour des personnes. L'unique fuite d'adresse venait d'un code postal d'outre-mer (voir ci-dessous).

## Changements après cette mesure (une itération, sur le réglage)
| Changement | Pourquoi | Général ? |
|---|---|---|
| Règle « employeur » : un nom NER juste après « - », « \| », « @ », « chez » n'est pas masqué, sauf mot-indice avant | sur-masquage 4,7 % | oui (aucun nom de marque dans le code) |
| Expression des codes postaux : `97[1-6]\d{3}` (6 chiffres) corrigée en `97[1-6]\d{2}` | **bogue** : les codes d'outre-mer n'étaient jamais reconnus | oui |
| Après un code postal, le reste du segment est la ville | villes à noms composés/inhabituels mal coupées | oui |
| Mots-indices élargis (encadré par, sous la direction de, recommandé par…) | demande de l'utilisateur | oui |
| Répétitions des regex bornées, plafond de longueur, délai | sécurité (ADR 0017) | oui |

Résultat sur le **réglage** après ces changements : sur-masquage 0/149, adresses 12/12, identité du candidat 0/12 (aucune autre valeur modifiée). **Biais à connaître** : ces corrections ont été trouvées en regardant le jeu de réglage ; elles sont donc optimistes sur ce jeu, d'où le jeu gelé.

## Mesure unique — jeu de test GELÉ (8 CV)
| Type | Détectés / annotés | Rappel | IC Wilson 95 % | Seuil | Verdict |
|---|---|---|---|---|---|
| names | 16 / 16 | 100.0% | 80.6% – 100.0% | ≥ 95% | PASS |
| emails | 8 / 8 | 100.0% | 67.6% – 100.0% | ≥ 95% | PASS |
| phones | 8 / 8 | 100.0% | 67.6% – 100.0% | ≥ 95% | PASS |
| urls | 13 / 13 | 100.0% | 77.2% – 100.0% | ≥ 95% | PASS |
| addresses | 8 / 8 | 100.0% | 67.6% – 100.0% | ≥ 90% | PASS |
| birth_dates | 3 / 3 | 100.0% | 43.8% – 100.0% | — | info |
| nir | 3 / 3 | 100.0% | 43.8% – 100.0% | — | info |
| iban | 3 / 3 | 100.0% | 43.8% – 100.0% | — | info |

- CV dont l'identité du candidat fuit : **0 / 8** (IC 0%–32%) → PASS ; CV : []
- Sur-masquage : **0 / 97** termes à conserver masqués (0.0%) → PASS
- Parseur (partie 3, jeu test) : rappel 80.3% → 80.3%, précision 94.6% → 94.6% → PASS
- Parseur (partie 3, jeu tuning) : rappel 97.2% → 97.2%, précision 100.0% → 100.0% → PASS
- latence p95 : 0.03 s (max 1.0) → PASS
- démarrage : 2.55 s (max 10.0) → PASS
- mémoire max : 416.98 Mo (max 800) → PASS
- latence médiane : 0.017 s

**Verdict global : PASS** (n'active rien)


### Ce que ce résultat dit — et ne dit pas
- Tous les seuils sont atteints, y compris **0 CV dont l'identité du candidat fuit**. Mais **n = 8** : l'intervalle de Wilson à 95 % reste large (noms : 80,6 %–100 %).
- Le jeu de test a des employeurs et écoles **différents** du jeu de réglage (par construction), ce qui teste un peu la généralité de la règle « employeur » ; ce n'est pas un test sur de vrais CV.
- Le parseur de la partie 3 n'est pas affecté : l'anonymisation retire surtout l'en-tête, que le parseur n'utilise pas déjà.
- **Non mesuré** : tiers cités dans les lignes d'expérience sans mot-indice (risque accepté, ADR 0016) ; noms rares/étrangers dans le corps du texte ; vrais CV ; comparaison sm vs md **après** la modification des règles (faite seulement avant) ; taille réelle de l'image Docker en build propre.
- Fuites partielles connues hors score : une URL coupée par la mise en page PDF sur deux lignes peut laisser un fragment (ex. « an-84 ») ; le score d'URL ne l'a pas compté (il exige l'URL entière).

## Reproduire
```
uv run --project apps/api python scripts/eval_anonymisation.py --subset tuning [--model fr_core_news_sm] [--details]
uv run --project apps/api python scripts/eval_anonymisation.py --subset test     # jeu gelé
```
Le script n'active rien. `--details` liste les fuites (valeurs annotées FICTIVES) : local seulement.
