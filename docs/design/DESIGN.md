# Charte graphique — Piste (nom de travail) · v3

> Version du 29 novembre 2026. À lire avant toute modification d'interface.
> Fichiers : `tokens.css` (variables), `components.css` (composants), `assets/` (logo, illustrations, icônes), `preview.html` (tableau de marque).

## Résumé

- **Direction :** fond **blanc uni**, aucun quadrillage, très peu de boîtes. La hiérarchie vient de la taille, de la graisse et des espaces, pas des cadres. Sobre, net, professionnel.
- **Idée centrale :** *le cairn.* Deux galets encre (fait) + un galet orange (prochaine étape). Il est dans le logo, le point du « i », l'étape en cours, le score et les illustrations.
- **Couleurs :** Encre `#141414`, Blanc `#FFFFFF`, filet `#E5E3DF`, encre douce `#6B665F` + orange en 10 tons (Braise `#FF6B1A`, Rouille `#B83F06` pour le texte).
- **Typographie :** **Inter** uniquement (opsz automatique, Inter Display pour les grands titres). Plus de police mono, plus de capitales.
- **Formes :** rayons 8 px / 12 px / pilule. Filets de 1 px. **Aucune ombre, aucun dégradé.**
- **Orange :** 2 à 5 touches par écran (galet, point, soulignement, filet de bandeau). Seul bouton plein : encre.

## 1. Direction

**Ce qui change par rapport à la v2 :** fond blanc au lieu du canevas gris quadrillé ; cartes à bordure remplacées par des **listes séparées de filets** ; étiquettes en capitales mono remplacées par du texte Inter simple avec un point de couleur ; bandeaux sans boîte (simple filet à gauche) ; illustrations sans cadre ; mise en page alignée, sans éléments éparpillés.

**Pourquoi :** les destinataires sont des étudiants mais aussi des recruteurs et des jurys ; le service traite des données personnelles. Une interface calme rassure et laisse l'orange servir de repère.

**À éviter :** mascottes, contours épais, dégradés, ombres, émojis comme icônes, orange en grande surface, cartes empilées sans nécessité.

## 2. Voix et ton

**Tutoiement**, phrases courtes, verbes d'action, aucune blague sur les sujets sensibles (données, consentement, suppression).

| Moment | À écrire | À éviter |
|---|---|---|
| Titre d'accueil | « Trouve ta piste de stage. » | « Révolutionne ta recherche ! » |
| Bouton | « Voir le contact », « Créer mon profil » | « Soumettre », « OK » |
| Même action, même mot | Si le bouton dit « Enregistrer », la notification dit « Enregistré ». | Changer de verbe en cours de parcours |
| Vide | « Aucune entreprise pour l'instant. Élargis ta zone ou ta durée. » | « Oups, rien ici ! » |
| Erreur | « Ton profil n'a pas pu être enregistré. Vérifie ta connexion et réessaie. » | « Une erreur est survenue. » |
| Succès | « Profil validé. » | « Bravo champion ! » |
| Données | « Ton CV n'est pas conservé. Seul le profil que tu valides l'est. » | Formules vagues ou promesses non vérifiées |

**Règles :**
1. Les erreurs disent ce qui s'est passé et quoi faire. Elles ne s'excusent pas.
2. Un écran vide invite à agir.
3. Les textes d'information RGPD sont écrits clairement, **puis relus juridiquement** : les exemples ci-dessus sont des modèles de ton, pas des textes validés.
4. Casse de phrase partout. Pas de capitales pour les étiquettes : Inter 12–13 px, graisse 500.

## 3. Couleurs

| Nom | Valeur | Usage |
|---|---|---|
| Encre | `#141414` | Texte, bouton plein |
| Blanc | `#FFFFFF` | Fond de page et de champs |
| Fond doux | `#F7F6F4` | Aplats très rares (survol, squelette) |
| Filet | `#E5E3DF` | Séparateurs décoratifs |
| Encre douce | `#6B665F` | Texte secondaire (5,7:1 sur blanc) |
| Contour de champ | `#8F8981` | Bordure des champs et interrupteurs (3,5:1, obligatoire) |

**Orange :** 50 `#FFF6EC`, 100 `#FFE9D2`, 200 `#FFD3AD`, 300 `#FFB57A` (surlignage), 400 `#FF9345`, **500 Braise `#FF6B1A`**, 600 `#E8530A`, **700 Rouille `#B83F06`**, 800 `#8A2F05`, 900 `#571D03`.

**Règles d'accessibilité :**
1. Texte sur orange : toujours encre (blanc sur Braise = 2,85:1, interdit).
2. Texte orange sur blanc : Rouille uniquement (5,6:1).
3. Le filet décoratif (`#E5E3DF`) ne doit jamais être le seul indice d'un contrôle : les champs utilisent `#8F8981`.
4. Succès `#1F7A4D`, erreur `#B3261E`, alerte `#7A4F00` : toujours avec un mot ou une icône.
5. Le score en galets est toujours accompagné d'un texte (« Très bon »).

## 4. Typographie : Inter

| Rôle | Taille / graisse | Réglage |
|---|---|---|
| Titre d'accueil | 44–64 px / 600 | interlettrage −0,035 em, interligne 1,1 |
| Titre de page | 32 px / 600 | −0,022 em |
| Titre de section | 24 px / 600 | −0,022 em |
| Titre d'élément | 16–18 px / 600 | normal |
| Texte | 16 px / 400 | interligne 1,6, 65 caractères max |
| Interface (boutons, labels) | 14 px / 500 | |
| Aide, méta | 12–13 px / 400–500 | encre douce |

Intégration Next.js (à vérifier à l'installation, la syntaxe dépend de la version) :

```ts
import { Inter } from "next/font/google";
const inter = Inter({ subsets: ["latin"], variable: "--font-sans", display: "swap" });
// <html className={inter.variable}>
```

Si l'axe optique (`opsz`) n'est pas disponible via `next/font`, garder Inter standard : le rendu reste correct. **Licence :** Inter est sous SIL Open Font License (usage commercial autorisé) ; confirmer sur le dépôt officiel avant lancement.

## 5. Formes et espaces

- Rayons : 8 px (boutons, champs), 12 px (grandes surfaces rares), pilule (recherche).
- Espacement en multiples de 4 ; sections séparées de 88–96 px ; lignes de liste de 20 px de marge verticale.
- Largeur de lecture : 65 caractères. Contenu aligné à gauche.
- Pas d'ombre ; le focus est un anneau encre de 2 px décalé de 2 px (`--focus`).

## 6. Logo

- **Symbole :** le cairn (3 galets irréguliers). Variantes : couleur, sur encre, sur orange, monochrome encre/blanc.
- **Mot-symbole :** « piste » en minuscules, **Inter Display SemiBold** (contours vectoriels), point du « i » remplacé par un galet orange.
- **Zone de protection :** hauteur d'un galet autour du logo. **Taille minimale :** 24 px de haut pour le logo complet, 16 px pour le symbole.
- Favicon et icône d'app : galets sur fond orange, galets en encre.
- **À faire avant lancement :** vérifier le nom « Piste » (INPI, EUIPO, noms de domaine).

## 7. Composants

Référence dans `components.css`, démonstration dans `preview.html`.

- **Boutons :** un seul plein (encre) ; secondaire = contour `#8F8981` ; discret = sans bordure ; danger = contour rouge.
- **Champs :** 40 px de haut, contour `#8F8981`, message d'erreur sous le champ avec ce qu'il faut corriger.
- **Résultats :** liste de lignes séparées par des filets (titre, lieu et durée, score, raison de la suggestion). Pas de cartes.
- **Étiquettes :** texte + point (orange = nouveau, vert = succès, rouge = erreur, gris = neutre).
- **Bandeaux :** filet de 2 px à gauche + texte ; couleur selon la gravité.
- **Étapes :** trois galets reliés par des pointillés ; l'étape en cours est orange.
- **Navigation :** texte simple ; page courante soulignée d'un trait orange de 2 px.
- **Vide / chargement :** illustration sans cadre + une action ; squelettes gris pour le chargement.

## 8. Illustrations et icônes

- 6 scènes (`assets/illustrations/`) : bienvenue, recherche, aucun résultat, confidentialité, succès, erreur. Elles se posent directement sur le fond blanc, sans carte.
- 20 icônes (`assets/icons/`), trait 1,75 px, un remplissage orange très clair optionnel (`--icon-fill`). Sprite : `assets/icons/sprite.svg`.
- Motif `patterns/trail.svg` : piste pointillée, réservée aux pages d'accueil et aux écrans vides.

## 9. Mouvement

- Une seule apparition par écran (`.settle`, 360 ms, 6 px), transitions de 160 ms sur les états.
- Tout est désactivé avec `prefers-reduced-motion`.

## 10. Mode sombre

Variables prévues dans `tokens.css` (`.dark`), **non testées** : à valider écran par écran avant activation.

## 11. Intégration (Next.js, Tailwind, shadcn/ui)

1. Copier `tokens.css` dans `apps/web/app/` et l'importer dans `globals.css`.
2. Les variables shadcn (`--background`, `--primary`, `--ring`, etc.) sont déjà alignées.
3. Configurer Tailwind avec `fontFamily.sans = ["var(--font-sans)"]`.
4. Convertir `components.css` en variantes shadcn (Button, Input, Checkbox, Switch) plutôt que de l'importer tel quel.
5. Copier `assets/` dans `apps/web/public/brand/` et utiliser le sprite pour les icônes.

## 12. Décisions et risques

| Sujet | Décision | Risque / à faire |
|---|---|---|
| Fond | Blanc uni | Aucun |
| Police | Inter seule | Vérifier l'option `opsz` de `next/font` |
| Orange | Détail uniquement | Surveiller la dérive : max 5 touches par écran |
| Nom « Piste » | Provisoire | Recherche d'antériorité INPI/EUIPO + domaines |
| Mode sombre | Prévu, non testé | Test complet avant activation |
| Textes d'information | Modèles de ton | Relecture juridique (RGPD) |
| Rendu | Vérifié en Chrome sans affichage | Tester dans Safari, Firefox et mobile réel |
