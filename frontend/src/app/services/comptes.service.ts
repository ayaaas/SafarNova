import { HttpClient } from '@angular/common/http';
import { inject, Injectable } from '@angular/core';
import { Observable } from 'rxjs';
import { CONFIG } from '../core/config';
import { Compte, Role } from '../core/modeles';

/** Comptes utilisateurs (API de A, toujours réelle, réservée à l'admin). */
@Injectable({ providedIn: 'root' })
export class ComptesService {
  private http = inject(HttpClient);
  private url = `${CONFIG.apiUrl}/admin/utilisateurs`;

  lister(): Observable<Compte[]> {
    return this.http.get<Compte[]>(this.url);
  }

  creer(compte: { email: string; nom: string; role: Role; mot_de_passe: string }): Observable<Compte> {
    return this.http.post<Compte>(this.url, compte);
  }

  modifier(id: number, champs: { nom?: string; role?: Role; actif?: boolean; mot_de_passe?: string }): Observable<Compte> {
    return this.http.patch<Compte>(`${this.url}/${id}`, champs);
  }
}
