# Piste — design v5 « Hinode » (soleil levant)

**Résumé.** Reprise de tes trois références : fond blanc cassé, orange, tuiles pêche presque carrées, titres qui alternent **serif fin** et **sans neutre**, texte vertical, grands arrondis, cercles, et **le soleil** : un demi-disque net, un reflet flou, un halo orange qui respire. Aucune bordure, presque aucune ombre : le halo est le seul relief. Le mouvement se limite à l'entrée de la page d'accueil (le soleil se lève) et aux réponses à tes gestes.

Fichiers : `tokens.css`, `components.css`, `preview.html` (démo autonome), `assets/` (logo recoloré, 1 illustration, 1 icône).

## 1. Couleur

| Rôle | Token | Valeur |
|---|---|---|
| Fond | `--paper` | `#FAFAFC` |
| Tuile pêche | `--tile` | `#FFEFE0` |
| Soleil (haut) / reflet | `--orange-400` / `--orange-200` | `#FF9345` / `#FFD3AD` |
| Orange (panneau, points, lignes) | `--orange-500` | `#FF6B1A` |
| Orange des grands titres | `--orange-600` | `#E8530A` |
| **Orange pour petit texte** | `--orange-text` | `#B83F06` |
| Encre | `--ink` | `#1C1C1E` |
| Texte secondaire | `--ink-soft` | `#6E6E73` |

**Contrastes calculés** (WCAG : 4,5:1 texte courant, 3:1 grand texte ≥ 24 px) :
- encre sur fond 16,1 ✓ · secondaire sur fond 4,9 ✓ · `--orange-text` sur tuile 5,0 ✓
- `#E8530A` sur fond 3,6 : **grands titres seulement**.
- **Blanc sur `#FF6B1A` : 2,85 ✗ même en grand.** Sur les surfaces orange (panneau, tuile choisie), le texte est donc en **encre** (6,0 ✓). Seuls les boutons blancs restent blancs, avec du texte encre.

## 2. Typographie

- **Titres : Cormorant** (OFL, graisses 300–600), repli Didot / Bodoni 72 / Georgia. **Sans : Helvetica Neue**, repli Inter / Arial.
- **Signature : le titre mixte.** Une ligne en sans, une ligne en serif (« Trouvez / *votre place* »). Jamais trois polices, jamais tout en serif.
- Titre principal jusqu'à 104 px, interligne 0,95, interlettrage −0,025 em. Corps 16 px, interligne 1,7, lignes ≤ 56 caractères.
- **Limite honnête :** la police de tes références est probablement payante et je n'ai pas pu l'identifier avec certitude. Cormorant est la meilleure approximation libre que je connaisse ; elle est plus fine et plus étroite. Mes captures ont été prises hors ligne avec la police de repli : **vérifie le rendu réel dans ton navigateur**. En production, héberge les polices toi-même (pas de requête vers Google Fonts : RGPD).

## 3. Formes

- Tuiles, listes, panneaux : rayon **28 px**. Champs : 20 px. Petits éléments : 14 px. Boutons et pastilles : pilule. Monogrammes d'entreprise : cercles.
- Un seul token règle les tuiles : `--r-tile`. Pour arrondir ou durcir toutes les tuiles, c'est la seule valeur à changer.
- **Ombres (liste exhaustive)** : curseur du segment, pouce de l'interrupteur, carte blanche (`.card` et son survol `.card-lift`), notification (`.toast`), et le halo de focus des champs (`0 0 0 7px` orange clair). Rien d'autre. Le relief de la page vient du soleil.
- **Dégradés (liste exhaustive)** : le soleil (demi-disque, reflet, halo) et le monogramme `.orb-sun`. Les masques de transparence du reflet ne sont pas des dégradés visibles.
- **Un seul bouton plein (encre) par écran.** Les autres actions sont en gris doux, discrètes ou « danger ».

## 4. Le soleil

Trois couches, `aria-hidden` (décor) :
1. **Demi-disque net** (`.sun-top`) : un disque dégradé `#FF9345 → #FFB57A`, découpé à l'horizon.
2. **Reflet** (`.sun-reflect`) : la moitié basse du disque, plus claire, floue (16 px) et fondue par un masque.
3. **Halo** (`.sun-glow`) : une ellipse orange floue derrière, qui respire très lentement (8 s).

Mouvement, une seule fois au chargement (≈ 2,2 s) : le disque monte, le reflet se déploie, le halo apparaît. Ensuite seul le halo respire. Taille réglable avec `--s` (300 px max, 56 % de la largeur sur mobile). Il sert à l'accueil et en pied de page, pas ailleurs.

## 5. Mouvement

| Durée | Usage |
|---|---|
| 140 ms | pression, survol |
| 240 ms | couleur, déplacement léger |
| 420 ms | glissements, ressorts |
| 700–1100 ms | entrée du titre |
| 2,2 s | lever du soleil |

Réponses aux gestes : bouton qui se soulève / s'enfonce · tuile qui monte puis passe à l'orange une fois choisie · pastille qui fait grandir son point · curseur du segment qui glisse · coche qui se dessine · points d'étape qui deviennent une pilule · « Pourquoi ? » qui s'ouvre en douceur · notification qui surgit. **Frise :** la ligne se trace et les points apparaissent un à un quand elle entre à l'écran (un seul déclencheur, sans entrée sur chaque section).

**Mouvement réduit** : tout apparaît dans son état final (soleil levé, titre visible). Vérifié avec le mode forcé de Chrome sur l'accueil.

## 6. Composants

Navigation à point orange · titre mixte · texte vertical · soleil · tuiles pêche (sélectionnables) · panneau orange · cercle monogramme · frise de candidature · boutons (encre plein, gris doux, discret, danger) · lien souligné orange · champs · pastilles · segment · case à cocher · interrupteur · liste de résultats sans cadre · galets de score (toujours avec un mot) · bandeaux · notification · étapes · attente · marque de succès.

## 7. Choix à valider

- **Photos en cercle** des références : remplacées par des monogrammes (pas de photo dans l'app, et pas d'image d'autrui). 
- **Idée, non faite :** utiliser la hauteur du soleil comme indicateur de progression de l'onboarding.

## 8. À régler à l'intégration

- Retirer des pages existantes les illustrations supprimées (`bienvenue`, `recherche`, `succes`) ; ne garder que `confidentialite`.
- Mode sombre non défini.
- Registre : l'app vouvoie ; les textes d'exemple vouvoient aussi.
- Tailwind 4 / shadcn : les variables (`--background`, `--card`, `--primary`, `--accent`, `--radius`…) sont reliées dans `tokens.css`. Les composants en CSS pur (soleil, segment, pastilles, interrupteur, frise) sont à porter en composants React.
- Ne pas remplacer la charte du projet (`claude/10-charte-graphique.md`) avant ta validation.
