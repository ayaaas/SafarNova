import { Component, computed, inject, input, OnInit, output, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { MatButtonModule } from '@angular/material/button';
import { MatFormFieldModule } from '@angular/material/form-field';
import { MatInputModule } from '@angular/material/input';
import { MatSelectModule } from '@angular/material/select';
import { messageErreur } from '../core/erreurs';
import { Itineraire, Voyage } from '../core/modeles';
import { NouveauVoyage, VoyagesService } from '../services/voyages.service';
import { dansJours, plusJours } from './dates';
import { DESTINATIONS } from './libelles';

/**
 * Création d'un voyage. Avec un programme de l'assistant, la destination et la durée sont connues :
 * il ne reste que la date de départ, le nombre de voyageurs et le budget.
 *
 *   <app-formulaire-voyage [itineraire]="programme" (cree)="voyageCree($event)" />
 */
@Component({
  selector: 'app-formulaire-voyage',
  imports: [FormsModule, MatButtonModule, MatFormFieldModule, MatInputModule, MatSelectModule],
  template: `
    <form #f="ngForm" (ngSubmit)="creer()">
      <div class="champs">
        @if (!itineraire()) {
          <mat-form-field appearance="outline">
            <mat-label>Destination</mat-label>
            <mat-select name="destination" [(ngModel)]="v.destination" required>
              @for (d of destinations; track d[0]) { <mat-option [value]="d[0]">{{ d[1] }}</mat-option> }
            </mat-select>
          </mat-form-field>
        }
        <mat-form-field appearance="outline">
          <mat-label>Départ</mat-label>
          <input matInput type="date" name="debut" [(ngModel)]="v.date_debut" (ngModelChange)="ajusterFin()" [min]="aujourdhui" required />
        </mat-form-field>
        <mat-form-field appearance="outline">
          <mat-label>Retour</mat-label>
          <input matInput type="date" name="fin" [(ngModel)]="v.date_fin" [min]="finMinimale()" required />
        </mat-form-field>
        <mat-form-field appearance="outline">
          <mat-label>Voyageurs</mat-label>
          <input matInput type="number" name="voyageurs" [(ngModel)]="v.nb_voyageurs" min="1" max="50" required />
        </mat-form-field>
        <mat-form-field appearance="outline">
          <mat-label>Budget</mat-label>
          <input matInput type="number" name="budget" [(ngModel)]="v.budget_mad" min="1" />
          <span matTextSuffix>MAD</span>
          <mat-hint>facultatif</mat-hint>
        </mat-form-field>
      </div>
      @if (erreur()) { <p class="erreur-page" role="alert">{{ erreur() }}</p> }
      <div class="boutons">
        <button mat-flat-button type="submit" [disabled]="f.invalid || envoi()">{{ itineraire() ? 'Enregistrer dans Mes voyages' : 'Créer le voyage' }}</button>
        @if (annulable()) { <button mat-button type="button" (click)="annule.emit()">Annuler</button> }
      </div>
    </form>
  `,
  styles: `
    :host { display: block; }
    .champs { display: grid; grid-template-columns: repeat(auto-fit, minmax(165px, 1fr)); gap: 0 12px; }
    .boutons { display: flex; gap: 8px; flex-wrap: wrap; }
    .erreur-page { margin: 0 0 12px; }
  `,
})
export class FormulaireVoyage implements OnInit {
  private service = inject(VoyagesService);

  itineraire = input<Itineraire | null>(null);
  depart = input<Partial<NouveauVoyage>>({}); // → valeurs proposées (ex. dates d'une réservation)
  annulable = input(false);
  cree = output<Voyage>();
  annule = output<void>();

  protected destinations = Object.entries(DESTINATIONS).filter(([id]) => id !== 'toutes');
  protected aujourdhui = dansJours(0);
  protected envoi = signal(false);
  protected erreur = signal<string | null>(null);
  protected v: NouveauVoyage = { destination: 'lisbonne', date_debut: dansJours(30), date_fin: dansJours(33), nb_voyageurs: 2, budget_mad: null };
  private joursProgramme = computed(() => this.itineraire()?.jours.length ?? 1);

  ngOnInit(): void {
    this.v = { ...this.v, ...this.depart() };
    if (this.itineraire()) this.v = { ...this.v, destination: this.itineraire()!.destination, date_fin: this.finMinimale() };
  }

  /** Le séjour est au moins aussi long que le programme. */
  protected finMinimale(): string {
    return this.v.date_debut ? plusJours(this.v.date_debut, this.joursProgramme() - 1) : this.aujourdhui;
  }

  protected ajusterFin(): void {
    if (this.v.date_debut && (this.itineraire() || !this.v.date_fin || this.v.date_fin < this.v.date_debut)) this.v.date_fin = this.finMinimale();
  }

  protected creer(): void {
    if (this.envoi()) return;
    this.envoi.set(true);
    this.erreur.set(null);
    this.service.creer({ ...this.v, budget_mad: this.v.budget_mad || null, itineraire: this.itineraire() }).subscribe({
      next: (voyage) => {
        this.envoi.set(false);
        this.cree.emit(voyage);
      },
      error: (e) => {
        this.envoi.set(false);
        this.erreur.set(messageErreur(e));
      },
    });
  }
}
