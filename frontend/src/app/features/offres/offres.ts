import { DatePipe } from '@angular/common';
import { Component, computed, inject, input, OnInit, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { MatButtonModule } from '@angular/material/button';
import { MatButtonToggleModule } from '@angular/material/button-toggle';
import { MatFormFieldModule } from '@angular/material/form-field';
import { MatIconModule } from '@angular/material/icon';
import { MatInputModule } from '@angular/material/input';
import { MatProgressBarModule } from '@angular/material/progress-bar';
import { MatSelectModule } from '@angular/material/select';
import { RouterLink } from '@angular/router';
import { AuthService } from '../../core/auth.service';
import { messageErreur } from '../../core/erreurs';
import { TypeOffre, Voyage } from '../../core/modeles';
import { OffresService, OffreTrouvee, RechercheOffres, ReservationCreee } from '../../services/offres.service';
import { VoyagesService } from '../../services/voyages.service';
import { dansJours, nuits } from '../../shared/dates';
import { DESTINATIONS, TYPES_OFFRE } from '../../shared/libelles';
import { MadPipe } from '../../shared/mad.pipe';
import { FondDessinsComponent } from '../../shared/fond-dessins';
import { PhotoHeroComponent } from '../../shared/photo-hero';
import { photosCarrousel } from '../../shared/photos';
import { OFFRE_AGENCE, PRESENTATION_VILLES } from '../../shared/villes';

/**
 * Offres de l'agence (hébergements, transports, activités) aux dates voulues, avec les places restantes.
 * Le voyageur peut réserver lui-même après un récapitulatif (menu « Réserver ») ; le conseiller consulte le catalogue.
 */
@Component({
  selector: 'app-offres',
  imports: [DatePipe, FormsModule, RouterLink, MatButtonModule, MatButtonToggleModule, MatFormFieldModule, MatIconModule, MatInputModule,
    MatProgressBarModule, MatSelectModule, MadPipe, PhotoHeroComponent, FondDessinsComponent],
  templateUrl: './offres.html',
  styleUrl: './offres.scss',
})
export class Offres implements OnInit {
  private service = inject(OffresService);
  private voyagesService = inject(VoyagesService);
  protected auth = inject(AuthService);

  destination = input<string>(); // → ?destination=fes dans l'adresse (liens des villes du tableau de bord)

  protected types = Object.entries(TYPES_OFFRE) as [TypeOffre, { libelle: string; icone: string }][];
  protected typesOffre = TYPES_OFFRE;
  protected destinations = Object.entries(DESTINATIONS).filter(([id]) => id !== 'toutes');
  protected nomsDestinations = DESTINATIONS;
  protected aujourdhui = dansJours(0);

  protected voyages = signal<Voyage[]>([]);
  protected criteres: RechercheOffres = {
    type_offre: 'hebergement', destination: 'lisbonne', date_debut: dansJours(30), date_fin: dansJours(33), nb_voyageurs: 2, prix_max: null,
  };

  protected recherche = signal<RechercheOffres | null>(null); // → critères des résultats affichés
  protected offres = signal<OffreTrouvee[]>([]);
  protected chargement = signal(false);
  protected erreur = signal<string | null>(null);

  protected choisie = signal<string | null>(null); // → offre dont le récapitulatif est ouvert
  protected envoi = signal(false);
  protected erreurReservation = signal<string | null>(null);
  protected creee = signal<(ReservationCreee & { titre: string }) | null>(null);

  protected nbDisponibles = computed(() => this.offres().filter((o) => o.disponible).length);

  // Bandeau : photos de la destination choisie dans le formulaire
  protected ville = signal(this.criteres.destination);
  protected photos = computed(() => photosCarrousel([this.ville()], 8));
  protected presentation = computed(() => [PRESENTATION_VILLES[this.ville()], OFFRE_AGENCE].filter(Boolean).join('\n')); // → la ville, puis ce que propose l'agence, à la ligne
  protected etapes = [
    { titre: 'Choisissez', texte: 'Le type d’offre, la destination, vos dates et le nombre de voyageurs.' },
    { titre: 'Comparez', texte: 'Les places restantes à ces dates et le prix total pour votre groupe.' },
    { titre: 'Réservez', texte: 'Après un récapitulatif ; la réservation apparaît dans votre voyage.' },
  ];

  ngOnInit(): void {
    const choisie = this.destination();
    if (choisie && this.nomsDestinations[choisie] && choisie !== 'toutes') {
      this.criteres.destination = choisie;
      this.ville.set(choisie);
    }
    if (!this.auth.aLeRole('voyageur')) return;
    this.voyagesService.lister().subscribe({
      next: (voyages) => this.voyages.set(voyages.filter((v) => v.date_debut >= this.aujourdhui)),
      error: () => this.voyages.set([]), // → le raccourci disparaît, la recherche reste possible
    });
  }

  protected remplirDepuis(voyage: Voyage): void {
    this.ville.set(voyage.destination);
    this.criteres = { ...this.criteres, destination: voyage.destination, date_debut: voyage.date_debut,
      date_fin: this.criteres.type_offre === 'activite' ? voyage.date_debut : voyage.date_fin, nb_voyageurs: voyage.nb_voyageurs };
  }

  /** Une activité dure un seul jour ; un hébergement au moins une nuit. */
  protected ajusterFin(): void {
    const c = this.criteres;
    if (c.type_offre === 'activite') c.date_fin = c.date_debut;
    else if (c.date_debut && (!c.date_fin || c.date_fin <= c.date_debut)) {
      const fin = new Date(Date.parse(c.date_debut) + 86_400_000);
      c.date_fin = fin.toISOString().slice(0, 10);
    }
  }

  protected rechercher(): void {
    if (this.chargement()) return;
    const criteres = { ...this.criteres };
    this.chargement.set(true);
    this.erreur.set(null);
    this.creee.set(null);
    this.choisie.set(null);
    this.service.rechercher(criteres).subscribe({
      next: (offres) => {
        this.offres.set(offres);
        this.recherche.set(criteres);
        this.chargement.set(false);
      },
      error: (e) => {
        this.recherche.set(null);
        this.erreur.set(messageErreur(e));
        this.chargement.set(false);
      },
    });
  }

  protected total(offre: OffreTrouvee, r: RechercheOffres): number {
    return offre.tarif_mad * (offre.unite === 'nuit' ? nuits(r.date_debut, r.date_fin) : r.nb_voyageurs);
  }

  protected calcul(offre: OffreTrouvee, r: RechercheOffres): string {
    return offre.unite === 'nuit' ? `${nuits(r.date_debut, r.date_fin)} nuit(s), une chambre` : `${r.nb_voyageurs} personne(s)`;
  }

  protected choisir(reference: string | null): void {
    this.choisie.set(reference);
    this.erreurReservation.set(null);
  }

  protected reserver(offre: OffreTrouvee, r: RechercheOffres): void {
    if (this.envoi()) return;
    this.envoi.set(true);
    this.erreurReservation.set(null);
    this.service.reserver(offre.reference, r.date_debut, r.date_fin, r.nb_voyageurs).subscribe({
      next: (reservation) => {
        this.envoi.set(false);
        this.rechercher(); // → met à jour les places restantes
        this.creee.set({ ...reservation, titre: offre.titre });
      },
      error: (e) => {
        this.envoi.set(false);
        this.erreurReservation.set(messageErreur(e));
      },
    });
  }
}
