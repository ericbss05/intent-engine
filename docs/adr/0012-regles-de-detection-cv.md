# ADR 0012 — Détection des compétences par dictionnaire, termes ambigus et sections supprimées

- **Statut** : accepté (30 nov. 2026)
- **Contexte** : le parseur à règles est la **référence** que l'IA devra battre (parties 4–5) et le **mode de repli** (le mode sans IA doit toujours fonctionner). Il doit être simple à expliquer, reproductible et sans réseau.
- **Options** :
  - **A. Dictionnaire + synonymes + regex** (retenu). + Explicable (« SQL, trouvé via PostgreSQL »), testable, aucune donnée ne sort. − Ne connaît que ce qu'on y met ; pas de reformulation (« budgétaire » ≠ « budget »).
  - **B. Modèle d'extraction (NER/spaCy entraîné)**. + Généralise. − Il faut des données d'entraînement (ADR 0007 : pas de ML d'entraînement) et c'est moins explicable.
  - **C. Dictionnaire externe (ESCO, O*NET)**. + Très complet. − Lourd, licences à étudier, hors périmètre de cette partie.
- **Décision** : option A, avec ces règles :
  1. **Dictionnaire versionné** `data/skills_dictionary.json` (≈ 220 compétences, catégories, synonymes). Validé au démarrage par Pydantic ; un doublon de terme empêche le démarrage. Statut « brouillon » tant que l'utilisateur ne l'a pas relu.
  2. **Normalisation** : minuscules, sans accents, **en conservant la longueur** du texte, pour retrouver le terme tel qu'écrit dans le CV (affiché à l'étudiant, qui sait ainsi pourquoi une compétence est proposée).
  3. **Termes ambigus** (`ambiguous_terms`, **par terme** et non par entrée) : « C », « R », « Go », « ML », « TS », « UI », « UX », « Communication », « Audit », « Budget », « Qualité », « Retail », « Conseil » ne comptent **que dans une section « compétences »**, et les termes de 1–2 lettres exigent une majuscule initiale. On sacrifie du rappel pour la **précision** (un faux positif « R » ou « Go » discrédite le résultat).
  4. **Sections inutiles supprimées avant détection** : loisirs/centres d'intérêt, associatif/bénévolat, informations personnelles/contact/état civil, **et l'en-tête** (avant le premier titre : nom, email, téléphone). Raisons : minimisation (R2) et précision. Les **intitulés de diplômes** ne sont pas non plus une source de compétences (« Master Data Science » ≠ compétence).
  5. **Sans aucun titre reconnu** : on analyse tout le texte (avertissement `no_section_titles`), sans compter les termes ambigus.
  6. **Niveaux de langue** : CECRL (A1–C2) lu tel quel ; les mots sont convertis par **convention** (« courant » → C1, « bilingue » → C2, « professionnel » → B2, « scolaire » → A2, « langue maternelle » → natif). Ce n'est pas une mesure : l'étudiant corrige à l'écran de validation.
  7. **Expériences et formations** : blocs délimités par les périodes (« juin 2023 – août 2023 ») ; titre/entreprise = lignes voisines ; résumé tronqué à 300 caractères. En cas de doute, champ vide.
  8. `evidence` (docs/06) contient le **terme du dictionnaire trouvé**, pas un extrait de phrase : moins de texte du CV qui circule.
- **Conséquences** : rappel mesuré sur CV synthétiques (`docs/evaluation-cv.md`), à lire comme un plafond optimiste. Faux négatifs connus : formes dérivées, termes ambigus écrits hors section compétences.
- **À vérifier** : faux positifs sur de vrais CV ; dictionnaire à faire relire (statut → « validé » après relecture de l'utilisateur) ; catégories absentes (santé, art, etc.).
