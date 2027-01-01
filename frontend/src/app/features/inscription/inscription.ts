import { Component, inject, input, signal } from '@angular/core';
import { AbstractControl, NonNullableFormBuilder, ReactiveFormsModule, ValidationErrors, Validators } from '@angular/forms';
import { MatButtonModule } from '@angular/material/button';
import { MatFormFieldModule } from '@angular/material/form-field';
import { MatIconModule } from '@angular/material/icon';
import { MatInputModule } from '@angular/material/input';
import { MatProgressSpinnerModule } from '@angular/material/progress-spinner';
import { MatSelectModule } from '@angular/material/select';
import { Router, RouterLink } from '@angular/router';
import { AuthService } from '../../core/auth.service';
import { messageErreur } from '../../core/erreurs';
import { Inscription } from '../../core/modeles';
import { FondDessinsComponent } from '../../shared/fond-dessins';
import { VisuelConnexion } from '../connexion/visuel-connexion';

/** Date (AAAA-MM-JJ) d'il y a n années : les dates à ce format se comparent comme du texte. */
function ilYA(annees: number): string {
  const d = new Date();
  const deux = (n: number) => String(n).padStart(2, '0');
  return `${d.getFullYear() - annees}-${deux(d.getMonth() + 1)}-${deux(d.getDate())}`;
}

function majeur(champ: AbstractControl<string>): ValidationErrors | null {
  if (!champ.value) return null;
  if (champ.value > ilYA(0) || champ.value < ilYA(120)) return { date: true };
  return champ.value > ilYA(18) ? { mineur: true } : null;
}

function telephone(champ: AbstractControl<string>): ValidationErrors | null {
  const chiffres = champ.value.replace(/\D/g, '').length;
  return !champ.value || (/^\+?[\d .()-]+$/.test(champ.value.trim()) && chiffres >= 8 && chiffres <= 15) ? null : { telephone: true };
}

/** Création d'un compte voyageur. Le backend refait les mêmes contrôles. */
@Component({
  selector: 'app-inscription',
  imports: [VisuelConnexion, FondDessinsComponent, RouterLink, ReactiveFormsModule, MatFormFieldModule, MatInputModule, MatSelectModule, MatButtonModule,
    MatIconModule, MatProgressSpinnerModule],
  templateUrl: './inscription.html',
  styleUrls: ['../connexion/connexion.scss', './inscription.scss'],
})
export class InscriptionVoyageur {
  private auth = inject(AuthService);
  private router = inject(Router);

  retour = input<string>(); // → page demandée avant la redirection (paramètre ?retour=)

  protected genres: [Inscription['genre'], string][] = [['femme', 'Femme'], ['homme', 'Homme'], ['non_precise', 'Je préfère ne pas répondre']];
  protected naissanceMax = ilYA(18);
  protected afficherMotDePasse = signal(false);
  protected enCours = signal(false);
  protected erreur = signal<string | null>(null);

  protected formulaire = inject(NonNullableFormBuilder).group({
    nom: ['', [Validators.required, Validators.pattern(/\S.*\S/), Validators.maxLength(120)]],
    email: ['', [Validators.required, Validators.pattern(/^\s*[^@\s]+@[^@\s]+\.[^@\s]+\s*$/), Validators.maxLength(120)]],
    telephone: ['', [Validators.required, telephone, Validators.maxLength(30)]],
    genre: ['' as Inscription['genre'] | '', Validators.required],
    date_naissance: ['', [Validators.required, majeur]],
    mot_de_passe: ['', [Validators.required, Validators.minLength(8), Validators.maxLength(72)]],
  });

  protected inscrire(): void {
    if (this.enCours()) return;
    this.formulaire.markAllAsTouched(); // → affiche les messages sous les champs à corriger
    if (this.formulaire.invalid) return;
    this.enCours.set(true);
    this.erreur.set(null);
    this.auth.inscrire(this.formulaire.getRawValue() as Inscription).subscribe({
      next: () => this.router.navigateByUrl(this.retour() || this.auth.accueil()),
      error: (e) => {
        this.erreur.set(messageErreur(e));
        this.enCours.set(false);
      },
    });
  }
}
