# Guide de design Safarnova

Ce guide décrit le style de l'application : **simple et aéré**. Il s'agit d'apparence seulement : aucune ville et
aucune donnée ne s'ajoute.

Les captures de `docs/design/` montrent l'état actuel des écrans (section 6).

## 1. Principes

- Palette de quatre couleurs, tirée de la terre cuite des photos (méthode « une couleur, quatre teintes ») ; le logo
  prend le bleu atlantique des boutons :

  | Rôle | Couleur | Où |
  |---|---|---|
  | Principale | terre cuite `#984F33` | surtitres, icônes, éléments sélectionnés (puces, boutons bascule, onglets), barres de budget |
  | Accent | bleu atlantique `#1E679E` | **uniquement ce qui se clique** : boutons pleins, liens, bouton de l'assistant, focus des champs |
  | Clair | argile pâle `#CFA99A` | étiquettes, filets, dessins de fond |
  | Foncé | brun profond `#3A1E13` | titres et texte |

  Les dessins de fond sont surtout en bleu pâle `#8FB3CF` (environ 70 %, pour faire exister l'accent), le reste en
  argile pâle. Les statuts (succès, attente, erreur) gardent leurs couleurs.
- Fond blanc ; le reste de la couleur vient des photos, qui bougent (carrousels, galeries).
- Titres en serif (Fraunces, graisse 400) et texte en Inter. Le titre principal d'un écran peut mettre un mot en
  italique avec `<em>`, par exemple `<h1>Mes <em>voyages</em></h1>`.
- Au-dessus du titre, un surtitre en petites capitales terre cuite (`.surtitre`) situe l'écran.
- Logo `<app-logo>` (`shared/logo.ts`) : le « f » se prolonge en une volute où pend une lanterne marocaine, dont la
  flamme est une étoile (« safar », le voyage ; « nova », l'étoile). Il prend la couleur du texte parent et sa hauteur
  est celle de `font-size` : bleu `--sn-logo` (= `--sn-accent`) dans la barre du haut, blanc sur une photo. L'icône de l'onglet
  (`public/favicon.svg`) reprend la lanterne.
- Dessins au trait pâles derrière les écrans (`<app-fond-dessins>`), toujours sous le contenu : environ 7 sur 10
  en bleu, 3 sur 10 en argile (`couleur: 'bleu' | 'terre'` dans chaque composition).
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
  l'envoie dans une nouvelle conversation (`ngOnInit` de `assistant.ts`). Les exemples sont dans `shared/assistant.ts`.

## 3. Boîte à outils

### Jetons (`styles.scss`)

| Jeton | Rôle |
|---|---|
| `--sn-principale` (+ `-fonce` au survol) | terre cuite |
| `--sn-logo` | couleur du logo (= `--sn-accent`, le bleu des boutons) |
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
| `.chiffres-cles` + `.chiffre` | ligne de chiffres séparés par des filets (documents, journal) |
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
  l'attribut `coin` se place en bas à droite. Exemple : en-tête de `dossier-voyage.html`. `pleineLargeur` : photo d'un
  bord à l'autre de l'écran, haute, texte centré à gauche, bas libre pour une barre posée dessus (accueil du voyageur).
- `<app-formulaire-voyage>` (`formulaire-voyage.ts`, partie B) : création d'un voyage. `[barre]="true"` le présente en
  une ligne blanche arrondie (destination, départ, retour, voyageurs, budget, « Créer le voyage »), à cheval sur le bas
  de la photo d'accueil ; `[depart]` peut changer après coup (ex. « Créer un voyage à ces dates »).
- `<app-bouton-panneau>` (`bouton-panneau.ts`) : icône de panneau latéral (cadre et bande, teintée quand le panneau
  est visible) qui affiche ou masque une colonne. Entrées `cote` (`gauche` ou `droite`), `libelle` (« les
  conversations »), `ouvert` ; sortie `(basculer)` avec le nouvel état.
- `<app-texte-riche [texte]="…">` (`texte-riche.ts`) : affiche une réponse de l'assistant avec le gras, l'italique,
  les listes à puces ou numérotées et les petits titres du Markdown, au lieu des astérisques bruts. Aucun HTML n'est
  produit : chaque morceau est affiché comme du texte. Les messages du voyageur restent en texte brut.
- `<app-galerie-photos>` (`galerie-photos.ts`) : bande de photos légendées qui avance seule toutes les 5 s, avec des
  flèches. Entrées `titre`, `photos`, `intervalle`.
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

- **Connexion et Inscription** : à gauche, les photos en fondu (`<app-visuel-connexion>`) ; à droite, le formulaire.
- **Accueil du voyageur** : grande photo d'un bord à l'autre (titre, bouton « Planifier avec l'assistant », prochain
  départ), barre « Créer un voyage » posée dessus, quatre garanties ; puis « Mes voyages » (chiffres clés, réservations
  sans voyage, cartes À venir et Passés), trois sections (l'assistant dans un encadré clair, « Réserver vous-même »
  avec une photo par ville, « Vos préférences ») et la galerie.
- **Dossiers (conseiller)** : bandeau, chiffres clés, une carte par voyage, galerie.
- **Voyage** : bandeau avec compte à rebours, frise des jours avec une photo par jour, budget à droite (barre seulement
  si un budget est fixé), « Créer l'itinéraire » si le voyage n'en a pas, réservations, galerie.
- **Assistant** : trois colonnes. Liste des conversations, fil au milieu qui défile sans barre visible
  (comme ChatGPT ou Claude), colonne de droite avec la destination en photos et des raccourcis. Les deux colonnes se
  masquent avec l'icône de panneau en haut de chacune ; masquées, elles deviennent une colonne étroite (« + » à gauche,
  raccourcis en icônes à droite), le fil et la carte d'itinéraire s'élargissent dans la place libérée (jusqu'à
  1400 px), et le choix est gardé d'une visite à l'autre. À l'accueil : bandeau,
  exemples et ce que fait l'assistant. La carte d'itinéraire a une photo de la ville et une photo par jour.
- **Réserver / Catalogue** : bandeau de la ville choisie avec sa présentation, trois étapes, formulaire, résultats
  avec icône ronde. Pas de photo de ville sur une offre.
  L'adresse `/offres?destination=fes` ouvre l'écran sur une ville.
- **Préférences, espace conseiller, administration** : un titre et le contenu, sans bandeau photo.

## 5. Règles de travail

- Ne pas modifier `styles.scss`, `src/app/shared/` ni `src/app/layout/` sans prévenir Fatima. S'il manque une
  classe, l'écrire dans le `.scss` du composant.
- Dans les `.scss` de B, remplacer les anciens jetons par les nouveaux (`--sn-ocean` → `--sn-encre`,
  `--sn-ocean-clair` et `--sn-terre-clair` → `--sn-doux`, `--sn-sable` → `--sn-fond`),
  et `Fraunces, Georgia, serif` par `var(--sn-serif)`.
- Pas de couleur écrite en dur : les jetons seulement.
- Commentaires en français, comme le reste du projet. Un commit par écran.
- Vérifier chaque écran avec `npm start` à 1440 px et à 390 px de large, avec les comptes Anas et Conseiller.

## 6. Captures

| Fichier | Écran |
|---|---|
| `01-connexion.webp` | connexion (partie B), photos des villes en fondu |
| `02-mes-voyages.webp` | accueil du voyageur : grande photo, barre « Créer un voyage », garanties, Mes voyages |
| `03-dossier-voyage.webp` | bandeau, frise des jours avec photos, budget à droite |
| `04-dossier-deux-villes.webp` | itinéraire sur deux villes |
| `05-admin-documents.webp` | écran d'administration (tableau) |
| `06-menu-profil.webp` | menu du profil |
| `07-petit-ecran.webp` | dossier et tiroir de navigation à 390 px |
| `08-dossier-sans-itineraire.webp` | voyage sans itinéraire : carrousel, réservations, galerie |
| `09-preparer.webp` | tableau de bord : sections « Demandez à l'assistant », « Réserver vous-même » et « Vos préférences » |
| `10-assistant.webp`, `11-reserver.webp` | assistant (accueil et conversation) et écran Réserver |
| `12-preferences-avant.webp`, `13-conseiller-avant.webp` | préférences et espace conseiller |

Les itinéraires viennent de `python -m db.seed_itineraires` ; la conversation a été ajoutée à une base de test pour
les besoins des captures.
