import { HttpClient } from '@angular/common/http';
import { inject, Injectable } from '@angular/core';
import { Observable } from 'rxjs';
import { CONFIG } from '../core/config';
import { DocumentCorpus } from '../core/modeles';

export interface ImportDocument {
  fichier: File;
  titre: string;
  type_doc: string;
  destination: string;
  theme: string;
  version: number;
  date_maj: string;
  remplace: string | null;
}

/** Documents du corpus (API de A, toujours réelle). */
@Injectable({ providedIn: 'root' })
export class DocumentsService {
  private http = inject(HttpClient);
  private url = `${CONFIG.apiUrl}/documents`;

  lister(): Observable<DocumentCorpus[]> {
    return this.http.get<DocumentCorpus[]>(this.url);
  }

  importer(donnees: ImportDocument): Observable<DocumentCorpus> {
    const formulaire = new FormData(); // → multipart : le fichier et ses métadonnées
    formulaire.append('fichier', donnees.fichier);
    formulaire.append('titre', donnees.titre);
    formulaire.append('type_doc', donnees.type_doc);
    formulaire.append('destination', donnees.destination);
    formulaire.append('theme', donnees.theme);
    formulaire.append('version', String(donnees.version));
    if (donnees.date_maj) formulaire.append('date_maj', donnees.date_maj);
    if (donnees.remplace) formulaire.append('remplace', donnees.remplace);
    return this.http.post<DocumentCorpus>(this.url, formulaire);
  }

  modifier(documentId: string, champs: Partial<Pick<DocumentCorpus, 'actif' | 'version' | 'titre' | 'theme' | 'date_maj'>>): Observable<DocumentCorpus> {
    return this.http.patch<DocumentCorpus>(`${this.url}/${documentId}`, champs);
  }

  reindexer(): Observable<{ nb_documents: number; nb_fragments: number }> {
    return this.http.post<{ nb_documents: number; nb_fragments: number }>(`${this.url}/reindexer`, {});
  }
}
