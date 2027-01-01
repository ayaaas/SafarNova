/** Libellés affichés pour les identifiants du contrat (plan, section 3.2). */

export const DESTINATIONS: Partial<Record<string, string>> = {
  lisbonne: 'Lisbonne',
  marrakech: 'Marrakech',
  fes: 'Fès',
  agadir: 'Agadir',
  tanger: 'Tanger',
  chefchaouen: 'Chefchaouen',
  toutes: 'Toutes',
};

export const TYPES_DOC: Partial<Record<string, string>> = {
  guide_destination: 'Guide de destination',
  guide_thematique: 'Guide thématique',
  conditions: 'Conditions',
  pratique: 'Pratique',
};

export const TYPES_OFFRE: Partial<Record<string, { libelle: string; icone: string }>> = {
  hebergement: { libelle: 'Hébergement', icone: 'hotel' },
  transport: { libelle: 'Transport', icone: 'flight' },
  activite: { libelle: 'Activité', icone: 'local_activity' },
};

export const ROLES: Partial<Record<string, string>> = { voyageur: 'Voyageur', conseiller: 'Conseiller', admin: 'Administrateur' };

/** Statut → libellé et classe de pastille (voir .pastille dans styles.scss). */
export const STATUTS: Record<string, { libelle: string; classe: string }> = {
  confirmee: { libelle: 'Confirmée', classe: 'succes' },
  en_attente: { libelle: 'En attente', classe: 'alerte' },
  annulee: { libelle: 'Annulée', classe: 'neutre' },
  succes: { libelle: 'Succès', classe: 'succes' },
  erreur: { libelle: 'Erreur', classe: 'erreur' },
  refuse: { libelle: 'Refusé', classe: 'alerte' },
};

export function libelle(table: Partial<Record<string, string>>, cle: string): string {
  return table[cle] ?? cle;
}

export function statut(cle: string): { libelle: string; classe: string } {
  return STATUTS[cle] ?? { libelle: cle, classe: 'neutre' };
}
