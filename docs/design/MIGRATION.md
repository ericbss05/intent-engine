# Migration vers la charte v3 — composants `apps/web/src/components/ui/`

Date : 30 novembre 2026 · branche `part-02b-design-system` · Tailwind 4.3.3, shadcn 4.23.1 (style `base-nova`).

## Constat de départ

Un seul composant shadcn était installé : `button`. Les champs, cases, messages et listes des écrans étaient du HTML brut avec des classes Tailwind. J'ai donc **créé** les composants manquants (sans nouvelle dépendance : éléments natifs + `class-variance-authority` déjà présent) et remplacé le balisage correspondant dans les écrans. Aucune logique, aucun appel d'API, aucune route n'a changé.

## Fondations

| Fichier | Changement | Pourquoi |
|---|---|---|
| `app/tokens.css` | Copie de `docs/design/tokens.css` sans la police ni les règles `html/h1/p`/mouvement réduit | Du CSS hors « layer » écraserait les classes Tailwind ; ces règles sont dans `globals.css` (`@layer base`). |
| `app/globals.css` | Variables `oklch()` supprimées ; `@theme inline` branche les couleurs de la charte (ink, line, orange-50…900, success/danger/warning + fonds) ; rayons 8/12 px ; ombres à `none` ; focus global (anneau encre 2 px, décalage 2 px) ; `settle`, `marker` ; `prefers-reduced-motion` | Une seule source de vérité ; `shadow-*` ne peut plus produire d'ombre. |
| `app/layout.tsx` | Inter via `next/font/google` (`axes: ["opsz"]`, `display: swap`), Geist retiré ; titre « Piste » ; apparence Clerk alignée (encre, contour `#8f8981`, ni ombre ni dégradé) | `opsz` est disponible pour Inter dans Next 16.4.6. Variable nommée `--font-inter` (pas `--font-sans`) pour ne pas entrer en conflit avec le `--font-sans` de Tailwind qui contient la pile complète. |
| `public/brand/`, `app/icon.svg` | Assets copiés ; favicon = `favicon.svg` ; `favicon.ico` supprimé | Favicon de la charte à la place de celui de Next. |

## Composants

| Composant | Statut | Ce qui a changé / pourquoi |
|---|---|---|
| `button.tsx` | modifié | Défaut = encre/blanc, 40 px, rayon 8 px, graisse 500, sans ombre. `secondary` = contour `#8F8981`. `ghost`. `destructive` = contour rouge. `outline` supprimé (fusionné dans `secondary`, les écrans l'utilisent maintenant). Focus = anneau global. Tailles `xs`/`icon-xs` retirées (inutilisées). |
| `input.tsx` | nouveau | 40 px, contour `#8F8981`, survol encre, `aria-invalid` = contour rouge. Expose `fieldClass` partagé. |
| `textarea.tsx`, `select.tsx` | nouveaux | Même style (`select` natif : accessible clavier et mobile sans code en plus). |
| `label.tsx` | nouveau | `Label`, `Hint`, `FieldError` (erreur sous le champ, `role="alert"`). `FieldError` était local à `preferences-form`. |
| `checkbox.tsx` | nouveau | `Checkbox` (18 px, contour `#8F8981`, coche blanche sur encre) et `Radio`. Éléments natifs : compatibles `react-hook-form`. **Exception aux rayons** : 5 px pour la case, comme dans `components.css` (8 px donnerait un rond à 18 px). |
| `switch.tsx` | nouveau | Interrupteur encre. **Pas encore utilisé** : le consentement IA reste un bouton explicite (changer en interrupteur modifierait l'interaction, donc hors périmètre). |
| `badge.tsx` | nouveau | Style « tag » : texte + point (nouveau/neutre/succès/erreur). Utilisé pour l'état de l'IA et l'état du service. |
| `alert.tsx` | nouveau | Bandeau : filet de 2 px à gauche, pas de boîte. Remplace les `<p className="text-destructive">`. Les rôles ARIA sont conservés. |
| `stepper.tsx` | nouveau | Galets reliés par des pointillés ; étape en cours orange ; texte toujours visible. Utilisé dans l'inscription (3 étapes). |
| `icon.tsx` | nouveau | Icônes du sprite (`/brand/icons/sprite.svg`), décoratives (`aria-hidden`). Utilisées : flèche, téléchargement, corbeille. |
| `illustration.tsx` | nouveau | Illustrations sans cadre (`next/image`, `alt` vide car décoratives). |
| `card` | **non créé** | Aucun écran n'utilise de carte ; la charte demande des lignes à filets pour les résultats (liste de résultats = partie ultérieure). |

Hors `ui/` : `components/page.tsx` (`PageMain`, `PageTitle`), `error-state.tsx` (illustration d'erreur + bandeau), `nav-link.tsx` (page courante soulignée en orange), `site-header.tsx` (logo, navigation).

## Écarts assumés et points d'attention

- `marker` (surlignage) : soulignement CSS au lieu du dégradé à arrêts francs de `components.css` (« aucun dégradé »).
- Soulignement orange de la navigation : `box-shadow` intérieur (comme `components.css`) ; c'est un filet, pas une ombre.
- Textes en « vous » : la charte demande le tutoiement. Je n'ai **pas** modifié les textes (hors périmètre, et ils seront relus juridiquement). À traiter dans une partie dédiée.
- Clerk : ses composants gardent leur structure ; seul l'aspect est aligné. Le bandeau « Development mode » vient de Clerk et disparaît avec les clés de production.
- Illustrations `recherche` et `aucun-resultat` : pas encore placées (aucun écran de résultats).
- Thème sombre : non activé.
