import { DatePipe, JsonPipe } from '@angular/common';
import { Component, computed, inject, OnInit, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { MatButtonModule } from '@angular/material/button';
import { MatFormFieldModule } from '@angular/material/form-field';
import { MatIconModule } from '@angular/material/icon';
import { MatInputModule } from '@angular/material/input';
import { MatProgressBarModule } from '@angular/material/progress-bar';
import { MatSelectModule } from '@angular/material/select';
import { MatTooltipModule } from '@angular/material/tooltip';
import { CONFIG } from '../../core/config';
import { messageErreur } from '../../core/erreurs';
import { EntreeJournal } from '../../core/modeles';
import { ComptesService } from '../../services/comptes.service';
import { JournalService } from '../../services/journal.service';
import { statut } from '../../shared/libelles';

/** Outils d'écriture : leur exécution n'a lieu qu'après la confirmation du voyageur. */
const ECRITURES = ['gerer_reservation'];

/** Journal de l'agent : chaque appel d'outil, ses paramètres, son résultat et son statut. */
@Component({
  selector: 'app-admin-journal',
  imports: [FormsModule, DatePipe, JsonPipe, MatFormFieldModule, MatSelectModule, MatInputModule, MatIconModule, MatButtonModule,
    MatProgressBarModule, MatTooltipModule],
  templateUrl: './admin-journal.html',
  styleUrl: './admin-journal.scss',
})
export class AdminJournal implements OnInit {
  private journal = inject(JournalService);
  private comptes = inject(ComptesService);

  protected entrees = signal<EntreeJournal[]>([]);
  protected noms = signal<Record<number, string>>({});
  protected chargement = signal(true);
  protected erreur = signal<string | null>(null);
  protected ouverte = signal<number | null>(null);
  protected mocks = CONFIG.useMocks;
  protected statut = statut;

  protected filtreOutil = signal('');
  protected filtreStatut = signal('');
  protected recherche = signal('');

  protected outils = computed(() => [...new Set(this.entrees().map((e) => e.outil))].sort());
  protected visibles = computed(() => {
    const texte = this.recherche().toLowerCase().trim();
    return this.entrees().filter(
      (e) =>
        (!this.filtreOutil() || e.outil === this.filtreOutil()) &&
        (!this.filtreStatut() || e.statut === this.filtreStatut()) &&
        (!texte || `${e.resume_resultat} ${this.nom(e.utilisateur_id)} ${JSON.stringify(e.parametres)}`.toLowerCase().includes(texte)),
    );
  });
  protected nbSucces = computed(() => this.entrees().filter((e) => e.statut === 'succes').length);
  protected nbErreurs = computed(() => this.entrees().filter((e) => e.statut === 'erreur').length);
  protected nbEcritures = computed(() => this.entrees().filter((e) => ECRITURES.includes(e.outil)).length);
  protected tauxSucces = computed(() => (this.entrees().length ? Math.round((this.nbSucces() / this.entrees().length) * 100) : 0));

  ngOnInit(): void {
    this.journal.lister().subscribe({
      next: (entrees) => {
        this.entrees.set(entrees);
        this.chargement.set(false);
      },
      error: (e) => {
        this.erreur.set(messageErreur(e));
        this.chargement.set(false);
      },
    });
    this.comptes.lister().subscribe({
      next: (comptes) => this.noms.set(Object.fromEntries(comptes.map((c) => [c.id, c.nom]))),
      error: () => this.noms.set({}), // → sans le backend, on affiche seulement l'identifiant
    });
  }

  protected nom(id: number): string {
    return this.noms()[id] ?? `Utilisateur n° ${id}`;
  }

  protected estEcriture(outil: string): boolean {
    return ECRITURES.includes(outil);
  }

  protected basculer(id: number): void {
    this.ouverte.set(this.ouverte() === id ? null : id);
  }
}
