import { DatePipe } from '@angular/common';
import { Component, computed, effect, inject, input, signal } from '@angular/core';
import { MatButtonModule } from '@angular/material/button';
import { MatIconModule } from '@angular/material/icon';
import { MatProgressBarModule } from '@angular/material/progress-bar';
import { MatTableModule } from '@angular/material/table';
import { MatTabsModule } from '@angular/material/tabs';
import { MatTooltipModule } from '@angular/material/tooltip';
import { RouterLink } from '@angular/router';
import { AuthService } from '../../core/auth.service';
import { Itineraire, JourItineraire, Voyage } from '../../core/modeles';
import { VoyagesService } from '../../services/voyages.service';
import { DESTINATIONS, statut, TYPES_OFFRE } from '../../shared/libelles';
import { MadPipe } from '../../shared/mad.pipe';
import { SourceComponent } from '../../shared/source';
import { joursAvant } from '../tableau-de-bord/tableau-de-bord';

/** Dossier de voyage : itinéraire jour par jour avec ses sources, réservations et budget. */
@Component({
  selector: 'app-dossier-voyage',
  imports: [RouterLink, DatePipe, MatTabsModule, MatTableModule, MatIconModule, MatButtonModule, MatProgressBarModule, MatTooltipModule, MadPipe, SourceComponent],
  templateUrl: './dossier-voyage.html',
  styleUrl: './dossier-voyage.scss',
})
export class DossierVoyage {
  private voyagesService = inject(VoyagesService);
  protected auth = inject(AuthService);

  id = input.required<string>(); // → paramètre :id de l'URL (withComponentInputBinding)

  protected voyage = signal<Voyage | null>(null);
  protected chargement = signal(true);
  protected introuvable = signal(false);
  protected destinations = DESTINATIONS;
  protected typesOffre = TYPES_OFFRE;
  protected statut = statut;
  protected colonnes = ['type', 'titre', 'dates', 'voyageurs', 'montant', 'statut'];

  protected nbJours = computed(() => {
    const v = this.voyage();
    return v ? joursAvant(v.date_fin) - joursAvant(v.date_debut) + 1 : 0;
  });
  protected ecart = computed(() => (this.voyage() ? this.voyage()!.budget_mad - this.voyage()!.cout_total_mad : 0));
  protected parPersonne = computed(() => {
    const v = this.voyage();
    return v && v.nb_voyageurs ? Math.round(v.cout_total_mad / v.nb_voyageurs) : 0;
  });
  /** Tous les itinéraires du voyage (un par destination) ; l'API de B renvoie aussi `itineraire`, le premier. */
  protected itineraires = computed<Itineraire[]>(() => {
    const v = this.voyage();
    if (v?.itineraires?.length) return v.itineraires;
    return v?.itineraire ? [v.itineraire] : [];
  });
  protected nbJoursItineraire = computed(() => this.itineraires().reduce((n, it) => n + it.jours.length, 0));
  protected nbEtapes = computed(() =>
    this.itineraires().reduce((n, it) => n + it.jours.reduce((m, j) => m + j.etapes.length, 0), 0),
  );
  protected avertissements = computed(() => [...new Set(this.itineraires().flatMap((it) => it.avertissements))]);
  protected departDans = computed(() => (this.voyage() ? joursAvant(this.voyage()!.date_debut) : 0));

  constructor() {
    effect(() => this.charger(Number(this.id()))); // → recharge si l'URL change d'identifiant
  }

  protected coutJour(jour: JourItineraire): number {
    return jour.etapes.reduce((total, e) => total + (e.cout_estime_mad ?? 0), 0);
  }

  /** Date réelle du jour n de l'itinéraire (le jour 1 est la date de départ). */
  protected dateDuJour(n: number): string {
    const date = new Date(`${this.voyage()!.date_debut}T00:00:00`);
    date.setDate(date.getDate() + n - 1);
    return date.toISOString();
  }

  private charger(id: number): void {
    this.chargement.set(true);
    this.introuvable.set(false);
    this.voyagesService.obtenir(id).subscribe({
      next: (voyage) => {
        this.voyage.set(voyage);
        this.chargement.set(false);
      },
      error: () => {
        this.introuvable.set(true); // → voyage inexistant ou appartenant à un autre voyageur
        this.chargement.set(false);
      },
    });
  }
}
