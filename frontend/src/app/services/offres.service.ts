import { HttpClient } from '@angular/common/http';
import { inject, Injectable } from '@angular/core';
import { Observable } from 'rxjs';
import { CONFIG } from '../core/config';
import { TypeOffre } from '../core/modeles';

export interface RechercheOffres {
  type_offre: TypeOffre;
  destination: string;
  date_debut: string;
  date_fin: string;
  nb_voyageurs: number;
  prix_max: number | null;
}

export interface OffreTrouvee {
  reference: string;
  type_offre: TypeOffre;
  titre: string;
  destination: string;
  tarif_mad: number;
  unite: 'nuit' | 'personne';
  capacite_restante: number;
  disponible: boolean;
}

export interface OffreCatalogue {
  reference: string;
  type_offre: TypeOffre;
  destination: string;
  titre: string;
  description: string;
  tarif_mad: number;
  unite: 'nuit' | 'personne';
  capacite: number;
  personnes_max: number | null;
  accessible_pmr: boolean;
  actif: boolean;
}

export type NouvelleOffre = Omit<OffreCatalogue, 'reference' | 'unite' | 'actif'>;

export interface ReservationCreee {
  reference_reservation: string;
  statut: string;
  montant_mad: number;
}

/** Offres de l'agence : recherche et réservation (voyageur), catalogue (conseiller). */
@Injectable({ providedIn: 'root' })
export class OffresService {
  private http = inject(HttpClient);
  private url = `${CONFIG.apiUrl}/offres`;

  rechercher(criteres: RechercheOffres): Observable<OffreTrouvee[]> {
    const { prix_max, ...params } = criteres;
    return this.http.get<OffreTrouvee[]>(this.url, { params: prix_max === null ? params : { ...params, prix_max } });
  }

  reserver(reference: string, dateDebut: string, dateFin: string, nbVoyageurs: number): Observable<ReservationCreee> {
    return this.http.post<ReservationCreee>(`${CONFIG.apiUrl}/reservations`, {
      reference_offre: reference, date_debut: dateDebut, date_fin: dateFin, nb_voyageurs: nbVoyageurs,
    });
  }

  catalogue(): Observable<OffreCatalogue[]> {
    return this.http.get<OffreCatalogue[]>(`${this.url}/catalogue`);
  }

  creer(offre: NouvelleOffre): Observable<OffreCatalogue> {
    return this.http.post<OffreCatalogue>(this.url, offre);
  }

  modifier(reference: string, champs: Partial<Pick<OffreCatalogue, 'tarif_mad' | 'capacite' | 'actif'>>): Observable<OffreCatalogue> {
    return this.http.patch<OffreCatalogue>(`${this.url}/${reference}`, champs);
  }
}
