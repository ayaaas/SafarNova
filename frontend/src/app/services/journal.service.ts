import { HttpClient } from '@angular/common/http';
import { inject, Injectable } from '@angular/core';
import { delay, Observable, of } from 'rxjs';
import { CONFIG } from '../core/config';
import { EntreeJournal } from '../core/modeles';
import { JOURNAL } from './donnees-fictives';

/** Journal des appels d'outils de l'agent (API de B : GET /api/admin/journal-agent). */
@Injectable({ providedIn: 'root' })
export class JournalService {
  private http = inject(HttpClient);

  lister(): Observable<EntreeJournal[]> {
    if (!CONFIG.useMocks) return this.http.get<EntreeJournal[]>(`${CONFIG.apiUrl}/admin/journal-agent`);
    return of([...JOURNAL].reverse()).pipe(delay(250)); // → du plus récent au plus ancien
  }
}
