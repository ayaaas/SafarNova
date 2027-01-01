import { DatePipe } from '@angular/common';
import { Component, computed, inject, OnInit, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { MatButtonModule } from '@angular/material/button';
import { MatButtonToggleModule } from '@angular/material/button-toggle';
import { MatFormFieldModule } from '@angular/material/form-field';
import { MatIconModule } from '@angular/material/icon';
import { MatInputModule } from '@angular/material/input';
import { MatProgressBarModule } from '@angular/material/progress-bar';
import { MatSelectModule } from '@angular/material/select';
import { MatSlideToggleModule } from '@angular/material/slide-toggle';
import { MatSnackBar, MatSnackBarModule } from '@angular/material/snack-bar';
import { MatTableModule } from '@angular/material/table';
import { MatTooltipModule } from '@angular/material/tooltip';
import { AuthService } from '../../core/auth.service';
import { messageErreur } from '../../core/erreurs';
import { Compte, Role } from '../../core/modeles';
import { ComptesService } from '../../services/comptes.service';
import { ROLES } from '../../shared/libelles';

/** Administration des comptes : création, rôle, activation et nouveau mot de passe. */
@Component({
  selector: 'app-admin-comptes',
  imports: [FormsModule, DatePipe, MatTableModule, MatSlideToggleModule, MatButtonModule, MatButtonToggleModule, MatIconModule,
    MatFormFieldModule, MatInputModule, MatSelectModule, MatProgressBarModule, MatSnackBarModule, MatTooltipModule],
  templateUrl: './admin-comptes.html',
  styleUrl: './admin-comptes.scss',
})
export class AdminComptes implements OnInit {
  private service = inject(ComptesService);
  private snackBar = inject(MatSnackBar);
  protected auth = inject(AuthService);

  protected comptes = signal<Compte[]>([]);
  protected chargement = signal(true);
  protected erreur = signal<string | null>(null);
  protected filtreRole = signal<'' | Role>('');
  protected recherche = signal('');

  protected formulaireOuvert = signal(false);
  protected erreurCreation = signal<string | null>(null);
  protected envoi = signal(false);
  protected nouveau: { email: string; nom: string; role: Role; mot_de_passe: string } = { email: '', nom: '', role: 'voyageur', mot_de_passe: '' };

  protected motDePassePour = signal<number | null>(null); // → id du compte dont on change le mot de passe
  protected nouveauMotDePasse = '';

  protected roles = Object.entries(ROLES) as [Role, string][];
  protected libellesRoles = ROLES;
  protected colonnes = ['nom', 'role', 'cree', 'actif', 'actions'];

  protected visibles = computed(() => {
    const texte = this.recherche().toLowerCase().trim();
    return this.comptes().filter(
      (c) => (!this.filtreRole() || c.role === this.filtreRole()) && (!texte || `${c.nom} ${c.email}`.toLowerCase().includes(texte)),
    );
  });
  protected compteParRole = computed(() => {
    const total: Partial<Record<string, number>> = {};
    for (const c of this.comptes()) total[c.role] = (total[c.role] ?? 0) + 1;
    return total;
  });

  ngOnInit(): void {
    this.charger();
  }

  protected charger(): void {
    this.service.lister().subscribe({
      next: (comptes) => {
        this.comptes.set(comptes);
        this.erreur.set(null);
        this.chargement.set(false);
      },
      error: (e) => {
        this.erreur.set(messageErreur(e));
        this.chargement.set(false);
      },
    });
  }

  protected creer(): void {
    if (this.envoi()) return;
    this.envoi.set(true);
    this.erreurCreation.set(null);
    this.service.creer({ ...this.nouveau, email: this.nouveau.email.trim(), nom: this.nouveau.nom.trim() }).subscribe({
      next: (compte) => {
        this.comptes.update((liste) => [...liste, compte]);
        this.snackBar.open(`Compte créé pour ${compte.nom}`, 'OK', { duration: 4000 });
        this.nouveau = { email: '', nom: '', role: 'voyageur', mot_de_passe: '' };
        this.formulaireOuvert.set(false);
        this.envoi.set(false);
      },
      error: (e) => {
        this.erreurCreation.set(messageErreur(e));
        this.envoi.set(false);
      },
    });
  }

  protected modifier(compte: Compte, champs: { role?: Role; actif?: boolean; mot_de_passe?: string }, message: string): void {
    this.service.modifier(compte.id, champs).subscribe({
      next: (modifie) => {
        this.comptes.update((liste) => liste.map((c) => (c.id === modifie.id ? modifie : c)));
        this.snackBar.open(message, 'OK', { duration: 4000 });
        this.motDePassePour.set(null);
        this.nouveauMotDePasse = '';
      },
      error: (e) => {
        this.snackBar.open(messageErreur(e), 'Fermer', { duration: 6000 });
        this.charger(); // → remet l'affichage dans l'état réel
      },
    });
  }

  protected estMoi(compte: Compte): boolean {
    return compte.id === this.auth.utilisateur()?.id;
  }
}
