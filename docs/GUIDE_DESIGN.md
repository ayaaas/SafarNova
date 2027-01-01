# Guide de design Safarnova

Ce guide sert à aligner les écrans de la partie B sur le style de l'application. L'assistant, la carte
d'itinéraire et l'écran des offres ont déjà été refaits dans la branche `partie-a-design` ; il reste les préférences
et l'espace conseiller (section 4). Il s'agit d'un changement d'apparence : aucune ville et aucune donnée ne
s'ajoute.

Les captures sont dans `docs/design/`. Celles dont le nom finit par `-avant` montrent les écrans de B tels qu'ils
s'affichent après la fusion de la branche de design, sans retouche.

## 1. Principes

- Palette de quatre couleurs, tirée de la terre cuite des photos (méthode « une couleur, quatre teintes ») :

  | Rôle | Couleur | Où |
  |---|---|---|
  | Principale | terre cuite `#984F33` | surtitres, icônes, éléments sélectionnés (puces, boutons bascule, onglets), barres de budget |
  | Accent | bleu atlantique `#1E679E` | **uniquement ce qui se clique** : boutons pleins, liens, bouton de l'assistant, focus des champs |
  | Clair | argile pâle `#CFA99A` | étiquettes, filets, dessins de fond |
  | Foncé | brun profond `#3A1E13` | titres et texte |

  Les dessins de fond utilisent aussi un bleu pâle `#8FB3CF`. Les statuts (succès, attente, erreur) gardent
  leurs couleurs.
- Fond blanc ; le reste de la couleur vient des photos, qui bougent (carrousels, galeries).
- Titres en serif (Fraunces, graisse 400) et texte en Inter. Le titre principal d'un écran peut mettre un mot en
  italique avec `<em>`, par exemple `<h1>Mes <em>voyages</em></h1>`.
- Au-dessus du titre, un surtitre en petites capitales terre cuite (`.surtitre`) situe l'écran.
- Dessins au trait pâles derrière les écrans (`<app-fond-dessins>`), toujours sous le contenu.
- Angles arrondis : 18 px pour les cartes et les photos, 12 px pour les champs et les encarts.
- Rien d'inventé : pas de notes, d'avis ni de prix qui ne viennent pas de l'API.

## 2. Ce qui change sans rien faire

- `src/styles.scss` règle le thème Material : boutons en pilule (pleins en bleu), champs arrondis, onglets, puces
  et boutons bascule sélectionnés en terre cuite, interrupteurs, tableaux et barres de progression. Les écrans de B
  prennent déjà ce style.
- Les anciens jetons restent valables et suivent la palette :
  `--sn-ocean` et `--sn-terre` valent `--sn-principale`, `--sn-ocean-clair` et `--sn-terre-clair` valent `--sn-doux`,
  `--sn-sable` vaut `--sn-fond` (blanc).
- La barre du haut (`layout/shell`) affiche le nom de l'application, la navigation et un menu de profil. Sur petit
  écran, la navigation passe dans un tiroir. **Préférences n'est plus dans la navigation, il est dans le menu du
  profil** (« Mes préférences »).
- La barre reste fixe et seul le contenu défile : l'assistant garde toute la hauteur restante, comme avant.
- Les onglets sont alignés à gauche pour toute l'application (`MAT_TABS_CONFIG` dans `app.config.ts`).
- Dans la navigation, l'écran des offres s'appelle **« Réserver »** pour le voyageur et **« Catalogue »** pour le
  conseiller (même route `/offres`).
- Un **bouton flottant « Demander à l'assistant »** (`layout/lanceur-assistant`) apparaît pour le voyageur sur tous
  les écrans sauf l'assistant. Il ouvre un petit panneau d'exemples et de saisie ; la question part vers l'écran
  Assistant par l'état de navigation (`router.navigate(['/assistant'], { state: { question } })`), et l'écran
  l'envoie dans une nouvelle conversation (`ngOnInit` de `assistant.ts`). Le tableau de bord utilise le même
  mécanisme. Les exemples sont dans `shared/assistant.ts`.

## 3. Boîte à outils

### Jetons (`styles.scss`)

| Jeton | Rôle |
|---|---|
| `--sn-principale` (+ `-fonce` au survol) | terre cuite |
| `--sn-accent` (+ `-fonce` au survol) | bleu atlantique, seulement pour ce qui se clique |
| `--sn-clair`, `--sn-bleu-clair` | argile pâle et bleu pâle (dessins, étiquettes) |
| `--sn-fonce` = `--sn-encre` | brun profond, texte |
| `--sn-gris` | texte secondaire (gris chaud) |
| `--sn-bord`, `--sn-doux`, `--sn-teinte` | bordures, surfaces discrètes, fond des étiquettes |
| `--sn-fond` | blanc |
| `--sn-rayon` / `--sn-rayon-petit` | 18 px / 12 px |
| `--sn-serif` | police des titres |
| `--sn-succes`, `--sn-alerte`, `--sn-erreur` (+ `-clair`) | statuts seulement |

### Classes communes (`styles.scss`)

| Classe | Usage |
|---|---|
| `.page` | conteneur d'un écran (1240 px max, marges) |
| `.entete-page`, `.surtitre`, `.sous-titre` | en-tête d'écran |
| `.carte` | encart blanc bordé |
| `.chiffres-cles` + `.chiffre` | ligne de chiffres séparés par des filets (voir `tableau-de-bord.html`) |
| `.pastille` + `succes` / `alerte` / `erreur` / `neutre` / `info` | statuts |
| `.puce-photo` | puce posée sur une photo |
| `.lien` | lien souligné |
| `.muet`, `.code`, `.vide`, `.erreur-page` | inchangées |

### Composants partagés (`src/app/shared/`)

- `<app-photo-hero>` (`photo-hero.ts`) : grande photo arrondie, dégradé sombre en bas, titre en serif blanc.
  Avec `[photos]` (plusieurs photos), c'est un carrousel : fondu toutes les `intervalle` ms (7000 par défaut),
  légende et points en haut à droite, pause au survol. Autres entrées : `photo` (une seule), `titre`, `accent`
  (mot en italique après le titre : `titre="Mes" accent="voyages"`), `surtitre`, `sousTitre`, `compact` (bandeau
  moins haut, pour l'en-tête d'un écran). Le contenu projeté devient des puces sous le titre ; un élément avec
  l'attribut `coin` se place en bas à droite. Exemple : en-tête de `tableau-de-bord.html`.
- `<app-galerie-photos>` (`galerie-photos.ts`) : bande de photos légendées qui avance seule toutes les 5 s, avec des
  flèches. Entrées `titre`, `photos`, `intervalle`. Exemple : bas de `dossier-voyage.html`.
- `<app-carte-photo>` (`carte-photo.ts`) : photo en haut, texte dessous. Entrées `photo`, `titre`, `surtitre`,
  `lien`, `format` (par défaut `4 / 3`). Sans `lien`, la carte peut contenir des boutons. `[surPhoto]` place une puce
  sur l'image.
- `<app-source>` (`source.ts`) : référence d'un passage, déjà au nouveau style.
- `<app-fond-dessins variante="…">` (`fond-dessins.ts`) : calque de dessins au trait pâles (Koutoubia, tram de
  Lisbonne, tour de Belém, porte en fer à cheval, théière, lanterne, dromadaire, montgolfière, avion en papier sur
  une route en pointillés…). Variantes prêtes :
  `connexion`, `tableau`, `dossier`, `offres`, `assistant`, `preferences`, `conseiller`. À placer en premier enfant
  d'un élément en `position: relative; isolation: isolate` (pour un écran entier :
  `:host { display: block; position: relative; isolation: isolate; min-height: 100%; }`). Les dessins des marges
  disparaissent sous 1320 px de large, et tout le calque sous 700 px (téléphone). `<app-dessin motif="…">`
  (`dessin.ts`) dessine un seul motif ; la liste des motifs est le type `Motif` en haut du fichier.

### Survol

Au survol, **c'est la couleur du texte qui change, sans fond qui apparaît derrière** : liens et boutons texte
passent au bleu foncé, liens de navigation et éléments de liste à la terre cuite. `styles.scss` règle déjà les
composants Material (`--mat-sys-hover-state-layer-opacity: 0`, onde du clic désactivée dans `app.config.ts`). Dans
tes `.scss`, écris donc `:hover { color: … }` et jamais `:hover { background: … }`. Seuls les boutons pleins et les
cartes (bordure bleue) gardent un changement de fond ou de bordure.

### Photos (`src/app/shared/photos.ts`)

- `photoVille(ville, graine, grandeSeulement)` : une vue générale de la ville. `graine` (par exemple l'id du voyage)
  fait varier la photo ; `grandeSeulement = true` pour un bandeau pleine largeur.
- `photosDeVille(ville)` : toutes les vues générales d'une ville.
- `photoJour(ville, passageIds, dejaVues)` : photo d'un jour d'itinéraire. Elle prend d'abord un lieu cité par une
  étape du jour, sinon une vue générale, et ne répète pas une photo déjà montrée.
- `photosCarrousel(villes, maximum, decalage)` : photos larges et légendées pour un carrousel, en alternant les
  villes données ; `decalage` fait commencer plus loin (pour ne pas répéter la photo d'une carte voisine).
- `photosGalerie(villes, maximum, decalage)` : même chose, toutes tailles, pour `<app-galerie-photos>`.
- `legende(photo)` : « Agadir · Taghazout », « Lisbonne », « Maroc · Imsouane ».
- `VILLES` : les six destinations.
- `urlPhoto(photo, grande)` : adresse du fichier ; `alt` vient du catalogue.

Le lieu de chaque photo a été vérifié sur sa page Unsplash (`docs/images/credits.md`). Règles à respecter :

1. Sans légende (carte, photo d'un jour), seule une photo `pourLaVille` représente une ville ; une photo de lieu
   précis ne s'affiche sur un jour que si une étape de ce jour cite ce lieu (`photoJour` s'en charge).
2. Dans un carrousel ou une galerie, chaque photo affiche sa légende : les lieux précis y sont permis.
3. Pas de photo de ville sur une offre : sur « Hôtel Alfama », elle passerait pour l'hôtel.
4. Les photos `maroc-*` viennent d'ailleurs au Maroc (Imsouane, Aït Benhaddou…) : décor avec leur légende,
   jamais présentées comme une de nos villes.

## 4. Écran par écran

### Assistant, carte d'itinéraire et offres : déjà faits

Ces écrans ont été refaits dans la branche `partie-a-design` (captures `10-assistant`, `11-reserver`). Leur
logique n'a pas changé, à deux détails près : l'assistant envoie une question reçue par l'état de navigation (voir
section 2) et ne fait plus défiler le fil quand il est vide. Si tu modifies ces écrans, garde ce style :

- **Assistant** : trois colonnes (conversations, fil, colonne de droite avec la destination du dernier itinéraire
  en carrousel et des raccourcis), accueil avec bandeau des six villes, exemples en cartes et ce que fait
  l'assistant ; bulles arrondies avec un avatar, carte de confirmation bordée de terre cuite, saisie en pilule.
  La liste des conversations se replie avec la flèche (choix gardé dans le navigateur) ; la photo de la colonne de
  droite prend la hauteur qui reste, pour que cette colonne ne défile pas.
- **Carte d'itinéraire** : photo de la ville en tête, vignette par jour choisie par `photoJour`, étapes numérotées.
- **Offres** : bandeau en carrousel de la destination choisie, avec une présentation de la ville et ce que
  propose l'agence (`shared/villes.ts`) ; « comment ça marche » en trois étapes pour le voyageur ; résultats sans
  photo (règle 3) avec icône ronde et prix en serif. L'adresse `/offres?destination=fes` ouvre l'écran sur une ville
  (liens du tableau de bord).

### Préférences (`features/preferences/preferences.html`)

- Dessins de fond : `<app-fond-dessins variante="preferences" />` en haut du gabarit et le `:host` ci-dessus.
- En-tête : un bandeau compact `<app-photo-hero [compact]="true" [photos]="photosCarrousel(VILLES, 12, 2)"
  surtitre="Mon profil" titre="Mes" accent="préférences">`.
- Le reste prend déjà le style (puces terre cuite une fois choisies, boutons bascule, interrupteur).
- L'écran s'ouvre maintenant depuis le menu du profil et depuis la section « Vos préférences » du tableau de bord.

### Espace conseiller (`features/conseiller/conseiller.html`, `conseiller.scss`)

- Dessins de fond : `<app-fond-dessins variante="conseiller" />` en haut du gabarit et le même `:host`.
- En-tête : un bandeau compact `<app-photo-hero [compact]="true" [photos]="photosCarrousel(VILLES, 12, 4)"
  surtitre="Conseiller" titre="Espace" accent="conseiller">`.
- Dossiers à suivre : à gauche de chaque ligne, une vignette de 56 × 56 px (rayon 12 px) avec
  `photoVille(d.voyage.destination, d.voyage.id)` ; titre du voyage en serif 1,15 rem.
- Survol d'un dossier : le titre passe à `var(--sn-principale)` ; supprimer `.dossiers a:hover { background: … }`.
- Offres et capacités : le tableau prend déjà le style ; ne rien ajouter.

## 5. Règles de travail

- Ne pas modifier `styles.scss`, `src/app/shared/` ni `src/app/layout/` sans prévenir Fatima. S'il manque une
  classe, l'écrire dans le `.scss` du composant.
- Dans les `.scss` de B, remplacer les anciens jetons par les nouveaux (`--sn-ocean` → `--sn-encre`,
  `--sn-ocean-clair` et `--sn-terre-clair` → `--sn-doux`, `--sn-sable` → `--sn-fond`),
  et `Fraunces, Georgia, serif` par `var(--sn-serif)`.
- Pas de couleur écrite en dur : les jetons seulement. Le bleu (`--sn-accent`) uniquement sur ce qui se clique.
- Commentaires en français, comme le reste du projet. Un commit par écran.
- Vérifier chaque écran avec `npm start` à 1440 px et à 390 px de large, avec les comptes Anas et Conseiller.

## 6. Captures de référence

| Fichier | Écran |
|---|---|
| `01-connexion.webp` | connexion, photos des villes en fondu |
| `02-mes-voyages.webp` | tableau de bord : bandeau en carrousel, cartes photo, galerie |
| `03-dossier-voyage.webp` | bandeau, frise des jours avec photos, budget à droite |
| `04-dossier-deux-villes.webp` | itinéraire sur deux villes |
| `05-admin-documents.webp` | écran d'administration (tableau) |
| `06-menu-profil.webp` | menu du profil |
| `07-petit-ecran.webp` | dossier et tiroir de navigation à 390 px |
| `08-dossier-sans-itineraire.webp` | voyage sans itinéraire : carrousel, réservations, galerie |
| `09-preparer.webp` | tableau de bord : sections « Demandez à l'assistant », « Réserver vous-même » et « Vos préférences » |
| `10-assistant.webp`, `11-reserver.webp` | assistant et offres refaits |
| `12-preferences-avant.webp`, `13-conseiller-avant.webp` | préférences et espace conseiller, avant retouche |

Les itinéraires et la conversation visibles sur ces captures ont été ajoutés à une base de test pour les besoins
des captures ; ils ne sont pas dans le seed.
