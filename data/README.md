# data/

- `skills_dictionary.json` : dictionnaire de compétences (~200 termes + synonymes). Créé et enrichi en **partie 3**. Format suggéré : `{"python": {"label": "Python", "synonyms": ["python3", "py"], "category": "programming"}}`.
- `naf_mapping.json` : correspondance **secteur affiché → codes NAF**, relue à la main (**partie 2**).
- `eval/cv/tuning/` (jeu de réglage) et `eval/cv/test/` (jeu **gelé**, empreintes dans `FROZEN.sha256` : ne pas modifier) : CV de test **synthétiques** (spécifications JSON ; les PDF sont fabriqués en mémoire par les tests).
- `eval/` : jeux d'évaluation **synthétiques** (CV de test, entreprises annotées). Voir `docs/07-evaluation.md`.

**Interdit ici** : vrais CV, vraies données personnelles, dumps de base.
