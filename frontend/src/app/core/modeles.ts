/** Types partagés par les écrans : copies TypeScript de shared/schemas.py et des formats de l'API (plan, section 3.5). */

export type Role = 'voyageur' | 'conseiller' | 'admin';

export interface UtilisateurCourant {
  id: number;
  email: string;
  nom: string;
  role: Role;
}

export interface Connexion {
  access_token: string;
  token_type: string;
  utilisateur: UtilisateurCourant;
}

/** Corps de POST /api/auth/inscription. */
export interface Inscription {
  nom: string;
  email: string;
  telephone: string;
  genre: 'femme' | 'homme' | 'non_precise';
  date_naissance: string; // → AAAA-MM-JJ
  mot_de_passe: string;
}

export interface Source {
  document_id: string;
  titre: string;
  page?: number | null;
  section?: string | null;
}

export interface Etape {
  ordre: number;
  lieu: string;
  activite: string;
  duree: string;
  cout_estime_mad?: number | null; // → prix indicatif du guide, pas un tarif réservable
  passage_id: string;
  source: Source;
}

export interface JourItineraire {
  jour: number;
  etapes: Etape[];
}

export interface Itineraire {
  destination: string;
  jours: JourItineraire[];
  avertissements: string[];
}

export type TypeOffre = 'hebergement' | 'transport' | 'activite';

export interface Reservation {
  reference: string;
  voyage_id?: number | null;
  reference_offre?: string;
  destination?: string;
  type_offre: TypeOffre;
  titre: string;
  date_debut: string;
  date_fin: string;
  nb_voyageurs: number;
  montant_mad: number;
  frais_annulation_mad?: number | null;
  statut: string; // → confirmee | annulee
}

export interface Voyage {
  id: number;
  titre: string;
  destination: string;
  voyageur?: string; // → nom du voyageur (utile au conseiller)
  date_debut: string;
  date_fin: string;
  nb_voyageurs: number;
  budget_mad: number | null; // → null : pas de budget fixé
  itineraire: Itineraire | null; // → contrat : le premier itinéraire
  itineraires?: Itineraire[]; // → tous, un par destination (ex. Fès puis Chefchaouen)
  reservations: Reservation[];
  cout_total_mad: number;
}

export interface DocumentCorpus {
  id: number;
  document_id: string;
  titre: string;
  fichier: string;
  format: string;
  type_doc: string;
  destination: string;
  theme: string;
  version: number;
  date_maj: string;
  actif: boolean;
  nb_fragments: number;
  importe_le: string;
}

export interface Compte {
  id: number;
  email: string;
  nom: string;
  role: Role;
  actif: boolean;
  cree_le: string;
}

export interface EntreeJournal {
  id: number;
  horodatage: string;
  utilisateur_id: number;
  conversation_id: number;
  outil: string;
  parametres: Record<string, unknown>;
  resume_resultat: string;
  statut: string; // → succes | erreur | refuse
}

/** Forme commune des erreurs de l'API (backend/core/erreurs.py). */
export interface ErreurApi {
  detail: string;
  code: string;
  erreurs?: { champ: string; message: string }[];
}
