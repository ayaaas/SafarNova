import { inject } from '@angular/core';
import { CanActivateFn, Router } from '@angular/router';
import { AuthService } from './auth.service';
import { Role } from './modeles';

/** Autorise la route aux rôles donnés ; sinon renvoie vers la connexion ou vers l'accueil du rôle. */
export function roleGuard(...roles: Role[]): CanActivateFn {
  return (_route, etat) => {
    const auth = inject(AuthService);
    const router = inject(Router);
    if (!auth.connecte()) return router.createUrlTree(['/connexion'], { queryParams: { retour: etat.url } });
    if (roles.length && !auth.aLeRole(...roles)) return router.createUrlTree([auth.accueil()]);
    return true;
  };
}

/** Page de connexion : un utilisateur déjà connecté va directement à son accueil. */
export const inviteGuard: CanActivateFn = () => {
  const auth = inject(AuthService);
  return auth.connecte() ? inject(Router).createUrlTree([auth.accueil()]) : true;
};

/** Racine du site : redirige vers l'accueil du rôle ou vers la connexion. */
export const accueilGuard: CanActivateFn = () => {
  const auth = inject(AuthService);
  return inject(Router).createUrlTree([auth.connecte() ? auth.accueil() : '/connexion']);
};
