import { DatePipe } from '@angular/common';
import { Component, computed, effect, inject, input, signal } from '@angular/core';
import { MatButtonModule } from '@angular/material/button';
import { MatIconModule } from '@angular/material/icon';
import { MatProgressBarModule } from '@angular/material/progress-bar';
import { MatTableModule } from '@angular/material/table';
import { MatTooltipModule } from '@angular/material/tooltip';
import { RouterLink } from '@angular/router';
import { AuthService } from '../../core/auth.service';
import { messageErreur } from '../../core/erreurs';
import { Itineraire, JourItineraire, Voyage } from '../../core/modeles';
import { VoyagesService } from '../../services/voyages.service';
import { DESTINATIONS, statut, TYPES_OFFRE } from '../../shared/libelles';
import { MadPipe } from '../../shared/mad.pipe';
import { GaleriePhotosComponent } from '../../shared/galerie-photos';
import { FondDessinsComponent } from '../../shared/fond-dessins';
import { PhotoHeroComponent } from '../../shared/photo-hero';
import { Photo, photoJour, photosCarrousel, photosGalerie, urlPhoto } from '../../shared/photos';
import { SourceComponent } from '../../shared/source';
import { joursAvant } from '../tableau-de-bord/tableau-de-bord';

/** Dossier de voyage : itinéraire jour par jour avec ses sources, réservations et budget. */
@Component({
  selector: 'app-dossier-voyage',
  imports: [RouterLink, DatePipe, MatTableModule, MatIconModule, MatButtonModule, MatProgressBarModule, MatTooltipModule, MadPipe, SourceComponent, PhotoHeroComponent, GaleriePhotosComponent, FondDessinsComponent],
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
  protected generation = signal(false); // → itinéraire en cours de création (partie B)
  protected erreurGeneration = signal<string | null>(null);
  protected destinations = DESTINATIONS;
  protected typesOffre = TYPES_OFFRE;
  protected statut = statut;
  protected colonnes = ['type', 'titre', 'dates', 'voyageurs', 'montant', 'statut'];

  protected nbJours = computed(() => {
    const v = this.voyage();
    return v ? joursAvant(v.date_fin) - joursAvant(v.date_debut) + 1 : 0;
  });
  protected ecart = computed(() => (this.voyage()?.budget_mad ? this.voyage()!.budget_mad! - this.voyage()!.cout_total_mad : 0));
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
  protected partBudget = computed(() => {
    const v = this.voyage();
    return v?.budget_mad ? Math.min(100, (v.cout_total_mad / v.budget_mad) * 100) : 0;
  });
  protected reservationsActives = computed(() => (this.voyage()?.reservations ?? []).filter((r) => r.statut !== 'annulee').length);
  /** « Fès · Chefchaouen » : les villes de l'itinéraire, sinon la destination du voyage. */
  protected villes = computed(() => {
    const v = this.voyage();
    const ids = this.itineraires().length ? this.itineraires().map((it) => it.destination) : v ? [v.destination] : [];
    return [...new Set(ids)].map((id) => this.destinations[id] ?? id).join(' · ');
  });

  // Photos : le bandeau fait défiler les villes du voyage (légendées) ; chaque jour montre un lieu cité ce jour-là,
  // sinon une vue générale de la ville ; la galerie du bas montre les villes du voyage.
  protected idsVilles = computed(() => {
    const v = this.voyage();
    const ids = this.itineraires().length ? this.itineraires().map((it) => it.destination) : v ? [v.destination] : [];
    return [...new Set(ids)];
  });
  protected photosBandeau = computed(() => photosCarrousel(this.idsVilles(), 10));
  protected photosGalerie = computed(() => photosGalerie(this.idsVilles(), 16, 3)); // → ne commence pas par la photo du bandeau
  protected photosJours = computed(() => {
    const dejaVues = new Set<string>();
    return this.itineraires().map((it) => it.jours.map((j) => photoJour(it.destination, j.etapes.map((e) => e.passage_id), dejaVues)));
  });
  protected urlPhoto = urlPhoto;

  constructor() {
    effect(() => this.charger(Number(this.id()))); // → recharge si l'URL change d'identifiant
  }

  protected photoDuJour(itineraire: number, jour: number): Photo | null {
    return this.photosJours()[itineraire]?.[jour] ?? null;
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

  /** « Créer l'itinéraire » : le backend le compose à partir des guides et des préférences, aux dates du voyage. */
  protected genererItineraire(): void {
    const voyage = this.voyage();
    if (!voyage || this.generation()) return;
    this.generation.set(true);
    this.erreurGeneration.set(null);
    this.voyagesService.genererItineraire(voyage.id).subscribe({
      next: (complet) => {
        this.generation.set(false);
        if (this.voyage()?.id === complet.id) this.voyage.set(complet); // → l'utilisateur a pu ouvrir un autre voyage
      },
      error: (e) => {
        this.generation.set(false);
        this.erreurGeneration.set(messageErreur(e));
      },
    });
  }

  private charger(id: number): void {
    this.erreurGeneration.set(null);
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
