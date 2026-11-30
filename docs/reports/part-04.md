# Rapport — Partie 4 : anonymisation (module + aperçu + mesure)

## Résumé
Un module d'anonymisation **local** (motifs Presidio + NER spaCy `fr_core_news_md` + règles d'en-tête), un endpoint `POST /cv/anonymize-preview` et un composant « Voici ce qui serait envoyé », **tous deux désactivés par défaut**. Aucun appel LLM, aucun réseau à l'exécution. Mesure sur 20 CV synthétiques : tous les seuils validés sont atteints sur le jeu de test gelé (**0/8 CV dont l'identité du candidat fuit**), **mais** c'est un plafond optimiste (n = 8, CV fictifs). **Rien n'est activé : décision humaine.** Détails : `docs/evaluation-anonymisation.md`.

## Ce qui est fait
- `app/interfaces/anonymizer.py` (`Anonymizer`, `AnonymizedText{text, counts}`, `AnonymizationError(code)`), `app/adapters/anonymizer/{patterns,allowlist,presidio_anonymizer}.py`, `app/core/rate_limit.py`, route dans `app/routers/cv.py`, réglages `anonymization_*` dans `config.py`, `RulesCvParser.extract_text` (retouche minimale de la partie 3 : exposer le texte extrait).
- Front : `anonymization-preview.tsx`, `cv-api.ts` (`previewAnonymization`), flag de build `NEXT_PUBLIC_ANONYMIZATION_PREVIEW` (défaut : absent = caché). Texte seulement dans l'état React (test : ni localStorage, ni sessionStorage, ni URL).
- Jeux : `data/eval/anonymization/{test (gelé),tuning}/`, générateur `scripts/make_anonymisation_set.py`, mesure `scripts/eval_anonymisation.py`.
- Docs : `docs/seuils-anonymisation.md`, `docs/evaluation-anonymisation.md`, ADR 0015–0017, `THIRD_PARTY_NOTICES.md`.
- **Correctif de la partie 3** (poussé sur la PR 3) : le `Dockerfile` ne copiait pas `skills_dictionary.json` (image qui plantait) ; la CI démarre maintenant l'application à blanc.

## Décisions et pourquoi
| Décision | Alternatives | Raison |
|---|---|---|
| Presidio pour les motifs seulement, pas `presidio-anonymizer` | tout Presidio | pas de réseau (`tldextract`), pas de table de correspondance (ADR 0015) |
| Modèle `md` (sm en repli) | sm, lg | lg +580 Mo ; sm et md se valent sur nos CV (ADR 0015) |
| Règle « employeur » hors en-tête, mots-indices en exception | tout masquer | sur-masquage 4,7 % → 0 % sur le réglage ; coût : tiers sans mot-indice non masqué (ADR 0016) |
| Regex bornées + plafond 50 000 caractères + délai 5 s | processus isolé | simple ; limite assumée (ADR 0017) |
| Limite de débit en mémoire | compteur partagé | acceptable tant que désactivé (ADR 0017) |
| Fonction désactivée, modèle non chargé si le flag est faux | toujours chargé | −420 Mo et −2,5 s au démarrage tant que non activé |

## Comment tester à la main
1. `cd apps/api && uv run python ../../scripts/eval_anonymisation.py --subset tuning --details`.
2. Lancer l'API avec `ANONYMIZATION_PREVIEW_ENABLED=true` et le front avec `NEXT_PUBLIC_ANONYMIZATION_PREVIEW=true` (je n'ai pas touché aux fichiers `.env*`, y compris `.env.example` : à ajouter par toi), ouvrir `/cv`, déposer **un CV de test** (jamais un vrai CV partagé) et relire le texte masqué.
3. Sans le flag : `POST /cv/anonymize-preview` répond 404 `feature_disabled`.

## Tests automatiques
Backend : 291 passés, 1 ignoré (dont 52 pour l'anonymiseur et 8 pour l'endpoint) ; ruff + mypy strict verts. Front : 59 passés, lint (0 erreur), typecheck, build verts. Couvre : cas difficiles (Jean-Baptiste de la Fontaine, Nguyen, « NOM Prénom », nom dans un e-mail/URL, adresse sur deux lignes, en-tête seul), propagation du nom, règle employeur et mots-indices, entrées pathologiques (15 cas), plafond et délai, **réseau interdit (démarrage ET traitement)**, **fuite injectée** (la mutation « message d'origine dans l'erreur » fait échouer le test ; le détecteur est lui-même testé), aucun log de donnée personnelle, SHA-256 du jeu gelé, non-stockage, no-store (erreurs comprises), limite de débit par utilisateur. CI de la partie 4 : à surveiller après ouverture de la PR.

## Règles RGPD / sécurité touchées
R1 (rien stocké : test base + logs), R5 (logs sans donnée personnelle), R9 (jamais de CV brut vers un LLM : aucun LLM ici ; consentement séparé inchangé), §7 (borne de taille, quotas serveur, entrée non fiable). **Rappel : « anonymisé » = risque réduit, le RGPD s'applique** (ADR 0016).

## Limites connues et risques
- **Jeux synthétiques, n = 8** : intervalles de confiance larges ; le contrôle sur 3–5 vrais CV de volontaires reste à faire.
- Tiers sans mot-indice dans les lignes d'expérience, noms rares/étrangers, villes rares : voir ADR 0016.
- **Image Docker** : 1,65 Go au premier build, dont 452 Mo de cache de téléchargement de `uv` resté dans la couche (aucune dépendance GPU : pas de torch, nvidia, cuda ni triton). Corrigé par `UV_NO_CACHE=1` : **1,02 Go** (contre 651 Mo avant la partie 4 ; `.venv` 541 Mo dont spaCy 134, modèle 63, phonenumbers 46, numpy 67). Démarrage avec modèle : 3,3–4,4 s sur 10 lancements locaux, 3,8–4,4 s dans Docker.
- Mémoire ≈ 417 Mo (seuil 800 Mo, à aligner sur l'hébergeur final, inconnu).
- Le délai est coopératif (une regex lancée ne s'interrompt pas).
- La comparaison sm/md n'a pas été refaite après la modification des règles.
- **Condition d'activation de l'aperçu** : compteur de débit **partagé** si plusieurs instances (ADR 0017) ; contrôle manuel sur vrais CV ; décision humaine sur le flag.
- Un premier lancement de l'anonymiseur a dépassé 180 s sans que j'en trouve la cause (non reproduit) ; la recherche de ReDoS a corrigé de vrais défauts (e-mail, URL) mais je ne prétends pas que c'était la cause.
- Licences relevées dans les métadonnées, pas relues par un juriste.

## Idées hors périmètre (non faites)
Conserver les titres de section dans `Section` pour reconstruire un texte filtré ; liste de villes pour masquer les villes rares ; compteur de débit partagé ; test sur vrais CV de volontaires ; réduction de la taille d'image.

## À savoir expliquer en entretien
1. Pourquoi masquer avant un LLM, et pourquoi « anonymisé » ≠ hors RGPD (réidentification indirecte).
2. Motifs (regex) pour ce qui a un format (e-mail, téléphone), NER pour les noms, règles de forme pour l'en-tête : forces et limites de chacun.
3. Pourquoi aucune table de correspondance et aucun accès réseau (et le piège `tldextract`).
4. ReDoS : une répétition sans borne devient quadratique ; comment on l'a cherché et borné.
5. Protocole de mesure : seuils avant mesure, jeu gelé avec SHA-256, réglage séparé, une seule mesure finale, intervalles de Wilson.
6. Pourquoi PASS sur CV fictifs ne suffit pas.
7. Le compromis de la règle « employeur » (sur-masquage vs fuite de tiers).
8. Échec fermé et fonction désactivée par défaut.

## Validation attendue
Relire les seuils/limites, décider du contrôle sur vrais CV et de l'activation (jamais automatique) ; ouvrir la PR : je m'arrête avant (point c).
