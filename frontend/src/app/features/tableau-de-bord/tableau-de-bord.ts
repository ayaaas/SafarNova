import { DatePipe } from '@angular/common';
import { Component, computed, inject, OnInit, signal } from '@angular/core';
import { MatIconModule } from '@angular/material/icon';
import { MatButtonModule } from '@angular/material/button';
import { MatProgressBarModule } from '@angular/material/progress-bar';
import { Router, RouterLink } from '@angular/router';
import { AuthService } from '../../core/auth.service';
import { messageErreur } from '../../core/erreurs';
import { Reservation, Voyage } from '../../core/modeles';
import { PreferencesService, PreferencesVoyageur } from '../../services/preferences.service';
import { NouveauVoyage, VoyagesService } from '../../services/voyages.service';
import { CAPACITES_ASSISTANT, EXEMPLES_ASSISTANT } from '../../shared/assistant';
import { CartePhotoComponent } from '../../shared/carte-photo';
import { dansJours } from '../../shared/dates';
import { FormulaireVoyage } from '../../shared/formulaire-voyage';
import { GaleriePhotosComponent } from '../../shared/galerie-photos';
import { DESTINATIONS } from '../../shared/libelles';
import { MadPipe } from '../../shared/mad.pipe';
import { DessinComponent } from '../../shared/dessin';
import { FondDessinsComponent } from '../../shared/fond-dessins';
import { PhotoHeroComponent } from '../../shared/photo-hero';
import { Photo, PHOTOS, photosCarrousel, photosDeVille, photosGalerie, urlPhoto, VILLES } from '../../shared/photos';

/** Nombre de jours entre aujourd'hui et une date AAAA-MM-JJ (négatif si elle est passée). */
export function joursAvant(date: string): number {
  const aujourdhui = new Date();
  aujourdhui.setHours(0, 0, 0, 0);
  return Math.round((new Date(`${date}T00:00:00`).getTime() - aujourdhui.getTime()) / 86_400_000);
}

/** Tableau de bord : les voyages du voyageur (ou de tous les voyageurs pour un conseiller). */
@Component({
  selector: 'app-tableau-de-bord',
  imports: [DatePipe, RouterLink, MatButtonModule, MatIconModule, MatProgressBarModule, MadPipe, CartePhotoComponent, PhotoHeroComponent, GaleriePhotosComponent, FondDessinsComponent, DessinComponent, FormulaireVoyage],
  templateUrl: './tableau-de-bord.html',
  styleUrl: './tableau-de-bord.scss',
})
export class TableauDeBord implements OnInit {
  private voyagesService = inject(VoyagesService);
  private preferencesService = inject(PreferencesService);
  private router = inject(Router);
  protected auth = inject(AuthService);
  protected destinations = DESTINATIONS;

  protected voyages = signal<Voyage[]>([]);
  protected chargement = signal(true);
  protected erreur = signal<string | null>(null);

  protected aVenir = computed(() =>
    this.voyages().filter((v) => joursAvant(v.date_fin) >= 0).sort((a, b) => a.date_debut.localeCompare(b.date_debut)),
  );
  protected passes = computed(() =>
    this.voyages().filter((v) => joursAvant(v.date_fin) < 0).sort((a, b) => b.date_debut.localeCompare(a.date_debut)),
  );
  protected prochain = computed(() => this.aVenir()[0] ?? null);
  protected depart = signal<Partial<NouveauVoyage>>({}); // → valeurs proposées à la barre « Créer un voyage »
  protected sansVoyage = signal<Reservation[]>([]); // → réservations actives à venir, rangées dans aucun voyage

  protected ouvrir(id: number): void {
    this.router.navigate(['/voyages', id]);
  }

  /** « Créer un voyage à ces dates » : la barre du haut reprend la réservation, et l'écran remonte jusqu'à elle. */
  protected creerPour(r: Reservation): void {
    this.depart.set({ destination: r.destination, date_debut: r.date_debut, date_fin: r.date_fin, nb_voyageurs: r.nb_voyageurs });
    document.getElementById('creer-voyage')?.scrollIntoView({ block: 'center', behavior: 'smooth' });
  }

  /** Sous la barre : ce que l'application garantit (vrai pour chaque voyage, rien d'inventé). */
  protected promesses = [
    { icone: 'menu_book', titre: 'Itinéraires sourcés', texte: "Chaque étape vient d'un guide de l'agence" },
    { icone: 'event_available', titre: 'Offres à vos dates', texte: 'Places restantes vérifiées' },
    { icone: 'verified_user', titre: 'Rien sans votre accord', texte: 'Aucune réservation sans confirmation' },
    { icone: 'calculate', titre: 'Budget calculé', texte: 'Coût total et par personne' },
  ];

  protected totalReserve = computed(() => this.voyages().reduce((total, v) => total + v.cout_total_mad, 0));
  protected nbReservations = computed(() =>
    this.voyages().reduce((n, v) => n + (v.reservations ?? []).filter((r) => r.statut !== 'annulee').length, 0),
  );

  // Trois sections pour le voyageur : l'assistant, la réservation directe (une photo par ville) et les préférences
  protected exemples = EXEMPLES_ASSISTANT;
  protected capacites = CAPACITES_ASSISTANT;
  protected urlPhoto = urlPhoto;
  private photosReserver: Record<string, string> = { // → une photo qui représente la ville sans légende (pourLaVille)
    marrakech: 'marrakech-koutoubia-atlas', lisbonne: 'lisbonne-tram-ruelle', chefchaouen: 'chefchaouen-ruelle-escaliers-bleus',
    fes: 'fes-arche-vue-medina', agadir: 'agadir-plage-dromadaire', tanger: 'tanger-remparts-medina',
  };
  protected villesReserver = VILLES.map((id) => ({ id, nom: DESTINATIONS[id] ?? id, photo: PHOTOS.find((p) => p.nom === this.photosReserver[id]) ?? null }));
  protected preferences = signal<PreferencesVoyageur | null>(null);
  protected rythmes: Partial<Record<string, string>> = { calme: 'Calme', modere: 'Modéré', soutenu: 'Soutenu' };

  /** Envoie un exemple à l'écran Assistant, qui ouvre une nouvelle conversation avec. */
  protected demander(question: string): void {
    this.router.navigate(['/assistant'], { state: { question } });
  }

  ngOnInit(): void {
    if (this.auth.aLeRole('voyageur')) {
      this.preferencesService.lire().subscribe({ next: (p) => this.preferences.set(p), error: () => this.preferences.set(null) });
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

  protected joursAvant = joursAvant;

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

  /** « Fès · Chefchaouen » quand l'itinéraire passe par plusieurs villes. */
  protected villes(v: Voyage): string {
    const ids = v.itineraires?.length ? v.itineraires.map((it) => it.destination) : [v.destination];
    return [...new Set(ids)].map((id) => this.destinations[id] ?? id).join(' · ');
  }

  /** Puce posée sur la photo : « Dans 3 jours », « En cours » ou « Terminé ». */
  protected moment(v: Voyage): string {
    const avant = joursAvant(v.date_debut);
    if (joursAvant(v.date_fin) < 0) return 'Terminé';
    if (avant <= 0) return 'En cours';
    return avant === 1 ? 'Demain' : `Dans ${avant} jours`;
  }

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
