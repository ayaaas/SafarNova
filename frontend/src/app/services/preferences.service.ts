import { HttpClient } from '@angular/common/http';
import { inject, Injectable } from '@angular/core';
import { Observable } from 'rxjs';
import { CONFIG } from '../core/config';

export interface PreferencesVoyageur {
  ville_depart: string;
  centres_interet: string[];
  rythme: 'calme' | 'modere' | 'soutenu';
  mobilite_reduite: boolean;
  composition_groupe: string | null;
  budget_max_mad: number | null;
}

@Injectable({ providedIn: 'root' })
export class PreferencesService {
  private http = inject(HttpClient);
  private url = `${CONFIG.apiUrl}/preferences`;

  lire(): Observable<PreferencesVoyageur> {
    return this.http.get<PreferencesVoyageur>(this.url);
  }

  enregistrer(preferences: PreferencesVoyageur): Observable<PreferencesVoyageur> {
    return this.http.put<PreferencesVoyageur>(this.url, preferences);
  }
}
