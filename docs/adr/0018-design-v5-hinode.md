# ADR 0018 — Design v5 « Hinode » : orange, polices, composants, soleil

- **Statut** : accepté (30 nov. 2026)
- **Contexte** : l'interface suivait la charte v3 (blanc, Inter, rayon de 8 px, aucune ombre). Le design v5 (pack dans `docs/design/v5/`) change la présentation : fond blanc cassé, tuiles pêche, titres qui alternent serif fin et sans, soleil animé. La logique (routes, appels API, Clerk, validations Zod) ne change pas.

## Décisions et options écartées

1. **Orange : un accent, jamais une surface de texte blanc.**
   Le blanc sur `--orange-500` ne fait que 2,85:1 (même en grand). Règles : texte sur surface orange = encre (6,0:1) ; petit texte orange = `--orange-text` (5,0:1 sur la tuile) ; `--orange-600` (3,6:1) réservé aux titres de 24 px et plus.
   *Écarté* : assombrir `--orange-500` pour permettre le blanc → l'orange perdrait son éclat et le soleil ne correspondrait plus aux références. *Garde-fou* : `tests/contrast.test.ts` lit `tokens.css`, calcule 28 paires (≥ 4,5:1 ou ≥ 3:1) et vérifie que le blanc sur orange reste interdit.

2. **Polices : Cormorant auto-hébergée + pile système.**
   Cormorant (graisses 300 à 600) via `next/font/google` : téléchargée au build, servie depuis notre domaine, aucune requête vers Google au runtime (RGPD : l'adresse IP du visiteur ne leur est pas transmise). Texte courant : Helvetica Neue, puis Inter, puis Arial (déjà installées, rien à charger).
   *Écartés* : (a) balise `<link>` Google Fonts → requête tierce, interdite ; (b) fichier de police commité → dépôt public, licence à vérifier, demandé avant ; (c) garder Inter en plus → trois polices, contraire à la règle « jamais trois polices ».

3. **Composants : classes CSS du pack + composants React fins.**
   `components.css` (pack, sans hexadécimal) est chargé dans le « layer » `components` de Tailwind 4 ; chaque primitive React (`components/ui/`) choisit les bonnes classes. Les choix (tuile, pastille, segment) restent de vrais `<input>` natifs : clavier, lecteurs d'écran et react-hook-form fonctionnent sans code en plus.
   *Écartés* : (a) tout réécrire en classes utilitaires Tailwind → des centaines de classes à maintenir, écart avec `preview.html` ; (b) bibliothèque de composants ou d'animation → dépendance nouvelle, interdite ; (c) composants shadcn/Radix pour segment et interrupteur → plus de code et de poids pour le même rendu.

4. **Le soleil : trois couches CSS, décoratif, une seule entrée animée.**
   Demi-disque net, reflet flou, halo qui respire ; `aria-hidden`, taille par `--s`. Seule l'accueil s'anime à l'entrée (titre ligne par ligne, lever du soleil) ; le reste répond aux gestes. « Mouvement réduit » : tout apparaît dans son état final. La frise se déclenche par IntersectionObserver ; sans JavaScript elle est affichée complète.
   *Écartés* : (a) animation à chaque section → bruit, et coût d'attention ; (b) bibliothèque d'animation → dépendance ; (c) soleil en image → poids et flou à l'agrandissement. *Idée non faite* : la hauteur du soleil comme indicateur de progression.

5. **Ombres et dégradés : liste fermée** (DESIGN.md §3). Ombres : curseur du segment, pouce de l'interrupteur, carte blanche et son survol, notification, halo de focus des champs. Dégradés : soleil + reflet, monogramme `.orb-sun`. `CLAUDE.md` §5 est aligné. Un seul bouton plein (encre) par écran.

6. **En-tête unique** dans le layout racine (avant, seul l'accueil l'affichait). **Illustrations** : seule `confidentialite` est conservée ; l'état d'erreur est un texte avec le point de couleur d'`Alert`.

## Conséquences
- Code : nouveaux fichiers `tokens.css`, `components.css`, `components/ui/*` ; `layout.tsx` charge Cormorant et l'en-tête ; aucune dépendance ajoutée (`package.json` inchangé).
- Tests : contrastes, primitives, règles du design (aucun hexadécimal hors tokens, aucune illustration supprimée), états ; les tests de comportement existants passent sans modification d'assertion.
- Accessibilité : focus visible partout, étiquettes reliées, score = galets + mot, soleil décoratif.
- Risque assumé : le halo de focus des champs est une ombre ajoutée à la liste du §3 (le pack la contenait déjà).

## À vérifier
- Apparence réelle de Cormorant (le pack signale qu'elle est plus fine et plus étroite que les références) ; rendu des écrans Clerk avec `var(--…)` ; parcours clavier à la main (voir le rapport).
