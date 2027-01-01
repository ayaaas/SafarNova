import { DESTINATIONS } from './libelles';

/**
 * Catalogue des photos de l'application (copies web de docs/images, dans public/images/photos).
 * Le lieu de chaque photo a été vérifié sur sa page Unsplash (docs/images/credits.md).
 *
 * Règles, pour ne rien montrer de faux :
 * - sans légende (carte de voyage, photo d'un jour), seule une photo « de ville » (pourLaVille: true) peut
 *   représenter la ville ;
 * - une photo d'un lieu précis (lieux: [...]) n'illustre un jour d'itinéraire que si une étape de ce jour cite
 *   ce lieu (passage_id du corpus) ;
 * - dans un carrousel ou une galerie, chaque photo affiche sa légende (ville, puis lieu) : les photos de lieux
 *   précis y sont donc permises ;
 * - les photos « maroc » viennent d'autres endroits du Maroc : décor avec leur légende, jamais présentées comme
 *   une de nos villes.
 */

export type Ville = 'lisbonne' | 'marrakech' | 'fes' | 'agadir' | 'tanger' | 'chefchaouen';
export const VILLES: Ville[] = ['marrakech', 'lisbonne', 'chefchaouen', 'fes', 'agadir', 'tanger'];

export interface Photo {
  nom: string; // → nom du fichier sans extension
  ville: Ville | 'maroc';
  alt: string; // → texte alternatif
  grande: boolean; // → true : existe aussi en version -grand (2000 px) pour les bandeaux
  pourLaVille: boolean; // → peut représenter la ville sans légende (cartes, jours sans lieu photographié)
  lieu?: string; // → nom du lieu montré, pour la légende
  lieux?: string[]; // → passage_id du corpus qui correspondent à ce lieu
  verifie: boolean; // → false : lieu non confirmé, jamais choisie automatiquement
}

/** Une ligne par photo : nom, ville, texte alternatif, grande version, pourLaVille, puis lieu et passages. */
export const PHOTOS: Photo[] = [
  // Lisbonne
  p('lisbonne-alfama-ciel-bleu', 'lisbonne', "Toits rouges de l'Alfama sous un ciel bleu", true, true, 'Alfama'),
  p('lisbonne-alfama-nuages', 'lisbonne', "L'Alfama et ses toits, ciel nuageux", true, true, 'Alfama'),
  p('lisbonne-toits-ciel-rose', 'lisbonne', 'Toits de Lisbonne au crépuscule rose', true, true),
  p('lisbonne-toits-crepuscule', 'lisbonne', 'Lisbonne au crépuscule', true, true),
  p('lisbonne-toits-tage', 'lisbonne', 'Toits de Lisbonne face au Tage', true, true),
  p('lisbonne-miradouro-chateau', 'lisbonne', "Vue d'un belvédère sur la ville et le château", true, true),
  p('lisbonne-tram-ruelle', 'lisbonne', 'Tramway jaune dans une ruelle', true, true),
  p('lisbonne-panorama-tage', 'lisbonne', 'Panorama de Lisbonne et du Tage', false, true),
  p('lisbonne-chateau-vue-tage', 'lisbonne', 'Vue sur les toits et le Tage', false, true),
  p('lisbonne-toits-soleil-couchant', 'lisbonne', 'Toits de Lisbonne au soleil couchant', false, true),
  p('lisbonne-pantheon-nuages', 'lisbonne', 'Dôme du Panthéon national sous les nuages', false, true, 'Panthéon national'),
  p('lisbonne-tram-25', 'lisbonne', 'Tramway jaune ligne 25', false, true),
  p('lisbonne-trams-jaunes', 'lisbonne', 'Deux tramways jaunes dans une rue en pente', false, true),
  p('lisbonne-tram-28', 'lisbonne', 'Tramway 28 dans les rues de Lisbonne', true, false, 'Tramway 28', ['guide-lisbonne-tramway-28']),
  p('lisbonne-cathedrale-se', 'lisbonne', 'La cathédrale Sé de Lisbonne', false, false, 'Sé de Lisboa', ['guide-lisbonne-se-de-lisboa']),

  // Marrakech
  p('marrakech-koutoubia-atlas', 'marrakech', "La Koutoubia devant l'Atlas enneigé", true, true, 'Koutoubia', ['guide-marrakech-mosquee-koutoubia-et-ses-jardins']),
  p('marrakech-tapis-facade', 'marrakech', 'Tapis suspendus sur une façade de la médina', true, true, 'Médina'),
  p('marrakech-mosquee-kasbah', 'marrakech', 'Minaret de la mosquée de la Kasbah', false, true, 'Mosquée de la Kasbah'),
  p('marrakech-souk-epices', 'marrakech', "Étal d'épices et de fleurs séchées dans la médina", false, true, 'Médina'),
  p('marrakech-medersa-galerie', 'marrakech', "Galerie d'une medersa, zellige et bois sculpté", false, true),
  p('marrakech-medersa-zellige', 'marrakech', 'Zellige et stuc sculpté dans une medersa', false, true),
  p('marrakech-riad-bassin', 'marrakech', "Bassin d'un riad de la médina", false, true, 'Un riad de la médina'),
  p('marrakech-koutoubia-ciel-bleu', 'marrakech', 'Minaret de la Koutoubia et palmiers', true, false, 'Koutoubia', ['guide-marrakech-mosquee-koutoubia-et-ses-jardins']),
  p('marrakech-koutoubia-orangers', 'marrakech', 'La Koutoubia derrière des orangers', true, false, 'Koutoubia', ['guide-marrakech-mosquee-koutoubia-et-ses-jardins']),
  p('marrakech-koutoubia-palmiers', 'marrakech', 'La Koutoubia entre les palmiers', true, false, 'Koutoubia', ['guide-marrakech-mosquee-koutoubia-et-ses-jardins']),
  p('marrakech-koutoubia-caleche', 'marrakech', 'Calèche au pied de la Koutoubia', false, false, 'Koutoubia', ['guide-marrakech-mosquee-koutoubia-et-ses-jardins', 'guide-marrakech-tour-des-remparts-en-caleche']),
  p('marrakech-koutoubia-minaret', 'marrakech', 'Le minaret de la Koutoubia', false, false, 'Koutoubia', ['guide-marrakech-mosquee-koutoubia-et-ses-jardins']),
  p('marrakech-koutoubia-drapeaux', 'marrakech', 'Abords de la Koutoubia pavoisés', false, false, 'Koutoubia', ['guide-marrakech-mosquee-koutoubia-et-ses-jardins']),
  p('marrakech-jemaa-el-fna-soir', 'marrakech', 'La place Jemaa el-Fna au crépuscule', true, false, 'Place Jemaa el-Fna', ['guide-marrakech-place-jemaa-el-fna', 'guide-marrakech-stands-de-grillades-de-jemaa-el-fna']),
  p('marrakech-jemaa-el-fna-nuit', 'marrakech', 'La place Jemaa el-Fna la nuit', false, false, 'Place Jemaa el-Fna', ['guide-marrakech-place-jemaa-el-fna', 'guide-marrakech-stands-de-grillades-de-jemaa-el-fna']),

  // Fès
  p('fes-medina-panorama', 'fes', 'Panorama de la médina de Fès', true, true, 'Médina'),
  p('fes-arche-vue-medina', 'fes', 'La médina vue à travers une arche', false, true, 'Médina'),
  p('fes-cour-mosquee', 'fes', "Cour intérieure d'une mosquée", false, true),
  p('fes-riad-porte-sculptee', 'fes', 'Porte sculptée et plante dans un riad', false, true),
  p('fes-tanneries-vue-aerienne', 'fes', "Les cuves des tanneries vues d'en haut", true, false, 'Tanneries Chouara', ['guide-fes-tanneries-chouara']),
  p('fes-tanneries-quartier', 'fes', 'Les tanneries et le quartier autour', true, false, 'Tanneries Chouara', ['guide-fes-tanneries-chouara']),
  p('fes-tanneries-peaux', 'fes', 'Peaux qui sèchent au-dessus des tanneries', true, false, 'Tanneries Chouara', ['guide-fes-tanneries-chouara']),
  p('fes-tanneries', 'fes', 'Les tanneries Chouara', false, false, 'Tanneries Chouara', ['guide-fes-tanneries-chouara']),
  p('fes-porte-nejjarine', 'fes', 'Portail sculpté du musée Nejjarine', false, false, 'Musée Nejjarine', ['guide-fes-musee-nejjarine-des-arts-et-metiers-du-bois']),
  p('fes-qaraouiyine-cour', 'fes', 'Cour de la Qaraouiyine vue sous une arche', false, false, 'Qaraouiyine', ['guide-fes-mosquee-et-universite-al-quaraouiyine']),

  // Chefchaouen
  p('chefchaouen-panorama', 'chefchaouen', 'Chefchaouen au pied des montagnes du Rif', true, true),
  p('chefchaouen-cour-bleue', 'chefchaouen', 'Cour et escalier bleus fleuris', true, true, 'Médina bleue'),
  p('chefchaouen-escaliers-pots', 'chefchaouen', 'Escaliers bleus et pots de fleurs', true, true, 'Médina bleue'),
  p('chefchaouen-mur-pots-de-fleurs', 'chefchaouen', 'Mur bleu couvert de pots de fleurs', true, true, 'Médina bleue'),
  p('chefchaouen-ruelle-escaliers-bleus', 'chefchaouen', 'Ruelle bleue en escaliers', true, true, 'Médina bleue'),
  p('chefchaouen-patio', 'chefchaouen', 'Patio en briques, table de zellige et plantes', true, true),
  p('chefchaouen-escaliers-artisanat', 'chefchaouen', "Escaliers bleus et étals d'artisanat", false, true, 'Médina bleue'),
  p('chefchaouen-porte-ornee', 'chefchaouen', 'Porte ornée dans la médina bleue', false, true, 'Médina bleue'),
  p('chefchaouen-ruelle-bleue', 'chefchaouen', 'Ruelle bleue de la médina', false, true, 'Médina bleue'),
  p('chefchaouen-vue-entre-arbres', 'chefchaouen', 'La ville vue entre les arbres', false, true),
  p('chefchaouen-place-outa-el-hammam', 'chefchaouen', 'La place Outa el-Hammam', true, false, 'Place Outa el-Hammam', ['guide-chefchaouen-place-outa-el-hammam', 'guide-chefchaouen-terrasses-de-la-place-outa-el-hammam']),

  // Agadir
  p('agadir-plage-dromadaire', 'agadir', 'Dromadaire sur la plage', true, true, 'Plage'),
  p('agadir-plage-kasbah', 'agadir', "La plage d'Agadir et la colline de la kasbah", true, true, "Plage d'Agadir", ['guide-agadir-plage-d-agadir']),
  p('agadir-vagues-surf', 'agadir', 'Vagues sur une digue de rochers', true, true),
  p('agadir-vue-baie-depuis-kasbah', 'agadir', "La baie d'Agadir vue de la kasbah", true, true, "Kasbah d'Agadir Oufella", ['guide-agadir-kasbah-d-agadir-oufella']),
  p('agadir-plage-crepuscule', 'agadir', 'Promeneurs sur la plage au crépuscule', false, true, 'Plage'),
  p('agadir-marche-couvert', 'agadir', 'Étals sous un marché couvert', false, true, 'Marché couvert'),
  p('agadir-marina', 'agadir', "Voiliers à la marina d'Agadir", false, false, "Marina d'Agadir", ['guide-agadir-marina-d-agadir']),
  p('agadir-mosquee-mohammed-v-porte', 'agadir', 'Porte sculptée de la mosquée Mohammed V', false, false, 'Mosquée Mohammed V'),
  p('agadir-taghazout-maisons-blanches', 'agadir', 'Maisons blanches au bord de la plage de Taghazout', true, false, 'Taghazout'),
  p('agadir-taghazout-barques', 'agadir', 'Barques bleues dans le village de Taghazout', true, false, 'Taghazout'),

  // Tanger
  p('tanger-vue-baie', 'tanger', 'La baie de Tanger', true, true),
  p('tanger-toits-blancs', 'tanger', 'Toits blancs de la médina', true, true, 'Médina'),
  p('tanger-vue-aerienne-port', 'tanger', 'Tanger et son port vus du ciel', true, true),
  p('tanger-remparts-medina', 'tanger', 'Remparts et maisons blanches de la médina', true, true, 'Médina'),
  p('tanger-medina-ruelle', 'tanger', 'Ruelle blanche de la médina', true, true, 'Médina'),
  p('tanger-facades-palmiers', 'tanger', 'Palmiers devant des immeubles blancs', true, true),
  p('tanger-cap-spartel-phare', 'tanger', 'Le phare du cap Spartel', true, false, 'Cap Spartel', ['guide-tanger-cap-spartel-et-grottes-d-hercule']),
  p('tanger-cap-spartel-falaises', 'tanger', "Falaises du cap Spartel, derrière les grottes d'Hercule", true, false, 'Cap Spartel', ['guide-tanger-cap-spartel-et-grottes-d-hercule']),
  p('tanger-grottes-hercule', 'tanger', "L'ouverture des grottes d'Hercule sur l'océan", false, false, "Grottes d'Hercule", ['guide-tanger-cap-spartel-et-grottes-d-hercule']),

  // Ailleurs au Maroc : décor seulement, avec leur légende
  p('maroc-imsouane-baie', 'maroc', "Baie d'Imsouane vue du ciel", true, false, 'Imsouane'),
  p('maroc-imsouane-plage', 'maroc', "Plage d'Imsouane au pied des falaises", false, false, 'Imsouane'),
  p('maroc-ait-benhaddou', 'maroc', 'Le ksar d\'Aït Benhaddou', true, false, 'Aït Benhaddou'),
  p('maroc-kasbah-palmeraie', 'maroc', "Kasbah en terre au bord d'une palmeraie", true, false),
  p('maroc-oasis-palmeraie', 'maroc', 'Oasis et palmeraie', false, false),
  p('maroc-tinmel-arcades', 'maroc', 'Arcades de la mosquée de Tinmel', false, false, 'Mosquée de Tinmel'),
  p('maroc-route-sinueuse', 'maroc', "Route de montagne dans la région d'Agadir", false, false, "Région d'Agadir"),
  p('maroc-cour-palmiers', 'maroc', 'Cour ocre et palmiers', false, false),
];

function p(nom: string, ville: Ville | 'maroc', alt: string, grande: boolean, pourLaVille: boolean, lieu?: string, lieux: string[] = [], verifie = true): Photo {
  return { nom, ville, alt, grande, pourLaVille, lieu, lieux, verifie };
}

/** Adresse du fichier : version moyenne (1100 px) ou grande (2000 px) quand elle existe. */
export function urlPhoto(photo: Photo, grande = false): string {
  return `images/photos/${photo.nom}${grande && photo.grande ? '-grand' : ''}.webp`;
}

/** Légende d'une photo : « Agadir · Taghazout », « Lisbonne », « Maroc · Imsouane ». */
export function legende(photo: Photo): string {
  const ville = photo.ville === 'maroc' ? 'Maroc' : (DESTINATIONS[photo.ville] ?? photo.ville);
  return photo.lieu ? `${ville} · ${photo.lieu}` : ville;
}

/** Même graine → même photo : une carte de voyage garde sa photo d'un affichage à l'autre. */
function choisir<T>(liste: T[], graine: number): T | null {
  return liste.length ? liste[Math.abs(graine) % liste.length] : null;
}

/** Photos qui peuvent représenter une ville sans légende ; grandeSeulement pour un bandeau pleine largeur. */
export function photosDeVille(ville: string, grandeSeulement = false): Photo[] {
  return PHOTOS.filter((ph) => ph.ville === ville && ph.pourLaVille && ph.verifie && (!grandeSeulement || ph.grande));
}

/** Photo d'une ville pour une carte ou un bandeau ; la graine (ex. l'id du voyage) varie la photo. */
export function photoVille(ville: string, graine = 0, grandeSeulement = false): Photo | null {
  return choisir(photosDeVille(ville, grandeSeulement), graine);
}

/** Alterne les villes : une photo de chacune, puis la suivante de chacune, etc. */
function alterner(villes: string[], filtre: (ph: Photo) => boolean): Photo[] {
  const parVille = villes.map((v) => {
    const liste = PHOTOS.filter((ph) => ph.ville === v && ph.verifie && filtre(ph));
    return [...liste.filter((ph) => ph.pourLaVille), ...liste.filter((ph) => !ph.pourLaVille)]; // → vues générales d'abord
  });
  const resultat: Photo[] = [];
  for (let i = 0; parVille.some((l) => i < l.length); i++) {
    for (const liste of parVille) if (i < liste.length) resultat.push(liste[i]);
  }
  return resultat;
}

/** Fait commencer une liste plus loin (les premières photos passent à la fin). */
function decaler<T>(liste: T[], decalage: number): T[] {
  const d = liste.length ? decalage % liste.length : 0;
  return [...liste.slice(d), ...liste.slice(0, d)];
}

/**
 * Photos d'un carrousel pleine largeur (versions grandes), légendées, en alternant les villes données.
 * `decalage` évite de commencer par la même photo qu'une carte affichée juste à côté.
 */
export function photosCarrousel(villes: string[], maximum = 12, decalage = 0): Photo[] {
  return decaler(alterner([...new Set(villes)], (ph) => ph.grande).slice(0, maximum), decalage);
}

/** Photos d'une galerie (toutes tailles), légendées, en alternant les villes données. */
export function photosGalerie(villes: string[], maximum = 16, decalage = 0): Photo[] {
  return decaler(alterner([...new Set(villes)], () => true).slice(0, maximum), decalage);
}

/**
 * Photo d'un jour d'itinéraire : d'abord un lieu cité par une étape du jour, sinon une photo générale de la
 * ville (jamais celle d'un autre lieu précis). `dejaVues` évite de montrer deux fois la même photo.
 */
export function photoJour(ville: string, passageIds: string[], dejaVues: Set<string> = new Set()): Photo | null {
  const duLieu = PHOTOS.filter((ph) => ph.verifie && ph.lieux?.some((l) => passageIds.includes(l)));
  const lieu = duLieu.find((ph) => !dejaVues.has(ph.nom)) ?? null;
  const photo = lieu ?? photosDeVille(ville).find((ph) => !dejaVues.has(ph.nom)) ?? null;
  if (photo) dejaVues.add(photo.nom);
  return photo;
}

/** Visuels de l'écran de connexion : deux vues larges par ville, en fondu. */
export const PHOTOS_CONNEXION: Photo[] = photosCarrousel(VILLES, 12);
