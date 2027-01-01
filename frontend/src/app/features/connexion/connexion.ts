import { Component, DestroyRef, inject, input, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { MatButtonModule } from '@angular/material/button';
import { MatFormFieldModule } from '@angular/material/form-field';
import { MatIconModule } from '@angular/material/icon';
import { MatInputModule } from '@angular/material/input';
import { MatProgressSpinnerModule } from '@angular/material/progress-spinner';
import { Router } from '@angular/router';
import { AuthService } from '../../core/auth.service';
import { CONFIG } from '../../core/config';
import { messageErreur } from '../../core/erreurs';
import { DESTINATIONS } from '../../shared/libelles';
import { FondDessinsComponent } from '../../shared/fond-dessins';
import { legende, PHOTOS_CONNEXION, urlPhoto, VILLES } from '../../shared/photos';

/** Comptes du plan (section 3.2), proposés en un clic pour la démonstration. */
const COMPTES_DEMO = [
  { libelle: 'Anas', detail: 'voyageur · Lisbonne', email: 'anas@safarnova.test' },
  { libelle: 'Hind', detail: 'voyageuse · Agadir', email: 'hind@safarnova.test' },
  { libelle: 'Famille Bennani', detail: 'voyageur · Fès', email: 'bennani@safarnova.test' },
  { libelle: 'Conseiller', detail: 'conseiller', email: 'conseiller1@safarnova.test' },
  { libelle: 'Administrateur', detail: 'admin', email: 'admin@safarnova.test' },
];

@Component({
  selector: 'app-connexion',
  imports: [FormsModule, MatFormFieldModule, MatInputModule, MatButtonModule, MatIconModule, MatProgressSpinnerModule, FondDessinsComponent],
  templateUrl: './connexion.html',
  styleUrl: './connexion.scss',
})
export class Connexion {
  private auth = inject(AuthService);
  private router = inject(Router);

  retour = input<string>(); // → page demandée avant la redirection (paramètre ?retour=)
  expiree = input<string>(); // → ?expiree=1 quand la session a expiré

  protected email = '';
  protected motDePasse = '';
  protected afficherMotDePasse = signal(false);
  protected enCours = signal(false);
  protected erreur = signal<string | null>(null);
  protected comptesDemo = CONFIG.comptesDemo ? COMPTES_DEMO : [];

  // Visuel : deux vues larges par ville, en fondu toutes les 6 secondes (immobile si l'utilisateur réduit les animations)
  protected photos = PHOTOS_CONNEXION.map((photo) => ({ photo, url: urlPhoto(photo, true), legende: legende(photo) }));
  protected villes = VILLES.map((id) => ({ id, nom: DESTINATIONS[id] ?? id }));
  protected indexPhoto = signal(0);

  /** Pastille d'une ville : affiche sa première photo. */
  protected voirVille(ville: string): void {
    const i = this.photos.findIndex((p) => p.photo.ville === ville);
    if (i >= 0) this.indexPhoto.set(i);
  }

  constructor() {
    if (matchMedia('(prefers-reduced-motion: reduce)').matches) return;
    const minuteur = setInterval(() => this.indexPhoto.update((i) => (i + 1) % this.photos.length), 6000);
    inject(DestroyRef).onDestroy(() => clearInterval(minuteur)); // → arrêté en quittant l'écran
  }

  protected remplir(email: string): void {
    this.email = email;
    this.motDePasse = 'Demo1234!'; // → mot de passe fictif des comptes de démo (README)
    this.erreur.set(null);
  }

  protected connecter(): void {
    if (!this.email || !this.motDePasse || this.enCours()) return;
    this.enCours.set(true);
    this.erreur.set(null);
    this.auth.connecter(this.email.trim(), this.motDePasse).subscribe({
      next: (reponse) => this.router.navigateByUrl(this.retour() || this.auth.accueil(reponse.utilisateur.role)),
      error: (e) => {
        this.erreur.set(messageErreur(e));
        this.enCours.set(false);
      },
    });
  }
}
