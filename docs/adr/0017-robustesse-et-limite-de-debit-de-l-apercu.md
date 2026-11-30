# ADR 0017 — Robustesse (ReDoS), délais, limite de débit de l'aperçu

- **Statut** : accepté (30 nov. 2026)
- **Contexte** : le texte du CV est une entrée non fiable ; des expressions régulières mal écrites peuvent prendre un temps quadratique ou exponentiel (ReDoS) et bloquer le serveur.
- **Ce qui a été trouvé** : un test de recherche (entrées de 20 000 caractères, 3 s maximum par motif) a montré que le motif d'e-mail (`[\w.%+\-]+@…`) et deux motifs d'URL étaient **quadratiques** (jusqu'à 2 s, et plus de 3 s sur une chaîne de mots-tirets). **Cause** : une répétition sans borne essayée à chaque position de départ. **Correctif** : toutes les répétitions sont bornées (local ≤ 64, étiquette ≤ 63, mot ≤ 40, chemin d'URL ≤ 300). Un premier essai de l'anonymiseur avait aussi dépassé 180 s ; **je n'ai pas pu en établir la cause** (non reproduit ensuite avec le même texte), donc je ne l'attribue pas à une regex précise.
- **Décisions** :
  1. **Plafond de longueur AVANT traitement** : `anonymization_max_chars` = 50 000 caractères (un CV de 4 Mo / 5 pages en donne bien moins) → 422 `anonymization_too_long`.
  2. **Délai maximal par requête** : `anonymization_timeout_s` = 5 s, vérifié entre les étapes (délai coopératif) + `asyncio.wait_for` côté route → 504. **Limite assumée** : une regex déjà lancée ne s'interrompt pas en Python ; c'est pourquoi les motifs sont bornés et le texte plafonné. Alternative non retenue : processus isolé par requête (comme pour le PDF) — coûteux (le modèle est chargé en mémoire).
  3. **Test d'entrées pathologiques** (15 cas : 40 000 caractères répétés, chaînes de mots, « www. » répété, URL très longue, 40 000 sauts de ligne, une ligne énorme…), chacun < 6 s.
  4. **Limite de débit** : 5 aperçus par minute et par utilisateur, **compteur en mémoire par processus**, appliquée côté serveur après l'authentification. **Acceptée tant que l'aperçu est désactivé.**
  5. **CONDITION D'ACTIVATION** : si l'API tourne sur **plusieurs instances** (ou redémarre souvent), la limite réelle est multipliée par le nombre d'instances → remplacer par un **compteur partagé** (base de données ou cache) **avant** d'activer l'aperçu en production.
  6. `Cache-Control: no-store` sur **toutes** les réponses de la route (erreurs comprises, via le middleware).
- **Conséquences** : tout nouveau motif doit être borné et ajouté au test pathologique.
