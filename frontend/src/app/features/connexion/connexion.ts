import { Component, inject, input, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { MatButtonModule } from '@angular/material/button';
import { MatFormFieldModule } from '@angular/material/form-field';
import { MatIconModule } from '@angular/material/icon';
import { MatInputModule } from '@angular/material/input';
import { MatProgressSpinnerModule } from '@angular/material/progress-spinner';
import { Router, RouterLink } from '@angular/router';
import { AuthService } from '../../core/auth.service';
import { messageErreur } from '../../core/erreurs';
import { FondDessinsComponent } from '../../shared/fond-dessins';
import { VisuelConnexion } from './visuel-connexion';

/** Connexion à un compte existant. */
@Component({
  selector: 'app-connexion',
  imports: [VisuelConnexion, RouterLink, FormsModule, MatFormFieldModule, MatInputModule, MatButtonModule, MatIconModule, MatProgressSpinnerModule, FondDessinsComponent],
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
