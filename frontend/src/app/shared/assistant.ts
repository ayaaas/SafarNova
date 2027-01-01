/** Exemples de demandes à l'assistant, partagés par l'écran Assistant, le bouton flottant et le tableau de bord. */
export const EXEMPLES_ASSISTANT: { texte: string; icone: string }[] = [
  { texte: 'Prépare-moi trois jours à Lisbonne', icone: 'route' },
  { texte: 'Organise-moi un week-end', icone: 'weekend' },
  { texte: 'Montre-moi mes réservations', icone: 'confirmation_number' },
  { texte: 'Quelles sont les conditions d’annulation\u00a0?', icone: 'policy' }, // → espace insécable avant « ? »
];

/** Ce que fait l'assistant (outils de l'agent, voir backend/agent), dit simplement. */
export const CAPACITES_ASSISTANT: { titre: string; texte: string; icone: string }[] = [
  { titre: 'Un itinéraire sourcé', texte: 'Chaque visite vient d’un guide de l’agence, cité avec sa page.', icone: 'menu_book' },
  { titre: 'Les offres à vos dates', texte: 'Hébergements, transports et activités avec les places restantes.', icone: 'travel_explore' },
  { titre: 'Rien sans votre accord', texte: 'Réserver, modifier ou annuler demande toujours votre confirmation.', icone: 'verified_user' },
];
