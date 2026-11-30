# ADR 0011 — pdfplumber pour extraire le texte des CV (et non PyMuPDF)

- **Statut** : accepté (30 nov. 2026)
- **Date** : 30 nov. 2026
- **Contexte** : la partie 3 doit lire le texte d'un PDF **en mémoire**, avec un délai maximal. Deux bibliothèques Python courantes : pdfplumber et PyMuPDF. Le choix engage aussi la **licence** du code que nous déployons.
- **Options** :
  - **A. pdfplumber** (MIT, s'appuie sur pdfminer.six). + Licence permissive, pur Python, donne les mots avec leurs coordonnées (utile pour détecter les colonnes). − Plus lent (≈ 20 ms par CV de 1 page contre ≈ 3–7 ms).
  - **B. PyMuPDF** (double licence **AGPL-3.0** ou licence commerciale Artifex). + Très rapide, ordre de lecture natif. − L'AGPL impose, pour un service accessible par réseau, de publier le code source du service entier, ou d'acheter une licence commerciale. Risque juridique réel pour un portfolio qui pourrait devenir un produit.
  - **C. pypdfium2** (BSD/Apache, déjà installé car dépendance de pdfplumber). + Rapide. − API de bas niveau, pas de mots avec coordonnées sans code en plus.
- **Mesure** (4 CV synthétiques : une colonne, bandeau latéral, deux colonnes, accents ; PyMuPDF installé temporairement, **non ajouté au projet**) : **mêmes résultats** (rappel 10/11, 13/13, 13/13, 8/9 ; 0 faux positif) avec pdfplumber + notre détection de colonnes, PyMuPDF en texte brut et PyMuPDF en blocs triés. La qualité n'est donc **pas** un critère discriminant sur ce jeu (limite : CV synthétiques, voir `docs/evaluation-cv.md`). La vitesse non plus : l'extraction tourne dans un processus séparé (voir ADR 0013) et 20 ms sont négligeables devant le démarrage de ce processus.
- **Décision** : **pdfplumber**, pour la **licence** (MIT) et parce que la qualité est équivalente.
- **Licences des dépendances ajoutées** (relevées dans les métadonnées des paquets installés) :
  | Paquet | Rôle | Licence |
  |---|---|---|
  | pdfplumber 0.11 | extraction | MIT |
  | pdfminer.six | moteur de pdfplumber | MIT |
  | pypdfium2 | rendu/lecture bas niveau (dépendance de pdfplumber) | BSD-3-Clause ou Apache-2.0 |
  | Pillow | images (dépendance de pdfplumber) | MIT-CMU |
  | charset-normalizer | encodages (dépendance de pdfminer.six) | MIT |
  | fpdf2 (**dev uniquement**) | fabriquer les CV de test | LGPL-3.0 — non livré en production, pas de lien avec le code déployé |
- **Conséquences** : 5 dépendances d'exécution ajoutées (lockfile mis à jour). Nous écrivons nous-mêmes une détection simple de colonnes (`pdf_text._split_x`), avec ses limites (bandeau pleine largeur au-dessus de colonnes : non géré).
- **À vérifier** : refaire la comparaison sur de **vrais** CV (volontaires, avec consentement) avant de conclure sur la qualité ; relire les licences si une version majeure change.
