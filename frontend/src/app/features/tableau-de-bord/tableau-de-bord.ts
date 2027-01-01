import { DatePipe } from '@angular/common';
import { Component, computed, inject, OnInit, signal } from '@angular/core';
import { MatIconModule } from '@angular/material/icon';
import { MatProgressBarModule } from '@angular/material/progress-bar';
import { RouterLink } from '@angular/router';
import { AuthService } from '../../core/auth.service';
import { messageErreur } from '../../core/erreurs';
import { Voyage } from '../../core/modeles';
import { VoyagesService } from '../../services/voyages.service';
import { DESTINATIONS } from '../../shared/libelles';
import { MadPipe } from '../../shared/mad.pipe';

/** Nombre de jours entre aujourd'hui et une date AAAA-MM-JJ (négatif si elle est passée). */
export function joursAvant(date: string): number {
  const aujourdhui = new Date();
  aujourdhui.setHours(0, 0, 0, 0);
  return Math.round((new Date(`${date}T00:00:00`).getTime() - aujourdhui.getTime()) / 86_400_000);
}

/** Tableau de bord : les voyages du voyageur (ou de tous les voyageurs pour un conseiller). */
@Component({
  selector: 'app-tableau-de-bord',
  imports: [RouterLink, DatePipe, MatIconModule, MatProgressBarModule, MadPipe],
  templateUrl: './tableau-de-bord.html',
  styleUrl: './tableau-de-bord.scss',
})
export class TableauDeBord implements OnInit {
  private voyagesService = inject(VoyagesService);
  protected auth = inject(AuthService);
  protected destinations = DESTINATIONS;

  protected voyages = signal<Voyage[]>([]);
  protected chargement = signal(true);
  protected erreur = signal<string | null>(null);

  protected aVenir = computed(() =>
    this.voyages().filter((v) => joursAvant(v.date_fin) >= 0).sort((a, b) => a.date_debut.localeCompare(b.date_debut)),
  );
  protected prochain = computed(() => this.aVenir()[0] ?? null);
  protected totalReserve = computed(() => this.voyages().reduce((total, v) => total + v.cout_total_mad, 0));
  protected nbReservations = computed(() =>
    this.voyages().reduce((n, v) => n + (v.reservations ?? []).filter((r) => r.statut !== 'annulee').length, 0),
  );

  ngOnInit(): void {
    this.voyagesService.lister().subscribe({
      next: (voyages) => {
        this.voyages.set(voyages);
        this.chargement.set(false);
      },
      error: (e) => {
        this.erreur.set(messageErreur(e));
        this.chargement.set(false);
      },
    });
  }

  protected joursAvant = joursAvant;

  protected nbJours(v: Voyage): number {
    return joursAvant(v.date_fin) - joursAvant(v.date_debut) + 1;
  }

  protected partBudget(v: Voyage): number {
    return v.budget_mad ? Math.min(100, (v.cout_total_mad / v.budget_mad) * 100) : 0;
  }

  protected joursItineraire(v: Voyage): number {
    const itineraires = v.itineraires?.length ? v.itineraires : v.itineraire ? [v.itineraire] : [];
    return itineraires.reduce((n, it) => n + it.jours.length, 0);
  }

  protected reservationsActives(v: Voyage): number {
    return (v.reservations ?? []).filter((r) => r.statut !== 'annulee').length;
  }

  protected enAttente(v: Voyage): number {
    return (v.reservations ?? []).filter((r) => r.statut === 'en_attente').length;
  }
}
