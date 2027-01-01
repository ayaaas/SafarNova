import { HttpErrorResponse } from '@angular/common/http';
import { ErreurApi } from './modeles';

/** Message lisible à afficher pour n'importe quelle erreur HTTP. */
export function messageErreur(erreur: unknown): string {
  if (erreur instanceof HttpErrorResponse) {
    if (erreur.status === 0) return 'Le serveur ne répond pas : vérifiez que le backend est lancé (port 8000).';
    const corps = erreur.error as Partial<ErreurApi> | null;
    if (corps?.erreurs?.length) {
      return `${corps.detail} (${corps.erreurs.map((e) => e.champ).join(', ')})`;
    }
    if (typeof corps?.detail === 'string') return corps.detail;
    return `Erreur ${erreur.status}`;
  }
  return 'Une erreur inattendue est survenue.';
}
