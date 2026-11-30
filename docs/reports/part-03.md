# Rapport — Partie 3 : Extraction du CV + parseur à règles

> Branche `part-03-cv-parser-rules`, **créée depuis `part-02b-design-system`** (non fusionnée dans `main`) : la PR sera ouverte avec pour base `part-02b-design-system`, comme convenu. **PR non ouverte** : arrêt au point (c).

## Résumé
Le service lit un CV PDF **en mémoire** (jamais sur disque, jamais en base, jamais dans les logs), propose un profil (compétences, langues, certifications, formation, expériences en résumé), l'étudiant corrige tout à l'écran, et seul le **profil validé** est enregistré (versionné, 3 versions max). Aucun appel IA ni API externe. **Rappel mesuré sur le jeu de test gelé : 80,3 % (53/66) ; précision : 94,6 % (53/56)** — sur des CV **synthétiques** (voir « Limites »). Lint, types (mypy strict), pytest et vitest verts en local ; `next build` OK. **Pas encore testé à la main dans un navigateur avec Clerk** (voir « Comment tester »).

## Ce qui est fait
- **Backend** (`apps/api`) : interface `CvParser` + `RulesCvParser` (`app/adapters/cv/` : extraction pdfplumber dans un processus isolé avec délai, détection des sections, dictionnaire, langues, certifications, dates, expériences/formations) ; modèles Pydantic (`domain/cv.py`) ; routes `POST /cv/parse` (ne stocke rien), `POST /cv/profile`, `GET /cv/profile` ; table `cv_profiles` (migration `0003`) ; `require_onboarded`.
- **Données** : `data/skills_dictionary.json` (222 compétences, **statut « brouillon »**, à relire par toi), 18 CV de test synthétiques annotés dans `data/eval/cv/{tuning,test}/` (JSON seulement ; les PDF sont fabriqués en mémoire par `tests/cv_factory.py`).
- **Front** (`apps/web`) : page `/cv` (upload → écran de validation → enregistrement), `lib/cv-api.ts`, `lib/cv-schema.ts` (Zod), lien « Mon CV », route protégée.
- **Mesure** : `scripts/eval_cv.py` → `docs/evaluation-cv.md` (rappel **et** précision, jeux séparés, empreintes du jeu gelé vérifiées).
- **ADR** : 0011 (pdfplumber vs PyMuPDF, licences), 0012 (règles de détection), 0013 (corps brut + processus isolé), 0014 (profil versionné, compétences avec id).

## Décisions et pourquoi
| Décision | Alternatives | Raison |
|---|---|---|
| pdfplumber (MIT) | PyMuPDF (AGPL), pypdfium2 | Même qualité mesurée sur 4 CV ; la licence AGPL est un risque pour un service déployé (ADR 0011) |
| PDF en **corps brut** `application/pdf` | multipart | Starlette écrit les gros multipart dans un fichier temporaire : contraire à R1 (ADR 0013). Le front appelle l'API **directement** (`NEXT_PUBLIC_API_BASE_URL`), pas via Vercel : la limite de requête de Vercel ne s'applique donc pas ; elle s'appliquerait si on passait par une route Next.js |
| Analyse dans un **processus séparé** tué après 15 s | thread + timeout | Un thread ne peut pas être arrêté (ADR 0013) |
| Termes ambigus comptés **seulement dans la section compétences** | tout compter | Précision > rappel (ADR 0012) |
| Compétences `{id, label}` + `dictionary_version` | libellés seuls | Lien stable pour le scoring (ADR 0014) |
| `evidence` = **terme trouvé**, pas un extrait de phrase | extrait (docs/06) | Écran « SQL, trouvé via PostgreSQL » ; moins de texte du CV qui circule. Écart assumé avec `docs/06` (à mettre à jour) |
| Formation : année seule acceptée ; expérience : `AAAA-MM` strict | tout en `AAAA-MM` | Les CV n'indiquent souvent que l'année des études ; on n'invente pas de mois |

## Mesures (à lire avec prudence)
| Jeu | Rappel | Précision | Remarque |
|---|---|---|---|
| **Test (gelé, 6 CV, mesuré une fois)** | **80,3 %** (53/66) | **94,6 %** (53/56) | seule mesure qui compte |
| Réglage (11 CV) | 97,2 % (104/107) | 100 % | flatteur : les règles y ont été ajustées |

- **Les CV sont synthétiques** (écrits et annotés par Claude Code avec le même dictionnaire) : plafond **optimiste**, à re-mesurer sur de vrais CV de volontaires. Ne pas présenter ces chiffres comme une performance réelle.
- **Gel des annotations** : les 6 annotations du jeu de test ont été écrites et **commitées (commit `25c8370`) avant toute exécution du parseur dessus**, avec empreintes SHA-256 (`FROZEN.sha256`) vérifiées par le script et par un test. Mesure faite **une fois** ; aucune règle modifiée après.
- **6 compétences ajoutées aux annotations du jeu de réglage après la première exécution** (listées dans `docs/evaluation-cv.md`) : cv01 tableaux de bord ; cv02 marketing digital ; cv03 tableaux de bord et Google Analytics ; cv04 vente B2C ; cv09 rédaction. Deux règles ont aussi été ajustées sur ce jeu (pas de compétences dans les intitulés de diplômes ; pas d'outils pris pour des certifications).
- **Manques réels (jeu de test)** : formes dérivées (« newsletters » ≠ « newsletter », « tests A/B » ≠ « A/B testing », « approvisionnement » ≠ « achats »), termes ambigus hors section compétences (« Conseil », « budget »), « plan de formation ». **Manques déjà connus (jeu de réglage)** : « budget » hors section compétences, « plan de formation ».
- **Observations sur le jeu gelé** : (1) t03 attend « E-commerce », terme qui n'apparaît que dans un intitulé de diplôme, que notre règle exclut : l'annotation est incohérente avec la règle ; **non corrigée** (jeu gelé). (2) Les 3 faux positifs viennent de synonymes larges, pas d'un bug : « Tableaux de bord » (t01) ← « reporting » (l'annotateur l'avait oublié, comme dans le jeu de réglage), « Supply chain » (t04) ← « logistique » (« Employé logistique »), « Rédaction » (t04) ← « Rédaction d'appels d'offres ». Ils illustrent la limite de regrouper des synonymes.

## Comment tester à la main
1. `docker run -d -e POSTGRES_PASSWORD=postgres -e POSTGRES_DB=stagefinder_test -p 5433:5432 postgres:16-alpine` ; `cd apps/api && uv run pytest`.
2. `cd apps/web && pnpm lint && pnpm typecheck && pnpm test && pnpm build`.
3. Mesure : `uv run --project apps/api python scripts/eval_cv.py` (réécrit `docs/evaluation-cv.md`).
4. À la main (nécessite les clés Clerk/Neon de la partie 1) : se connecter, terminer l'inscription (18 ans, notice, questionnaire), ouvrir **Mon CV**, déposer un PDF, corriger, enregistrer, recharger la page (le profil réapparaît). Tester : un `.docx` renommé en `.pdf` (refusé), un PDF scanné (message clair), un PDF > 4 Mo.
5. Vérifier qu'aucun fichier n'apparaît dans `/tmp` pendant l'analyse.

## Tests automatiques
- API : parseur (non-régression sur 11 CV, accents œ/€, sections supprimées, termes ambigus, dates, scan refusé, timeout, trop de pages, PDF abîmé sans fuite) ; **non-stockage** (mots-témoins absents de toutes les tables, du disque `/tmp` `/var/tmp` + dossier courant, des logs et de la sortie standard — **test vérifié en y injectant une fuite : il échoue**) ; profils (versions, purge à 3, isolation, concurrence à 3 threads, conflit forcé → 409, `id` contrôlés, ~40 cas de bornes/formats, champs identifiants refusés) ; onboarding (privacy notice + questionnaire, IA non requise) ; export et cascade étendus ; jeu gelé (empreintes + planchers de non-régression).
- Front : schéma Zod, API (corps brut, forme invalide, fichier refusé), parcours complet (upload → corriger → enregistrer, PDF scanné, non-PDF, validation bloquante, profil existant, onboarding requis).
- Résultats locaux : voir ci-dessous (CI non encore exécutée : pas de PR).

## Règles RGPD / sécurité touchées
- **R1** CV jamais stocké ni loggé : corps brut, tube mémoire, test de non-stockage (+ mutation). Limite : le *swap* de l'OS n'est pas maîtrisable.
- **R2** schéma sans champ identifiant : liste blanche de colonnes + `extra="forbid"` + sections personnelles et en-tête supprimés avant détection.
- **R3** isolation : service filtré par `user_id`, tests d'isolation ; **R4** suppression en cascade et export JSON étendus.
- **R5** logs : seulement `cv_parsed` / `cv_parse_failed_<code>` + durée (liste blanche) ; aucune exception ne porte de texte du CV.
- **R8** aucune décision automatisée : l'étudiant valide tout. **R9** aucun LLM ici.
- **§7** upload : ≤ 4 Mo (en-tête et comptage réel), type MIME **et** signature `%PDF-`, ≤ 5 pages, délai 15 s, concurrence bornée (429), paramètres dans `Settings`. Pas de limite de débit par utilisateur (partie quotas).

## Limites connues et risques
- Mesure sur CV synthétiques uniquement ; **dictionnaire en brouillon** (à relire) ; formes dérivées non reconnues ; bandeau pleine largeur au-dessus de colonnes non géré ; niveaux de langue = convention ; heuristique d'expériences non mesurée (seulement le nombre de blocs).
- Un PDF légitime mais très long ou protégé par mot de passe est refusé (`cv_unreadable`).
- Le dictionnaire de 222 termes contient des synonymes volontairement larges (« sql » regroupe PostgreSQL, MySQL…).
- Non testé dans un navigateur réel avec Clerk (mes tests front moquent Clerk et `fetch`).
- La purge à 90 jours des anciennes versions est reportée à la partie 14.

## Idées hors périmètre (non faites)
Lemmatisation légère (pluriels, formes dérivées) ; détection des colonnes avec bandeau ; mesure sur vrais CV de volontaires ; limite de débit par utilisateur ; mise à jour de `docs/06` (`evidence`, compétences `{id,label}`).

## À savoir expliquer en entretien
1. **Pourquoi pas de stockage du CV** : minimisation RGPD ; seul le profil validé est gardé ; comment on le *prouve* (test avec mots-témoins + mutation volontaire).
2. **Corps brut plutôt que multipart** : le framework écrit les gros envois sur disque ; compromis = pas de formulaire classique.
3. **Processus séparé pour le délai** : un thread ne se tue pas ; coût = démarrage du processus.
4. **pdfplumber vs PyMuPDF** : qualité identique mesurée, mais licence AGPL → pdfplumber (MIT).
5. **Précision vs rappel** (termes ambigus) : choix assumé, mesuré par deux métriques.
6. **Honnêteté de la mesure** : CV synthétiques = plafond ; jeu de réglage séparé d'un jeu de test gelé (empreintes) ; ce qui a été modifié après coup est listé.
7. **Concurrence** : `UNIQUE (user_id, version)` + rejeu + 409, une transaction.
8. **`id` du dictionnaire dans le profil** : le scoring comparera des identifiants stables ; le serveur, pas le client, décide du lien.

## Questions pour l'utilisateur / validation attendue
- **Relire `data/skills_dictionary.json`** (222 termes) ; je passerai le statut à « validé » et incrémenterai la version après ta relecture.
- Valider le résumé des mesures et des limites (point d'arrêt c) avant l'ouverture de la PR.
- Décider si l'annotation incohérente de t03 (« E-commerce ») doit rester telle quelle (jeu gelé) ou être corrigée dans un **nouveau** jeu.
