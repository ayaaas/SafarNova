import { HttpErrorResponse, HttpInterceptorFn } from '@angular/common/http';
import { inject } from '@angular/core';
import { catchError, throwError } from 'rxjs';
import { AuthService } from './auth.service';
import { CONFIG } from './config';

/** Ajoute « Authorization: Bearer <jeton> » aux appels de l'API ; une réponse 401 ferme la session. */
export const authInterceptor: HttpInterceptorFn = (requete, suivant) => {
  const auth = inject(AuthService);
  const jeton = auth.jeton();
  const versApi = requete.url.startsWith(CONFIG.apiUrl);
  const envoyee = versApi && jeton ? requete.clone({ setHeaders: { Authorization: `Bearer ${jeton}` } }) : requete;

  return suivant(envoyee).pipe(
    catchError((erreur: unknown) => {
      const connexion = requete.url.endsWith('/auth/login'); // → un mauvais mot de passe n'est pas une session expirée
      if (versApi && !connexion && erreur instanceof HttpErrorResponse && erreur.status === 401 && auth.jeton()) {
        auth.deconnecter(true);
      }
      return throwError(() => erreur);
    }),
  );
};
