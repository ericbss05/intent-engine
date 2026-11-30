# Évaluation du parseur de CV à règles (partie 3)

_Généré par `scripts/eval_cv.py` le 2026-11-30 (UTC). Dictionnaire : version `2026-11-30-draft1` (222 compétences)._

## Comment lire ces chiffres

- Les CV sont **synthétiques** : inventés puis annotés par le même auteur (Claude Code), avec le même dictionnaire. Les chiffres sont donc un **plafond optimiste** ; **aucune mesure n'a été faite sur de vrais CV**. À re-mesurer avec des CV de volontaires (consentement explicite) avant toute affirmation de performance.
- **Deux jeux séparés.** *Réglage* (11 CV + 1 scan) : utilisé pour ajuster les règles. *Test* (6 CV) : annotations **gelées et commitées avant toute mesure** (empreintes SHA-256 dans `data/eval/cv/test/FROZEN.sha256`, vérifiées ici : le script refuse de mesurer si un fichier a changé), **mesuré une seule fois, sans ajustement des règles ensuite**. Seul le jeu de test donne une idée de la généralisation ; le jeu de réglage est forcément flatteur.
- Règle d'annotation : sont attendues les compétences du dictionnaire que **le CV énonce**, dans les sections conservées (hors loisirs/associatif/infos personnelles, hors intitulés de diplômes), **même sous une forme dérivée** (« suivi budgétaire » compte pour budget) : ces manques sont donc de vrais manques du parseur.

### Modifications d'annotations après la première exécution (jeu de réglage)

Transparence : après une première mesure sur le jeu de réglage, **6 compétences ont été ajoutées** aux annotations (oublis évidents de l'annotateur, repérés comme faux positifs apparents). Cela affaiblit la mesure du jeu de réglage, d'où le jeu de test gelé.

| CV | Compétence ajoutée |
|---|---|
| cv01_finance_1col | Tableaux de bord (« reporting ») |
| cv02_marketing_2col | Marketing digital (« assistant marketing digital ») |
| cv03_data_sidebar | Tableaux de bord ; Google Analytics (section certifications) |
| cv04_sales_table | Vente B2C (« vente en magasin ») |
| cv09_sans_titres | Rédaction (« rédaction de contrats ») |

Deux règles du parseur ont aussi été ajustées sur ce jeu après la première exécution : ne pas chercher de compétences dans les intitulés de diplômes, et ne pas prendre les noms d'outils (Google Ads, HubSpot…) pour des certifications.

## Jeu de TEST (gelé, mesuré une fois) — la mesure qui compte

| Mesure | Résultat |
|---|---|
| **Rappel des compétences** | **80.3%** (53/66) |
| **Précision des compétences** | **94.6%** (53/56) |
| Langues (langue **et** niveau exacts) | 16/16 |
| Certifications retrouvées | 2/2 |
| Compétences annotées **hors dictionnaire** (non comptées) | 5 |
| PDF image seul refusé | 0/0 |

| CV | Mise en page | Attendues | Retrouvées | Rappel | Précision |
|---|---|---|---|---|---|
| t01_banque_privee | single | 9 | 8 | 89% | 89% |
| t02_rse_deux_colonnes | two_columns | 8 | 6 | 75% | 100% |
| t03_ecommerce_bandeau | sidebar | 12 | 8 | 67% | 100% |
| t04_achats_tableau | table | 10 | 7 | 70% | 78% |
| t05_conseil_design | design | 13 | 10 | 77% | 100% |
| t06_data_en | single | 14 | 14 | 100% | 100% |

Compétences **manquées** (faux négatifs) :

- t01_banque_privee : Analyse de crédit
- t02_rse_deux_colonnes : Budget et prévisions
- t02_rse_deux_colonnes : Formation professionnelle
- t03_ecommerce_bandeau : A/B testing
- t03_ecommerce_bandeau : Optimisation du taux de conversion
- t03_ecommerce_bandeau : E-commerce
- t03_ecommerce_bandeau : Email marketing
- t04_achats_tableau : Gestion des stocks
- t04_achats_tableau : Achats
- t04_achats_tableau : Négociation fournisseurs
- t05_conseil_design : Conseil
- t05_conseil_design : Étude de marché
- t05_conseil_design : Prise de parole en public

**Faux positifs** :

- t01_banque_privee : Tableaux de bord
- t04_achats_tableau : Supply chain
- t04_achats_tableau : Rédaction

## Jeu de réglage (flatteur : les règles y ont été ajustées)

| Mesure | Résultat |
|---|---|
| **Rappel des compétences** | **97.2%** (104/107) |
| **Précision des compétences** | **100.0%** (104/104) |
| Langues (langue **et** niveau exacts) | 27/27 |
| Certifications retrouvées | 6/6 |
| Compétences annotées **hors dictionnaire** (non comptées) | 5 |
| PDF image seul refusé | 1/1 |

| CV | Mise en page | Attendues | Retrouvées | Rappel | Précision |
|---|---|---|---|---|---|
| cv01_finance_1col | single | 11 | 10 | 91% | 100% |
| cv02_marketing_2col | two_columns | 11 | 11 | 100% | 100% |
| cv03_data_sidebar | sidebar | 13 | 13 | 100% | 100% |
| cv04_sales_table | table | 8 | 8 | 100% | 100% |
| cv05_supply_accents | raw_winansi | 9 | 8 | 89% | 100% |
| cv06_consulting_en | single | 10 | 10 | 100% | 100% |
| cv07_luxe_design | design | 9 | 9 | 100% | 100% |
| cv08_rh_atypique | single | 11 | 10 | 91% | 100% |
| cv09_sans_titres | single | 6 | 6 | 100% | 100% |
| cv10_infos_sensibles | single | 6 | 6 | 100% | 100% |
| cv11_dev_2col_en | two_columns | 13 | 13 | 100% | 100% |
| cv12_scanne_image | image_only | erreur `cv_no_text` | — | — | — |

Compétences **manquées** (faux négatifs) :

- cv01_finance_1col : Budget et prévisions
- cv05_supply_accents : Budget et prévisions
- cv08_rh_atypique : Formation professionnelle

**Faux positifs** :

- aucun

## Limites connues

- Un en-tête pleine largeur (bandeau) au-dessus de deux colonnes empêche la détection des colonnes : les lignes des deux colonnes se mélangent.
- Les termes ambigus (C, R, Go, ML, Communication, Audit, Budget, Conseil…) ne comptent que dans une section « compétences » : on perd du rappel (« budget » écrit dans une expérience) pour gagner en précision. Choix assumé (ADR 0012).
- Les formes dérivées ne sont pas reconnues (« budgétaire » ≠ « budget », « plan de formation » ≠ « formation professionnelle ») : pas de lemmatisation, volontairement.
- Niveaux de langue : « courant » → C1, « avancé » → B2… est une convention, pas une mesure ; l'étudiant corrige.
- Expériences/formations : heuristique sur les dates ; non mesurée ici (seulement le nombre de blocs dans les tests).
