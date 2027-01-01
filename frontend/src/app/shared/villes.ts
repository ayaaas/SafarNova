/**
 * Présentation courte de chaque ville, affichée sous « Réserver à … » (écran Réserver).
 * Texte original de l'équipe, d'après les guides de l'agence (corpus/sources).
 */
export const PRESENTATION_VILLES: Partial<Record<string, string>> = {
  lisbonne: "Lisbonne s'étage sur ses collines au bord du Tage : tramways jaunes qui grimpent vers l'Alfama, façades d'azulejos, belvédères au coucher du soleil. Elle se découvre à pied et en tram.",
  marrakech: "Fondée au XIe siècle, la ville ocre a donné son nom au Maroc. Autour de la place Jemaa el-Fna, les souks, les palais et les riads cachés derrière leurs murs, avec les sommets de l'Atlas à l'horizon.",
  fes: "La plus ancienne des villes impériales, capitale spirituelle et artisanale du Maroc. Sa médina, Fès el-Bali, classée au patrimoine mondial de l'UNESCO, est un labyrinthe sans voitures où les artisans travaillent encore par quartiers de métiers.",
  chefchaouen: "Au pied des montagnes du Rif, une petite médina aux murs peints de toutes les nuances de bleu. Ruelles en pente, portes colorées et terrasses face à la montagne : une ville pour ralentir.",
  tanger: "Face au détroit de Gibraltar, Tanger a longtemps accueilli diplomates, écrivains et artistes. De la kasbah perchée au-dessus de la mer à la corniche, jusqu'au cap Spartel où l'Atlantique rejoint la Méditerranée.",
  agadir: "Au bord de l'Atlantique, au pied de l'Anti-Atlas : une longue baie de sable, une corniche plate pour se promener et un climat doux toute l'année. Plus au nord, les villages de surfeurs de Taghazout.",
};

/** Ce que l'agence propose, ajouté après la présentation de la ville. */
export const OFFRE_AGENCE = "Avec Safarnova, trouvez l'hébergement, le transport et les activités qui correspondent à vos dates, avec les places encore disponibles.";
