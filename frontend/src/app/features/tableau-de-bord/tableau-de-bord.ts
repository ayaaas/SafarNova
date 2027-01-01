import { DatePipe, NgTemplateOutlet } from '@angular/common';
import { Component, computed, inject, OnInit, signal } from '@angular/core';
import { MatButtonModule } from '@angular/material/button';
import { MatIconModule } from '@angular/material/icon';
import { MatProgressBarModule } from '@angular/material/progress-bar';
import { Router, RouterLink } from '@angular/router';
import { AuthService } from '../../core/auth.service';
import { messageErreur } from '../../core/erreurs';
import { Reservation, Voyage } from '../../core/modeles';
import { NouveauVoyage, VoyagesService } from '../../services/voyages.service';
import { BandeDefilante } from '../../shared/bande-defilante';
import { CartePhotoComponent } from '../../shared/carte-photo';
import { dansJours } from '../../shared/dates';
import { FormulaireVoyage } from '../../shared/formulaire-voyage';
import { GaleriePhotosComponent } from '../../shared/galerie-photos';
import { DESTINATIONS } from '../../shared/libelles';
import { MadPipe } from '../../shared/mad.pipe';
import { FondDessinsComponent } from '../../shared/fond-dessins';
import { PhotoHeroComponent } from '../../shared/photo-hero';
import { Photo, photosCarrousel, photosDeVille, photosGalerie, VILLES } from '../../shared/photos';

/** Nombre de jours entre aujourd'hui et une date AAAA-MM-JJ (négatif si elle est passée). */
export function joursAvant(date: string): number {
  const aujourdhui = new Date();
  aujourdhui.setHours(0, 0, 0, 0);
  return Math.round((new Date(`${date}T00:00:00`).getTime() - aujourdhui.getTime()) / 86_400_000);
}

/** Tableau de bord : les voyages du voyageur (ou de tous les voyageurs pour un conseiller). */
@Component({
  selector: 'app-tableau-de-bord',
  imports: [DatePipe, NgTemplateOutlet, BandeDefilante, RouterLink, MatButtonModule, FormulaireVoyage, MatIconModule, MatProgressBarModule, MadPipe, CartePhotoComponent, PhotoHeroComponent, GaleriePhotosComponent, FondDessinsComponent],
  templateUrl: './tableau-de-bord.html',
  styleUrl: './tableau-de-bord.scss',
})
export class TableauDeBord implements OnInit {
  private voyagesService = inject(VoyagesService);
  private router = inject(Router);
  protected auth = inject(AuthService);
  protected destinations = DESTINATIONS;

  protected voyages = signal<Voyage[]>([]);
  protected chargement = signal(true);
  protected erreur = signal<string | null>(null);
  protected formulaire = signal<Partial<NouveauVoyage> | null>(null); // → ouvert s'il n'est pas nul ; contient les valeurs proposées
  protected sansVoyage = signal<Reservation[]>([]); // → réservations actives à venir, rangées dans aucun voyage

  protected aVenir = computed(() =>
    this.voyages().filter((v) => joursAvant(v.date_fin) >= 0).sort((a, b) => a.date_debut.localeCompare(b.date_debut)),
  );
  protected passes = computed(() =>
    this.voyages().filter((v) => joursAvant(v.date_fin) < 0).sort((a, b) => b.date_debut.localeCompare(a.date_debut)),
  );
  protected prochain = computed(() => this.aVenir()[0] ?? null);

  protected ouvrir(id: number): void {
    this.router.navigate(['/voyages', id]);
  }

  protected creerPour(r: Reservation): void {
    this.formulaire.set({ destination: r.destination, date_debut: r.date_debut, date_fin: r.date_fin, nb_voyageurs: r.nb_voyageurs });
    setTimeout(() => document.querySelector('.creation')?.scrollIntoView({ block: 'center' })); // → une fois le formulaire affiché
  }

  ngOnInit(): void {
    if (this.auth.aLeRole('voyageur')) {
      this.voyagesService.reservations().subscribe({
        next: (liste) => this.sansVoyage.set(liste.filter((r) => !r.voyage_id && r.statut !== 'annulee' && r.date_fin >= dansJours(0))),
        error: () => this.sansVoyage.set([]), // → la liste des voyages reste affichée
      });
    }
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

  /** Photo de chaque carte : une vue générale de la ville, différente pour deux voyages vers la même ville. */
  protected photos = computed(() => {
    const parVille = new Map<string, number>();
    const photos = new Map<number, Photo | null>();
    for (const v of [...this.voyages()].sort((a, b) => a.id - b.id)) {
      const rang = parVille.get(v.destination) ?? 0;
      const liste = photosDeVille(v.destination);
      photos.set(v.id, liste.length ? liste[rang % liste.length] : null);
      parVille.set(v.destination, rang + 1);
    }
    return photos;
  });

  /**
   * Villes mises en avant en photos : celles des voyages à venir du voyageur (sinon de tous ses voyages) ;
   * les six destinations pour un conseiller ou un voyageur sans voyage.
   */
  protected villesEnPhotos = computed(() => {
    if (this.auth.aLeRole('conseiller')) return VILLES;
    const voyages = this.aVenir().length ? this.aVenir() : this.voyages();
    const ids = voyages.flatMap((v) => (v.itineraires?.length ? v.itineraires.map((it) => it.destination) : [v.destination]));
    return ids.length ? [...new Set(ids)] : VILLES;
  });
  protected photosBandeau = computed(() => (this.chargement() ? [] : photosCarrousel(this.villesEnPhotos(), 10, 1))); // → ne commence pas par la photo de la première carte
  protected photosGalerie = computed(() => photosGalerie(this.villesEnPhotos(), 16, 3));
  protected titreGalerie = computed(() => {
    const villes = this.villesEnPhotos();
    if (villes.length === 1) return `${this.destinations[villes[0]] ?? villes[0]} en images`;
    return this.auth.aLeRole('conseiller') || villes === VILLES ? 'Nos destinations en images' : 'Vos destinations en images';
  });
  protected prenom = computed(() => (this.auth.utilisateur()?.nom ?? '').split(' ')[0]);

  /** Une phrase sous le titre : le prochain départ. */
  protected annonce = computed(() => {
    const p = this.prochain();
    return p ? `Prochain départ : ${p.titre}, ${this.moment(p).toLowerCase()}.` : '';
  });

  /** « Dans 3 jours », « Demain », « En cours » ou « Terminé ». */
  protected moment(v: Voyage): string {
    const avant = joursAvant(v.date_debut);
    if (joursAvant(v.date_fin) < 0) return 'Terminé';
    if (avant <= 0) return 'En cours';
    return avant === 1 ? 'Demain' : `Dans ${avant} jours`;
  }

  /** « Pension Graça, Train Casablanca–Marrakech et 1 autre » : ce qui est réservé, sans ouvrir le voyage. */
  protected nomsReservations(v: Voyage): string {
    const noms = (v.reservations ?? []).filter((r) => r.statut !== 'annulee').map((r) => r.titre);
    const reste = noms.length - 2;
    return noms.slice(0, 2).join(', ') + (reste > 0 ? ` et ${reste} autre${reste > 1 ? 's' : ''}` : '');
  }

  protected joursItineraire(v: Voyage): number {
    return (v.itineraires ?? []).reduce((n, it) => n + it.jours.length, 0);
  }

  protected enAttente(v: Voyage): number {
    return (v.reservations ?? []).filter((r) => r.statut === 'en_attente').length;
  }
}
