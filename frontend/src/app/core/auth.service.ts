import { HttpClient } from '@angular/common/http';
import { computed, inject, Injectable, signal } from '@angular/core';
import { Router } from '@angular/router';
import { firstValueFrom, Observable, tap } from 'rxjs';
import { CONFIG } from './config';
import { Connexion, Inscription, Role, UtilisateurCourant } from './modeles';
import { ecrire, lire } from './stockage';

const CLE_JETON = 'safarnova.jeton';
const CLE_UTILISATEUR = 'safarnova.utilisateur';

/** Session de l'utilisateur : jeton JWT et profil, conservés entre deux rechargements de page. */
@Injectable({ providedIn: 'root' })
export class AuthService {
  private http = inject(HttpClient);
  private router = inject(Router);

  readonly jeton = signal<string | null>(lire(CLE_JETON));
  readonly utilisateur = signal<UtilisateurCourant | null>(this.utilisateurEnregistre());
  readonly connecte = computed(() => this.jeton() !== null && this.utilisateur() !== null);

  connecter(email: string, motDePasse: string): Observable<Connexion> {
    return this.http
      .post<Connexion>(`${CONFIG.apiUrl}/auth/login`, { email, mot_de_passe: motDePasse })
      .pipe(tap((reponse) => this.enregistrer(reponse.access_token, reponse.utilisateur)));
  }

  /** Crée un compte voyageur ; la réponse connecte directement. */
  inscrire(donnees: Inscription): Observable<Connexion> {
    return this.http
      .post<Connexion>(`${CONFIG.apiUrl}/auth/inscription`, donnees)
      .pipe(tap((reponse) => this.enregistrer(reponse.access_token, reponse.utilisateur)));
  }

  /** Au démarrage : relit le profil auprès du backend (un jeton expiré est alors retiré par l'intercepteur). */
  async verifierSession(): Promise<void> {
    if (!this.jeton()) return;
    try {
      const profil = await firstValueFrom(this.http.get<UtilisateurCourant>(`${CONFIG.apiUrl}/auth/moi`));
      this.enregistrer(this.jeton()!, profil);
    } catch {
      // → serveur arrêté ou session expirée : l'écran de connexion prendra le relais
    }
  }

  deconnecter(sessionExpiree = false): void {
    this.jeton.set(null);
    this.utilisateur.set(null);
    ecrire(CLE_JETON, null);
    ecrire(CLE_UTILISATEUR, null);
    this.router.navigate(['/connexion'], sessionExpiree ? { queryParams: { expiree: 1 } } : {});
  }

  aLeRole(...roles: Role[]): boolean {
    const role = this.utilisateur()?.role;
    return !!role && roles.includes(role);
  }

  /** Page d'accueil selon le rôle. */
  accueil(role = this.utilisateur()?.role): string {
    return role === 'admin' ? '/admin/documents' : '/voyages';
  }

  private enregistrer(jeton: string, utilisateur: UtilisateurCourant): void {
    this.jeton.set(jeton);
    this.utilisateur.set(utilisateur);
    ecrire(CLE_JETON, jeton);
    ecrire(CLE_UTILISATEUR, JSON.stringify(utilisateur));
  }

  private utilisateurEnregistre(): UtilisateurCourant | null {
    try {
      return JSON.parse(lire(CLE_UTILISATEUR) ?? 'null') as UtilisateurCourant | null;
    } catch {
      return null;
    }
  }
}
