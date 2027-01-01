import { HttpClient } from '@angular/common/http';
import { inject, Injectable } from '@angular/core';
import { delay, forkJoin, Observable, of, switchMap, throwError } from 'rxjs';
import { AuthService } from '../core/auth.service';
import { CONFIG } from '../core/config';
import { Voyage } from '../core/modeles';
import { VOYAGES } from './donnees-fictives';

/** Voyages (API de B : GET /api/voyages et /api/voyages/{id}) ; données fictives tant que useMocks vaut true. */
@Injectable({ providedIn: 'root' })
export class VoyagesService {
  private http = inject(HttpClient);
  private auth = inject(AuthService);

  /** La liste de B ne renvoie qu'un résumé : on lit ensuite chaque dossier pour afficher itinéraire et réservations. */
  lister(): Observable<Voyage[]> {
    if (!CONFIG.useMocks) {
      return this.http.get<Voyage[]>(`${CONFIG.apiUrl}/voyages`).pipe(
        switchMap((resumes) => (resumes.length ? forkJoin(resumes.map((v) => this.obtenir(v.id))) : of([]))),
      );
    }
    return of(this.visibles()).pipe(delay(250)); // → petit délai pour voir l'état de chargement
  }

  obtenir(id: number): Observable<Voyage> {
    if (!CONFIG.useMocks) return this.http.get<Voyage>(`${CONFIG.apiUrl}/voyages/${id}`);
    const voyage = this.visibles().find((v) => v.id === id);
    return voyage ? of(voyage).pipe(delay(250)) : throwError(() => new Error('introuvable')).pipe(delay(250));
  }

  /** Même règle que le backend de B : un voyageur ne voit que ses voyages, un conseiller les voit tous. */
  private visibles(): Voyage[] {
    const utilisateur = this.auth.utilisateur();
    return VOYAGES.filter((v) => utilisateur?.role === 'conseiller' || v.proprietaire === utilisateur?.id).map(
      ({ proprietaire, ...voyage }) => voyage,
    );
  }
}


