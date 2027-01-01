import { DatePipe } from '@angular/common';
import { Component, computed, inject, OnInit, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { MatButtonModule } from '@angular/material/button';
import { MatFormFieldModule } from '@angular/material/form-field';
import { MatIconModule } from '@angular/material/icon';
import { MatInputModule } from '@angular/material/input';
import { MatProgressBarModule } from '@angular/material/progress-bar';
import { MatSelectModule } from '@angular/material/select';
import { MatSlideToggleModule } from '@angular/material/slide-toggle';
import { MatSnackBar, MatSnackBarModule } from '@angular/material/snack-bar';
import { MatTableModule } from '@angular/material/table';
import { MatTabsModule } from '@angular/material/tabs';
import { RouterLink } from '@angular/router';
import { messageErreur } from '../../core/erreurs';
import { TypeOffre, Voyage } from '../../core/modeles';
import { NouvelleOffre, OffreCatalogue, OffresService } from '../../services/offres.service';
import { VoyagesService } from '../../services/voyages.service';
import { dansJours, nuits } from '../../shared/dates';
import { DESTINATIONS, TYPES_OFFRE } from '../../shared/libelles';
import { MadPipe } from '../../shared/mad.pipe';

interface DossierASuivre {
  voyage: Voyage;
  raisons: string[];
}

/** Espace conseiller : dossiers qui demandent une action, puis offres et capacités. */
@Component({
  selector: 'app-conseiller',
  imports: [DatePipe, FormsModule, RouterLink, MatButtonModule, MatFormFieldModule, MatIconModule, MatInputModule, MatProgressBarModule,
    MatSelectModule, MatSlideToggleModule, MatSnackBarModule, MatTableModule, MatTabsModule, MadPipe],
  templateUrl: './conseiller.html',
  styleUrl: './conseiller.scss',
})
export class Conseiller implements OnInit {
  private service = inject(OffresService);
  private voyagesService = inject(VoyagesService);
  private snackBar = inject(MatSnackBar);

  protected types = Object.entries(TYPES_OFFRE) as [TypeOffre, { libelle: string; icone: string }][];
  protected typesOffre = TYPES_OFFRE;
  protected destinations = Object.entries(DESTINATIONS).filter(([id]) => id !== 'toutes');
  protected nomsDestinations = DESTINATIONS;
  protected colonnes = ['offre', 'destination', 'tarif', 'capacite', 'actif', 'actions'];

  protected voyages = signal<Voyage[] | null>(null);
  protected erreurVoyages = signal<string | null>(null);
  protected dossiers = computed(() =>
    (this.voyages() ?? [])
      .filter((v) => v.date_fin >= dansJours(0))
      .map((voyage): DossierASuivre => ({ voyage, raisons: this.raisons(voyage) }))
      .filter((d) => d.raisons.length)
      .sort((a, b) => a.voyage.date_debut.localeCompare(b.voyage.date_debut)),
  );

  protected offres = signal<OffreCatalogue[] | null>(null);
  protected erreurOffres = signal<string | null>(null);
  protected filtreType = signal('');
  protected filtreDestination = signal('');
  protected texte = signal('');
  protected visibles = computed(() => {
    const texte = this.texte().toLowerCase().trim();
    return (this.offres() ?? []).filter(
      (o) =>
        (!this.filtreType() || o.type_offre === this.filtreType()) &&
        (!this.filtreDestination() || o.destination === this.filtreDestination()) &&
        (!texte || `${o.titre} ${o.reference}`.toLowerCase().includes(texte)),
    );
  });

  protected edition = signal<string | null>(null); // → référence de la ligne en cours de modification
  protected tarif = 0;
  protected capacite = 0;
  protected formulaireOuvert = signal(false);
  protected nouvelle = this.offreVide();
  protected erreurCreation = signal<string | null>(null);
  protected envoi = signal(false);

  ngOnInit(): void {
    this.voyagesService.lister().subscribe({
      next: (voyages) => this.voyages.set(voyages),
      error: (e) => this.erreurVoyages.set(messageErreur(e)),
    });
    this.service.catalogue().subscribe({
      next: (offres) => this.offres.set(offres),
      error: (e) => this.erreurOffres.set(messageErreur(e)),
    });
  }

  protected editer(offre: OffreCatalogue): void {
    this.tarif = offre.tarif_mad;
    this.capacite = offre.capacite;
    this.edition.set(offre.reference);
  }

  protected modifier(offre: OffreCatalogue, champs: { tarif_mad?: number; capacite?: number; actif?: boolean }, message: string): void {
    this.service.modifier(offre.reference, champs).subscribe({
      next: (modifiee) => {
        this.remplacer(modifiee);
        this.edition.set(null);
        this.snackBar.open(message, 'OK', { duration: 4000 });
      },
      error: (e) => {
        this.remplacer({ ...offre }); // → l'interrupteur reprend l'état réel
        this.snackBar.open(messageErreur(e), 'Fermer', { duration: 6000 });
      },
    });
  }

  protected creer(): void {
    if (this.envoi()) return;
    this.envoi.set(true);
    this.erreurCreation.set(null);
    const hebergement = this.nouvelle.type_offre === 'hebergement';
    this.service.creer({ ...this.nouvelle, titre: this.nouvelle.titre.trim(), personnes_max: hebergement ? this.nouvelle.personnes_max : null }).subscribe({
      next: (offre) => {
        this.offres.update((liste) => [offre, ...(liste ?? [])]);
        this.nouvelle = this.offreVide();
        this.formulaireOuvert.set(false);
        this.envoi.set(false);
        this.snackBar.open(`Offre ${offre.reference} créée`, 'OK', { duration: 4000 });
      },
      error: (e) => {
        this.erreurCreation.set(messageErreur(e));
        this.envoi.set(false);
      },
    });
  }

  private raisons(v: Voyage): string[] {
    const actives = v.reservations.filter((r) => r.statut !== 'annulee');
    const jours = nuits(dansJours(0), v.date_debut);
    const raisons: string[] = [];
    if (jours >= 0 && jours <= 7) raisons.push(jours === 0 ? "Départ aujourd'hui" : `Départ dans ${jours} jour(s)`);
    if (!actives.length) raisons.push('Aucune réservation');
    if (v.budget_mad && v.cout_total_mad >= 0.9 * v.budget_mad) raisons.push('Budget presque atteint');
    return raisons;
  }

  private remplacer(offre: OffreCatalogue): void {
    this.offres.update((liste) => (liste ?? []).map((o) => (o.reference === offre.reference ? offre : o)));
  }

  private offreVide(): NouvelleOffre {
    return { type_offre: 'hebergement', destination: 'lisbonne', titre: '', description: '', tarif_mad: 500, capacite: 5, personnes_max: 2, accessible_pmr: false };
  }
}
