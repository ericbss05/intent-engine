# Évaluation du parseur de CV à règles (partie 3)

_Généré par `scripts/eval_cv.py` le 2026-11-30 (UTC). Dictionnaire : version `2026-11-30-draft1` (222 compétences)._

## ⚠️ Lire avant d'interpréter les chiffres

- Les CV sont **synthétiques** (inventés par nous, puis annotés par nous) : la mesure est un **plafond optimiste**. Des vrais CV (fautes, mises en page exotiques, abréviations) donneront moins. Aucune mesure sur de vrais CV n'a été faite.
- **11 CV lisibles** + 1 PDF image seule (refus attendu).
- Règle d'annotation : sont attendues toutes les compétences du dictionnaire **nommées dans les sections conservées** (hors loisirs/associatif/infos personnelles et hors intitulés de diplômes). Six compétences ont été **ajoutées aux annotations après la première exécution** (oublis évidents de l'annotateur : « tableaux de bord », « vente en magasin »…) ; les vrais manques du parseur n'ont, eux, pas été retirés.
- Le dictionnaire a été écrit par la même personne que les CV : les synonymes testés sont ceux que le dictionnaire connaît. C'est la limite principale.

## Résultats globaux

| Mesure | Résultat |
|---|---|
| **Rappel des compétences** | **97.2%** (104/107) — objectif de départ ≈ 80 % |
| **Précision des compétences** | **100.0%** (104/104) |
| Langues (langue **et** niveau exacts) | 27/27 |
| Certifications retrouvées | 6/6 |
| Compétences annotées **hors dictionnaire** (non comptées ci-dessus) | 5 |
| PDF image seule refusé | 1/1 |

## Par CV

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

## Compétences manquées (faux négatifs)

- cv01_finance_1col : Budget et prévisions
- cv05_supply_accents : Budget et prévisions
- cv08_rh_atypique : Formation professionnelle

## Faux positifs

- aucun

## Limites connues

- Un en-tête pleine largeur (bandeau) au-dessus de deux colonnes empêche la détection des colonnes : les lignes des deux colonnes se mélangent.
- Les termes ambigus (C, R, Go, ML, Communication, Audit, Budget…) ne comptent que dans une section « compétences » : on perd du rappel (ex. « budget » écrit dans une expérience) pour gagner en précision. C'est un choix assumé (ADR 0012).
- Les formes dérivées ne sont pas reconnues (« budgétaire » ≠ « budget », « plan de formation » ≠ « formation professionnelle ») : pas de lemmatisation, volontairement.
- Niveaux de langue : « courant » → C1, « bilingue » → C2… est une convention, pas une mesure ; l'étudiant corrige.
- Expériences/formations : heuristique sur les dates ; non mesurée ici (seulement le nombre de blocs dans les tests).
