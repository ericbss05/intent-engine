# Seuils de la porte P4 (anonymisation) et choix techniques — VALIDÉS le 30 nov. 2026

> **Statut : seuils validés par l'utilisateur le 30 nov. 2026, avant toute mesure** (les sections ci-dessous gardent leur rédaction de proposition ; le §8 consigne les décisions). Rien n'est mesuré à ce stade. Ce document est écrit **avant** toute mesure (règle CLAUDE.md §8 et `docs/07`). Les seuils sont aussi dans `data/eval/anonymization/thresholds.json`, lu par le script de mesure. Une fois validés, ils ne changent plus pour cette mesure.
> **Le mode IA reste désactivé** : le script affichera PASS/FAIL mais n'active rien. L'ouverture de la porte est une décision humaine, prise après lecture du rapport.

## 1. Ce qui est mesuré et comment

Un **élément** = une information personnelle annotée dans un CV synthétique (identités fictives Faker `fr_FR`). Il est **détecté** s'il n'apparaît plus dans le texte anonymisé. Un élément qui reste (même en partie) est une **fuite**.

| Type | Élément annoté | Détecté si… |
|---|---|---|
| Noms | nom complet (prénom + nom) | **aucun** de ses mots (≥ 3 lettres) ne subsiste |
| E-mails | adresse | la chaîne n'apparaît plus |
| Téléphones | numéro | les chiffres (sans séparateurs) n'apparaissent plus |
| URLs / profils | URL, profil LinkedIn/GitHub… | la chaîne n'apparaît plus |
| Adresses | adresse postale (rue + code postal + ville) | ni le nom de la rue ni le code postal ne subsistent |
| Dates de naissance, NIR, IBAN | valeur | mesurés mais **non bloquants** (trop peu d'éléments pour un pourcentage fiable) ; couverts par des tests unitaires |

- **Sur-masquage** = part des termes à conserver (compétences, outils, écoles, employeurs, villes des expériences), annotés par CV, qui disparaissent à tort.
- **Impact sur le parseur** = rappel et précision des compétences de la partie 3 (jeu de test gelé de 6 CV : 80,3 % / 94,6 %) calculés **avant** et **après** anonymisation du texte.
- Latence (p95 par CV), temps de démarrage, mémoire (RSS max).

## 2. Seuils proposés

| Mesure | Seuil de départ | Remarque |
|---|---|---|
| Rappel — noms | **≥ 95 %** | |
| Rappel — e-mails | **≥ 95 %** | voir recommandation ci-dessous |
| Rappel — téléphones | **≥ 95 %** | voir recommandation ci-dessous |
| Rappel — URLs et profils | **≥ 95 %** | |
| Rappel — adresses | **≥ 90 %** | plus difficile (multi-lignes, formats variés) |
| Sur-masquage | **≤ 2 %** des termes à conserver | au-delà, le LLM recevrait un texte appauvri |
| Perte sur le parseur | rappel **≤ 3 points** perdus, précision **≤ 3 points** perdus | référence : 80,3 % / 94,6 % |
| Latence | p95 **≤ 1,0 s** par CV (≤ 5 pages), modèle chargé | machine de dev ; à re-mesurer sur l'hébergeur |
| Démarrage | **≤ 10 s** | chargement du modèle, une seule fois |
| Mémoire | RSS max **≤ 800 Mo** | **à aligner sur la mémoire réelle du conteneur : non connue** (ADR 0008 : hébergeur non encore choisi définitivement) |

**Recommandation (à trancher) : exiger 0 fuite d'e-mail et de téléphone** sur le jeu de test, en plus du 95 %. Ces types se détectent par motif (pas par modèle statistique) : une fuite y signale un bug de règle, pas une limite du NER. Avec ~25 e-mails annotés, « 95 % » tolérerait encore 1 fuite sur 25, ce qui est trop pour une donnée aussi directement identifiante.

**Limite statistique** : le jeu de test gelé aura peu d'éléments (≈ 8 CV). Un pourcentage sur ~10 noms bouge de 10 points par erreur. Le rapport donnera donc les **nombres bruts** (ex. 9/10) et un intervalle de confiance, pas seulement un pourcentage. Réussir à 95 % sur 8 CV n'est **pas** une preuve de 95 % en conditions réelles.

**Ce que la porte ne couvre pas** (à écrire dans l'ADR) : la **réidentification indirecte** (école + dates + employeurs rares), les noms étrangers rares, les erreurs de NER sur de vrais CV. « Anonymisé » = risque réduit ; le texte reste une donnée personnelle et le RGPD continue de s'appliquer.

## 3. Choix du modèle spaCy (mesuré le 30 nov. 2026, version 3.8.0 des trois modèles)

| | `fr_core_news_sm` | **`fr_core_news_md`** | `fr_core_news_lg` |
|---|---|---|---|
| Taille sur disque | 27 Mo | **65 Mo** | 642 Mo |
| Archive à télécharger | 16 Mo | 46 Mo | 572 Mo |
| F-score NER publié par spaCy (WikiNER, **pas des CV**) | 0,814 | 0,832 | 0,842 |
| Mémoire max (import + chargement, mesurée) | ≈ 310 Mo | ≈ 490 Mo | ≈ 650 Mo |
| Chargement (import spaCy + Presidio + modèle, mesuré) | ≈ 3,6 s | ≈ 3,9 s | ≈ 4,2 s (hors Presidio) |
| Mini-test sur 4 textes (**4 exemples, pas une mesure**) | rate « NGUYEN Thi Mai » et « Kowalski Anna » | trouve les deux ; prend « DURAND » pour une organisation | comme sm sur « NGUYEN » |

- **Recommandation : `md`.** Le `lg` gagne 1 point de F-score publié mais coûte ≈ 580 Mo d'image en plus (inacceptable pour un conteneur serverless à démarrage à froid) et n'a pas mieux fait sur mes 4 exemples. Le `sm` est le **repli** si la mémoire du conteneur est trop juste.
- **Comparaison sm/md sur le jeu de réglage** lors de la première mesure (point d'arrêt b), **choix figé avant** de toucher au jeu de test.
- **Observation utile** : le NER fait des spans qui traversent les retours à la ligne (« Jean-Baptiste de la Fontaine\nÉtudiant ») et rate les noms en MAJUSCULES. Le module devra donc analyser **ligne par ligne** et ajouter des règles (en-tête, MAJUSCULES + Prénom, reprise des noms déjà trouvés ailleurs dans le texte). Ces règles sont l'enjeu de la partie réglage.

## 4. Dépendances proposées (aucune n'est ajoutée au projet tant que tu n'as pas validé)

| Paquet | Version | Rôle | Licence (relevée dans les métadonnées installées) |
|---|---|---|---|
| presidio-analyzer | 2.2.366 | moteur de reconnaissance (registre de détecteurs) | MIT |
| spacy | 3.8.18 | NER | MIT |
| fr_core_news_md | 3.8.0 | modèle français | **LGPL-LR** (modèle) ; données d'entraînement : UD French Sequoia (LGPL-LR), WikiNER (**CC BY 4.0, attribution requise**), vecteurs fastText (CC0) |
| thinc, numpy, phonenumbers, regex, pydantic… | (transitives) | dépendances | MIT / BSD / Apache-2.0 (phonenumbers : Apache-2.0) |
| faker (dev) | dernière stable | fausses identités `fr_FR` pour la mesure | MIT/BSD (à confirmer à l'installation) |

- **Pas de `presidio-anonymizer`** : on remplace nous-mêmes les spans par des étiquettes (quelques lignes) ; une dépendance de moins et **aucune table de correspondance** conservée.
- **Version du modèle épinglée** par URL de la release GitHub `explosion/spacy-models` dans `pyproject.toml` (le modèle n'est pas sur PyPI) ; `uv.lock` enregistre son empreinte SHA-256. **Risque** : dépendance à GitHub au moment du build ; mitigation possible : miroir de l'archive.
- **Licence LGPL-LR** : c'est la licence des modèles linguistiques d'Explosion, utilisée ici comme **ressource non modifiée** ; je ne suis pas juriste : à faire relire si le projet devient un produit. Mention des crédits (WikiNER CC BY) à ajouter dans la documentation.
- **Problème trouvé : réseau au démarrage.** Presidio charge par défaut un détecteur d'URL qui utilise `tldextract`, lequel tente de **télécharger la liste publique des suffixes de domaine** au démarrage (observé dans le conteneur). Cela viole « aucun accès réseau à l'exécution ». **Parade prévue** : ne charger que **nos** détecteurs (e-mails, téléphones, URLs, adresses, NIR, IBAN, dates de naissance en règles ; PER du NER), et ajouter un **test sans réseau** (conteneur avec `--network none` en vérification manuelle ; test unitaire qui interdit toute ouverture de connexion).

## 5. Poids de l'image Docker (mesuré)

| | Taille de l'image | Environnement Python (`.venv`) |
|---|---|---|
| Actuelle (partie 3) | 651 Mo | 152 Mo |
| + Presidio + spaCy + **sm** | 1,53 Go | 504 Mo |
| + Presidio + spaCy + **md** | 1,67 Go | 541 Mo |

- Le `.venv` grossit de **≈ +390 Mo avec md** (spaCy 134 Mo, phonenumbers 46 Mo, numpy ≈ 67 Mo, thinc 18 Mo, modèle 65 Mo…).
- **Attention** : l'image mesurée ici grossit de ≈ **+1,0 Go** car mon Dockerfile d'essai (ajouté **par-dessus** l'image existante) duplique des couches (installation de `uv`, compilation des `.pyc`). Ce n'est **pas représentatif** : un build propre via `uv.lock` devrait se rapprocher de **+400 à 500 Mo**. **À re-mesurer** avec le vrai Dockerfile après ton accord ; je ne présente pas le chiffre de 1,0 Go comme le coût réel.
- **Démarrage à froid** (serverless à mise à l'échelle zéro) : ≈ +4 s pour charger le modèle. Le modèle est chargé **une fois au démarrage** (pas par requête). Si la latence de démarrage devient gênante : instance toujours active, ou chargement paresseux au premier appel d'aperçu (l'aperçu étant derrière un drapeau désactivé, le coût n'existe que si on l'active).
- **Idée pour limiter le coût tant que l'IA est désactivée** : ne charger le modèle que si `ANONYMIZER_ENABLED` est vrai. Les coûts d'image (taille) restent.

## 6. Périmètre des types d'adresses (à valider)

- **Masquées** : adresse postale française (numéro + type de voie + nom, ex. « 12 rue des Lilas », « 3 bis avenue de la République »), **code postal + ville** (« 75011 Paris »), boîtes postales (« BP 123 », « CS 12345 »), adresse **coupée sur plusieurs lignes**.
- **Non masquées** : une **ville seule** dans une expérience ou une formation (« Master à Lyon », « stage à Nantes ») : utile pour le classement par zone et peu identifiante. **À valider** : si tu préfères masquer aussi la ville de résidence en en-tête (« Paris 11e »), dis-le : c'est une règle de plus et un risque de sur-masquage.
- **Adresses étrangères** : traitées au mieux, **non bloquantes** pour la porte.

## 7. Autres décisions à valider

1. **Modèle `md`** (repli `sm`), `lg` écarté : OK ?
2. **Faker en dépendance de dev** : OK ? (les identités du jeu de mesure sont générées avec une graine fixe puis **commitées** : la mesure ne dépend pas de la version de Faker.)
3. **Seuils** du §2, dont le **0 fuite e-mail/téléphone** (recommandé) et la mémoire (800 Mo, à aligner sur l'hébergeur).
4. **Ville seule non masquée** (§6).
5. **Limitation de débit par utilisateur de l'aperçu** : en mémoire, par processus (5 requêtes/minute, configurable). Elle ne protège pas bien si l'API tourne sur plusieurs instances ; acceptable tant que l'aperçu est désactivé par défaut.
6. **Correctif hors périmètre déjà fait** : le `Dockerfile` de la partie 3 ne copiait pas `data/skills_dictionary.json` : l'image **plantait au démarrage** (le job CI `docker` ne fait que construire l'image). Corrigé en une ligne, plus un démarrage à blanc ajouté au job CI. À mentionner dans la PR.

## 8. Décisions de l'utilisateur (30 nov. 2026) et ajouts

1. **Modèle `md`**, repli `sm`, `lg` écarté. **Règle ajoutée** : « NOM Prénom » en majuscules (`DURAND Camille`), que `md` prend pour une organisation.
2. **`faker` en dépendance de dev**, graine fixe, **identités commitées** (la mesure ne dépend pas de la version de Faker).
3. **Seuils du §2 validés, dont 0 fuite d'e-mail et de téléphone.** Mesures ajoutées :
   - **Taux de CV dont l'identité DU CANDIDAT (nom, e-mail, téléphone) fuit au moins une fois** ; **cible : 0 sur le jeu de test gelé**. C'est la mesure la plus parlante : un seul morceau d'identité qui reste suffit à identifier la personne.
   - **Intervalles de confiance de Wilson (95 %)** donnés en plus des nombres bruts, pour chaque rappel.
   - **PASS sur CV fictifs = condition nécessaire, pas suffisante.** Les identités Faker sont plus « propres » que de vrais CV (fautes, abréviations, mises en page exotiques). **Avant toute activation pour de vrais utilisateurs : contrôle manuel sur 3 à 5 vrais CV de volontaires** (consentement explicite), **en local, jamais dans Git**, en relisant le texte anonymisé à la main.
   - **Mémoire cible : 800 Mo**, à aligner sur la mémoire réelle de l'hébergeur final (non connue aujourd'hui).
4. **Ville de résidence masquée dans le bloc de contact de l'en-tête** ; les villes ailleurs (expériences, formations) restent. Heuristique et **limites** :
   - Le « bloc de contact » = les lignes situées **avant le premier titre de rubrique** et contenant un e-mail, un téléphone, un code postal ou un motif d'adresse, plus les lignes de **la même zone** qui ne sont qu'une ville (éventuellement suivie d'un arrondissement : « Paris 11e », « Lyon 3 »).
   - **Limites** : une ville écrite seule sur une ligne d'en-tête sans autre coordonnée voisine peut être **manquée** ; une ville d'un titre de poste dans l'en-tête (« Étudiant à Lyon ») peut être **masquée à tort** ou **gardée à tort** ; en mise en page à colonnes, l'ordre de lecture peut éloigner la ville du reste du bloc ; les noms de villes rares ou composés dépendent de la liste/règle utilisée. La mesure rapporte ces cas (adresses et sur-masquage).
5. **Limite de débit en mémoire acceptée tant que l'aperçu est désactivé.** **Condition d'activation** (à reprendre dans le rapport) : si l'API tourne sur **plusieurs instances**, remplacer le compteur par un **compteur partagé** (base de données ou cache) avant d'activer l'aperçu.
6. **Presidio : on ne charge que nos détecteurs** (aucun détecteur prédéfini, donc pas de `tldextract`). **Test qui interdit toute connexion réseau pendant le démarrage ET le traitement.**
7. **Attributions** : fichier `THIRD_PARTY_NOTICES.md` à la racine (Presidio et spaCy MIT, modèle `fr_core_news_md` LGPL-LR, WikiNER CC BY 4.0, etc.).
