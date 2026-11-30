# Attributions des composants tiers

Ce fichier liste les composants dont les licences demandent une mention, ou qu'il est utile de
connaître. Licences relevées dans les métadonnées des paquets installés (30 nov. 2026) ;
**à re-vérifier à chaque mise à jour de version**. Ce n'est pas un avis juridique.

| Composant | Version | Licence | Usage |
|---|---|---|---|
| Presidio (`presidio-analyzer`) | 2.2.366 | MIT, © Microsoft | reconnaisseurs à motifs (e-mail, téléphone…) de l'anonymiseur |
| spaCy | 3.8.18 | MIT, © Explosion | chargement du modèle de langue et détection des noms (NER) |
| Modèle `fr_core_news_md` | 3.8.0 | **LGPL-LR** (Lesser General Public License for Linguistic Resources) | détection de noms de personnes en français |
| WikiNER (données d'entraînement du modèle) | — | **CC BY 4.0** | **attribution requise** : le modèle a été entraîné en partie sur WikiNER (Nothman et al., 2013, *Learning multilingual named entity recognition from Wikipedia*, Artificial Intelligence 194) |
| UD French Sequoia v2.8 (données du modèle) | — | LGPL-LR | idem |
| spaCy lookups data, Explosion fastText Vectors | — | MIT, CC0 | idem |
| Faker (dépendance de **développement** uniquement) | 40.63.0 | MIT | génération des CV et identités FICTIFS de la mesure |
| pdfplumber | voir `uv.lock` | MIT | extraction du texte des PDF (partie 3) |

## Notes
- **LGPL-LR** : la licence du modèle autorise l'usage dans un service ; elle impose de conserver la
  mention de licence et de permettre le remplacement du modèle. Ici le modèle est un paquet
  distinct, installé tel quel, remplaçable par la variable `ANONYMIZATION_MODEL`.
- **CC BY 4.0** : la mention ci-dessus (auteur, titre, licence) est la forme de l'attribution.
- Les identités des jeux de mesure sont **inventées** (Faker, graine fixe) ; aucune donnée réelle.
- `presidio-anonymizer` n'est PAS utilisé (voir ADR 0015).
