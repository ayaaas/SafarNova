import { DatePipe } from '@angular/common';
import { Component, computed, inject, input, OnInit, signal } from '@angular/core';
import { MatButtonModule } from '@angular/material/button';
import { MatFormFieldModule } from '@angular/material/form-field';
import { MatIconModule } from '@angular/material/icon';
import { MatSelectModule } from '@angular/material/select';
import { RouterLink } from '@angular/router';
import { messageErreur } from '../../core/erreurs';
import { Itineraire, Voyage } from '../../core/modeles';
import { ChatService } from '../../services/chat.service';
import { VoyagesService } from '../../services/voyages.service';
import { DESTINATIONS } from '../../shared/libelles';
import { FormulaireVoyage } from '../../shared/formulaire-voyage';
import { MadPipe } from '../../shared/mad.pipe';
import { photoJour, photoVille, urlPhoto } from '../../shared/photos';
import { SourceComponent } from '../../shared/source';
import { dansJours } from '../../shared/dates';

/** Itinéraire proposé par l'assistant : jours, étapes sourcées et enregistrement dans un voyage. */
@Component({
  selector: 'app-carte-itineraire',
  imports: [DatePipe, RouterLink, MatButtonModule, MatFormFieldModule, MatIconModule, MatSelectModule, MadPipe, SourceComponent, FormulaireVoyage],
  templateUrl: './carte-itineraire.html',
  styleUrl: './carte-itineraire.scss',
})
export class CarteItineraire implements OnInit {
  private chat = inject(ChatService);
  private voyagesService = inject(VoyagesService);

  itineraire = input.required<Itineraire>();

  protected destinations = DESTINATIONS;
  protected voyages = signal<Voyage[]>([]);
  protected voyageId = signal<number | null>(null);
  protected enregistreDans = signal<number | null>(null);
  protected charge = signal(false); // → liste des voyages lue : on sait quoi proposer
  protected envoi = signal(false);
  protected erreur = signal<string | null>(null);

  // Photos : une vue de la ville en tête, puis pour chaque jour le lieu visité s'il est photographié, sinon une autre vue
  protected urlPhoto = urlPhoto;
  protected photoTete = computed(() => photoVille(this.itineraire().destination, 0, true));
  protected photosJours = computed(() => {
    const dejaVues = new Set<string>(this.photoTete() ? [this.photoTete()!.nom] : []);
    return this.itineraire().jours.map((j) => photoJour(this.itineraire().destination, j.etapes.map((e) => e.passage_id), dejaVues));
  });

  /** Cet enregistrement écraserait-il un itinéraire de la même destination ? */
  protected remplace = computed(() => {
    const voyage = this.voyages().find((v) => v.id === this.voyageId());
    return !!voyage?.itineraires?.some((i) => i.destination === this.itineraire().destination);
  });

  ngOnInit(): void {
    this.voyagesService.lister().subscribe({
      next: (voyages) => {
        const aVenir = voyages.filter((v) => v.date_fin >= dansJours(0));
        this.voyages.set(aVenir);
        this.voyageId.set(aVenir.find((v) => v.destination === this.itineraire().destination)?.id ?? null);
        this.charge.set(true);
      },
      error: () => this.charge.set(true), // → on peut toujours créer un nouveau voyage
    });
  }

  protected choisir(id: number | null): void {
    this.voyageId.set(id);
    this.enregistreDans.set(null);
    this.erreur.set(null);
  }

  protected enregistrer(): void {
    const id = this.voyageId();
    if (id === null || this.envoi()) return;
    this.envoi.set(true);
    this.erreur.set(null);
    this.chat.enregistrerItineraire(id, this.itineraire()).subscribe({
      next: (voyage) => {
        this.voyages.update((liste) => liste.map((v) => (v.id === voyage.id ? voyage : v)));
        this.enregistreDans.set(voyage.id);
        this.envoi.set(false);
      },
      error: (e) => {
        this.erreur.set(messageErreur(e));
        this.envoi.set(false);
      },
    });
  }
}
