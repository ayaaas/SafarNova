/**
 * Données fictives utilisées tant que CONFIG.useMocks vaut true (l'API de B n'est pas encore branchée).
 * Elles reprennent exactement les formats du plan (section 3.5) et de vrais passage_id du corpus :
 * à l'intégration, les mêmes écrans affichent les données de B sans aucune modification.
 */
import { EntreeJournal, Etape, Itineraire, Voyage } from '../core/modeles';

const PRIX = "Les coûts estimés sont les prix indicatifs des guides, pas des tarifs réservables : les offres et les disponibilités sont celles de l'agence.";
const PMR = "L'accessibilité est indiquée à titre indicatif : vérifiez-la auprès de chaque site.";

/** Date au format AAAA-MM-JJ, décalée de `jours` par rapport à aujourd'hui (comme le seed de B). */
function dansJours(jours: number): string {
  const date = new Date();
  date.setDate(date.getDate() + jours);
  const deux = (n: number) => String(n).padStart(2, '0');
  return `${date.getFullYear()}-${deux(date.getMonth() + 1)}-${deux(date.getDate())}`; // → date locale, sans décalage UTC
}

/** Étape construite à partir d'un lieu du guide : [passage_id, lieu, activité, durée, coût, page]. */
function etape(guide: string, titreGuide: string, ordre: number, [id, lieu, activite, duree, cout, page]: [string, string, string, string, number, number]): Etape {
  return {
    ordre, lieu, activite, duree, cout_estime_mad: cout,
    passage_id: `${guide}-${id}`,
    source: { document_id: guide, titre: titreGuide, page, section: `Lieu : ${lieu}` },
  };
}

function jours(guide: string, titreGuide: string, programme: [string, string, string, string, number, number][][]) {
  return programme.map((lieux, i) => ({ jour: i + 1, etapes: lieux.map((l, j) => etape(guide, titreGuide, j + 1, l)) }));
}

const LISBONNE: Itineraire = {
  destination: 'lisbonne',
  jours: jours('guide-lisbonne', 'Guide de Lisbonne', [
    [['mosteiro-dos-jeronimos', 'Mosteiro dos Jerónimos', 'Visite du monastère', '1 h 30', 190, 5],
     ['padrao-dos-descobrimentos', 'Padrão dos Descobrimentos', 'Découverte du monument', '45 min', 110, 5],
     ['time-out-market', 'Time Out Market', 'Déjeuner gastronomique', '1 h 30', 180, 12]],
    [['se-de-lisboa', 'Sé de Lisboa', 'Visite de la cathédrale', '45 min', 50, 8],
     ['miradouro-de-santa-luzia', 'Miradouro de Santa Luzia', 'Panorama sur l\'Alfama', '30 min', 0, 9],
     ['cervejaria-ramiro', 'Cervejaria Ramiro', 'Dîner fruits de mer', '1 h 30', 450, 12]],
    [['elevador-de-santa-justa', 'Elevador de Santa Justa', 'Montée panoramique', '30 min', 70, 7],
     ['praca-do-comercio-et-arco-da-rua-augusta', 'Praça do Comércio et Arco da Rua Augusta', 'Visite architecturale', '1 h', 50, 7],
     ['convento-do-carmo', 'Convento do Carmo', 'Exploration du couvent', '1 h', 80, 10]],
    [['oceanario-de-lisboa', 'Oceanário de Lisboa', 'Visite de l\'aquarium', '2 h 30', 270, 13],
     ['gare-do-oriente', 'Gare do Oriente', 'Architecture de Calatrava', '30 min', 0, 13]],
  ]),
  avertissements: [PRIX],
};

const FES: Itineraire = {
  destination: 'fes',
  jours: jours('guide-fes', 'Guide de Fès', [
      [['bab-boujloud', 'Bab Boujloud', 'Entrée de la médina', '20 min', 0, 4],
       ['medersa-bou-inania', 'Médersa Bou Inania', 'Visite de la médersa', '45 min', 20, 4],
       ['musee-batha', 'Musée Batha', 'Arts et jardin andalou', '1 h 30', 30, 8]],
      [['dar-el-makhzen-les-portes-du-palais-royal', 'Dar el-Makhzen, les portes du palais royal', 'Portes du palais', '20 min', 0, 9],
       ['jardin-jnan-sbil', 'Jardin Jnan Sbil', 'Promenade au jardin', '1 h', 0, 10],
       ['potiers-et-zelligeurs-d-ain-nokbi', "Potiers et zelligeurs d'Aïn Nokbi", 'Ateliers d\'artisans', '1 h 30', 0, 8]],
  ]),
  avertissements: [PRIX, PMR],
};

const CHEFCHAOUEN: Itineraire = {
  destination: 'chefchaouen',
  jours: jours('guide-chefchaouen', 'Guide de Chefchaouen', [
      [['place-outa-el-hammam', 'Place Outa el-Hammam', 'Découverte de la place', '1 h', 0, 3],
       ['kasbah-et-musee-ethnographique', 'Kasbah et musée ethnographique', 'Visite de la kasbah', '1 h', 60, 4],
       ['cuisine-du-rif-et-fromage-de-chevre', 'Cuisine du Rif et fromage de chèvre', 'Déjeuner local', '45 min', 80, 8]],
      [['bab-el-ain', 'Bab el-Aïn', 'Porte de la médina', '15 min', 0, 6],
       ['ras-el-ma', 'Ras el-Ma', 'Pause au bord de l\'eau', '45 min', 0, 6]],
  ]),
  avertissements: [PRIX, PMR],
};

/** Voyages fictifs ; `proprietaire` reproduit le contrôle d'accès de B (un voyageur ne voit que les siens). */
export const VOYAGES: (Voyage & { proprietaire: number })[] = [
  {
    id: 1, proprietaire: 1, voyageur: 'Anas El Idrissi', titre: 'Lisbonne — 4 jours', destination: 'lisbonne',
    date_debut: dansJours(30), date_fin: dansJours(33), nb_voyageurs: 2, budget_mad: 9000,
    itineraire: LISBONNE,
    itineraires: [LISBONNE],
    reservations: [
      { reference: 'RSV-3001', type_offre: 'hebergement', titre: 'Hôtel Alfama', date_debut: dansJours(30), date_fin: dansJours(33), nb_voyageurs: 2, montant_mad: 2700, statut: 'confirmee' },
      { reference: 'RSV-3002', type_offre: 'transport', titre: 'Vol Casablanca – Lisbonne', date_debut: dansJours(30), date_fin: dansJours(33), nb_voyageurs: 2, montant_mad: 3900, statut: 'confirmee' },
      { reference: 'RSV-3003', type_offre: 'activite', titre: 'Visite guidée de Belém', date_debut: dansJours(31), date_fin: dansJours(31), nb_voyageurs: 2, montant_mad: 700, statut: 'confirmee' },
    ],
    cout_total_mad: 7300,
  },
  {
    id: 2, proprietaire: 1, voyageur: 'Anas El Idrissi', titre: 'Marrakech — week-end', destination: 'marrakech',
    date_debut: dansJours(45), date_fin: dansJours(47), nb_voyageurs: 2, budget_mad: 3000,
    itineraire: null,
    reservations: [
      { reference: 'RSV-3017', type_offre: 'activite', titre: 'Atelier de cuisine marocaine', date_debut: dansJours(46), date_fin: dansJours(46), nb_voyageurs: 2, montant_mad: 600, statut: 'confirmee' },
    ],
    cout_total_mad: 600,
  },
  {
    id: 3, proprietaire: 2, voyageur: 'Hind Benjelloun', titre: 'Agadir — 3 nuits', destination: 'agadir',
    date_debut: dansJours(3), date_fin: dansJours(6), nb_voyageurs: 2, budget_mad: 4000,
    itineraire: null,
    reservations: [
      { reference: 'RSV-3012', type_offre: 'hebergement', titre: 'Hôtel Atlantique Agadir', date_debut: dansJours(3), date_fin: dansJours(6), nb_voyageurs: 2, montant_mad: 2700, statut: 'confirmee' },
    ],
    cout_total_mad: 2700,
  },
  {
    id: 4, proprietaire: 3, voyageur: 'Karim Bennani', titre: 'Fès et Chefchaouen en douceur', destination: 'fes',
    date_debut: dansJours(20), date_fin: dansJours(23), nb_voyageurs: 4, budget_mad: 4500,
    itineraire: FES,
    itineraires: [FES, CHEFCHAOUEN],
    reservations: [
      { reference: 'RSV-3020', type_offre: 'hebergement', titre: 'Riad de plain-pied à Fès', date_debut: dansJours(20), date_fin: dansJours(22), nb_voyageurs: 4, montant_mad: 1600, statut: 'confirmee' },
      { reference: 'RSV-3021', type_offre: 'transport', titre: 'Minibus Fès – Chefchaouen', date_debut: dansJours(22), date_fin: dansJours(22), nb_voyageurs: 4, montant_mad: 800, statut: 'confirmee' },
      { reference: 'RSV-3022', type_offre: 'hebergement', titre: "Maison d'hôtes à Chefchaouen", date_debut: dansJours(22), date_fin: dansJours(23), nb_voyageurs: 4, montant_mad: 700, statut: 'confirmee' },
      { reference: 'RSV-3019', type_offre: 'activite', titre: 'Randonnée aux cascades d\'Akchour', date_debut: dansJours(23), date_fin: dansJours(23), nb_voyageurs: 4, montant_mad: 400, statut: 'annulee' },
    ],
    cout_total_mad: 3100,
  },
];

/** Horodatage ISO situé `minutes` avant maintenant. */
function ilYa(minutes: number): string {
  return new Date(Date.now() - minutes * 60_000).toISOString().slice(0, 19);
}

export const JOURNAL: EntreeJournal[] = [
  { id: 1, horodatage: ilYa(2900), utilisateur_id: 1, conversation_id: 1, outil: 'rechercher_documents', parametres: { question: 'Que voir à Lisbonne ?', filtres: { destination: 'lisbonne' } }, resume_resultat: '5 passages du Guide de Lisbonne', statut: 'succes' },
  { id: 2, horodatage: ilYa(2898), utilisateur_id: 1, conversation_id: 1, outil: 'generer_itineraire', parametres: { destination: 'lisbonne', nb_jours: 4 }, resume_resultat: 'Itinéraire de 4 jours, 11 étapes sourcées', statut: 'succes' },
  { id: 3, horodatage: ilYa(2895), utilisateur_id: 1, conversation_id: 1, outil: 'rechercher_offres', parametres: { type_offre: 'hebergement', destination: 'lisbonne', nb_voyageurs: 2, prix_max: 1000 }, resume_resultat: '3 offres trouvées', statut: 'succes' },
  { id: 4, horodatage: ilYa(2893), utilisateur_id: 1, conversation_id: 1, outil: 'calculer_budget_voyage', parametres: { offres: ['OFF-1001', 'OFF-1012', 'OFF-1030'], nb_voyageurs: 2 }, resume_resultat: 'Total 7 300 MAD, écart +1 700 MAD', statut: 'succes' },
  { id: 5, horodatage: ilYa(2890), utilisateur_id: 1, conversation_id: 1, outil: 'gerer_reservation', parametres: { operation: 'creer', reference_offre: 'OFF-1001', nb_voyageurs: 2 }, resume_resultat: 'RSV-3001 créée après confirmation', statut: 'succes' },
  { id: 6, horodatage: ilYa(1500), utilisateur_id: 2, conversation_id: 2, outil: 'consulter_voyages', parametres: { rubrique: 'reservations' }, resume_resultat: '1 réservation : RSV-3012', statut: 'succes' },
  { id: 7, horodatage: ilYa(1498), utilisateur_id: 2, conversation_id: 2, outil: 'calculer_frais_annulation', parametres: { reference_reservation: 'RSV-3012' }, resume_resultat: 'Frais de 540 MAD (20 %, départ dans 3 jours)', statut: 'succes' },
  { id: 8, horodatage: ilYa(1496), utilisateur_id: 2, conversation_id: 2, outil: 'gerer_reservation', parametres: { operation: 'annuler', reference_reservation: 'RSV-3012' }, resume_resultat: 'Annulation refusée par le voyageur : aucune modification', statut: 'refuse' },
  { id: 9, horodatage: ilYa(600), utilisateur_id: 3, conversation_id: 3, outil: 'rechercher_offres', parametres: { type_offre: 'hebergement', destination: 'chefchaouen', nb_voyageurs: 4 }, resume_resultat: 'OFFRE_COMPLETE : la maison d\'hôtes est complète à ces dates', statut: 'erreur' },
  { id: 10, horodatage: ilYa(20), utilisateur_id: 4, conversation_id: 4, outil: 'gerer_reservation', parametres: { operation: 'creer', reference_offre: 'OFF-1040', date_debut: dansJours(12), date_fin: dansJours(10) }, resume_resultat: 'DATES_INVALIDES : la date de retour précède le départ', statut: 'erreur' },
];
