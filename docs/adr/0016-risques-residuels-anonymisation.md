# ADR 0016 — Risques résiduels de l'anonymisation

- **Statut** : accepté (30 nov. 2026)
- **Principe** : « anonymisé » signifie ici **risque réduit**, pas disparu. Un texte masqué reste une **donnée personnelle au sens du RGPD** tant qu'une personne peut être ré-identifiée (considérant 26) : toutes les règles RGPD du projet continuent de s'appliquer (consentement séparé, fournisseur UE, rétention zéro, mode sans IA).
- **Risques connus** :
  1. **Ré-identification indirecte** : école + dates + employeurs + ville d'une expérience forment une combinaison souvent unique, même sans nom. Non traitée par le module (masquer ces champs détruirait l'utilité du CV). Réduit seulement par la minimisation (partie 5 : profil structuré plutôt que texte).
  2. **Noms de tiers dans les lignes d'expérience** : règle « employeur » (ADR 0015 §5) → un collègue ou tuteur écrit après « - », « | », « chez » **sans mot-indice** n'est pas masqué.
  3. **Noms étrangers ou rares** : le NER (entraîné sur Wikipédia en français) rate plus souvent les noms non européens ou à écriture inhabituelle. L'en-tête est mieux protégé (règles de forme), le corps du texte moins.
  4. **Erreurs du NER** dans les deux sens : un nom manqué (fuite) ou un terme masqué à tort (perte d'information pour l'IA). Les marques à nom propre sont typiquement prises pour des personnes.
  5. **Villes rares** : seule la ville de l'en-tête est masquée, et seulement si elle est seule sur sa ligne ; une ville dans une phrase d'en-tête (« Étudiant à Lyon ») ou mise en page à colonnes peut être manquée.
  6. **Formats exotiques** : PDF dont l'ordre de lecture est brouillé (colonnes), URL coupée sur deux lignes par la mise en page (un fragment peut rester), faute de frappe dans un e-mail.
  7. **Texte déjà masqué mal formé par l'étudiant** : on ne vérifie pas le contenu des champs libres du profil validé.
- **Mesures de compensation** : aperçu « Voici ce qui serait envoyé » pour que l'étudiant relise ; aucune activation sans décision humaine ; **contrôle manuel sur 3 à 5 vrais CV de volontaires** (en local, jamais dans Git) avant d'ouvrir à de vrais utilisateurs ; la mesure sur CV fictifs est un plafond optimiste.
- **Ce que cette partie ne démontre pas** : le comportement sur de vrais CV (fautes, mises en page variées, noms variés). PASS sur CV fictifs = **nécessaire, pas suffisant**.
