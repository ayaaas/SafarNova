import { Component, computed, effect, inject, input, OnInit, output, signal, untracked } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { MatButtonModule } from '@angular/material/button';
import { MatFormFieldModule } from '@angular/material/form-field';
import { MatIconModule } from '@angular/material/icon';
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
 *
 * `barre` : une ligne blanche arrondie (destination, départ, retour, voyageurs, budget), posée sur la photo d'accueil.
 */
@Component({
  selector: 'app-formulaire-voyage',
  imports: [FormsModule, MatButtonModule, MatFormFieldModule, MatIconModule, MatInputModule, MatSelectModule],
  template: `
    @if (barre()) {
      <form class="barre" #fb="ngForm" (ngSubmit)="creer()" aria-label="Créer un voyage">
        <label class="champ">
          <mat-icon>place</mat-icon>
          <span><small>Destination</small>
            <select name="destination" [(ngModel)]="v.destination" required>
              @for (d of destinations; track d[0]) { <option [value]="d[0]">{{ d[1] }}</option> }
            </select></span>
        </label>
        <label class="champ">
          <mat-icon>calendar_today</mat-icon>
          <span><small>Départ</small><input type="date" name="debut" [(ngModel)]="v.date_debut" (ngModelChange)="ajusterFin()" [min]="aujourdhui" required /></span>
        </label>
        <label class="champ">
          <mat-icon>event</mat-icon>
          <span><small>Retour</small><input type="date" name="fin" [(ngModel)]="v.date_fin" [min]="finMinimale()" required /></span>
        </label>
        <label class="champ">
          <mat-icon>group</mat-icon>
          <span><small>Voyageurs</small><input type="number" name="voyageurs" [(ngModel)]="v.nb_voyageurs" min="1" max="50" required /></span>
        </label>
        <label class="champ">
          <mat-icon>payments</mat-icon>
          <span><small>Budget <i>facultatif</i></small><input type="number" name="budget" [(ngModel)]="v.budget_mad" min="1" placeholder="MAD" /></span>
        </label>
        <button mat-flat-button type="submit" [disabled]="fb.invalid || envoi()">
          {{ envoi() ? 'Création…' : 'Créer le voyage' }} <mat-icon iconPositionEnd>arrow_forward</mat-icon>
        </button>
      </form>
      @if (erreur()) { <p class="erreur-page erreur-barre" role="alert">{{ erreur() }}</p> }
    } @else {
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
    }
  `,
  styles: `
    :host { display: block; }
    .champs { display: grid; grid-template-columns: repeat(auto-fit, minmax(165px, 1fr)); gap: 0 12px; }
    .boutons { display: flex; gap: 8px; flex-wrap: wrap; }
    .erreur-page { margin: 0 0 12px; }

    // Variante « barre »
    .barre { display: grid; grid-template-columns: minmax(0, 1.25fr) repeat(2, minmax(0, 1fr)) minmax(0, .8fr) minmax(0, 1fr) auto; align-items: center;
      background: #fff; border-radius: 999px; padding: 10px 10px 10px 30px; box-shadow: 0 18px 50px rgba(58, 30, 19, .16); }
    .champ { display: flex; align-items: center; gap: 12px; min-width: 0; padding: 6px 18px; border-left: 1px solid var(--sn-bord); cursor: text; }
    .champ:first-child { border-left: 0; padding-left: 0; }
    .champ .mat-icon { flex: none; color: var(--sn-principale); }
    .champ > span { display: flex; flex-direction: column; gap: 2px; min-width: 0; flex: 1; }
    .champ small { font-size: .78rem; font-weight: 600; color: var(--sn-encre); }
    .champ small i { font-style: normal; font-weight: 400; color: var(--sn-gris); }
    .champ input, .champ select { width: 100%; min-width: 0; padding: 2px 0; border: 0; outline: 0; background: none; font: inherit; font-size: .9rem; color: var(--sn-gris); }
    .champ select { cursor: pointer; }
    .champ:focus-within small, .champ:focus-within .mat-icon { color: var(--sn-accent); } // → le champ actif se voit au clavier
    .barre button { height: 52px; padding: 0 24px; white-space: nowrap; }
    .erreur-barre { margin: 14px 0 0; }
    @media (max-width: 1000px) {
      .barre { grid-template-columns: 1fr 1fr; gap: 8px; padding: 14px; border-radius: 24px; }
      .champ, .champ:first-child { padding: 10px 14px; border: 1px solid var(--sn-bord); border-radius: 14px; }
      .barre button { grid-column: 1 / -1; }
    }
    @media (max-width: 520px) { .barre { grid-template-columns: 1fr; } }
  `,
})
export class FormulaireVoyage implements OnInit {
  private service = inject(VoyagesService);

  itineraire = input<Itineraire | null>(null);
  depart = input<Partial<NouveauVoyage>>({}); // → valeurs proposées (ex. dates d'une réservation)
  annulable = input(false);
  barre = input(false); // → ligne arrondie posée sur la photo d'accueil
  cree = output<Voyage>();
  annule = output<void>();

  protected destinations = Object.entries(DESTINATIONS).filter(([id]) => id !== 'toutes');
  protected aujourdhui = dansJours(0);
  protected envoi = signal(false);
  protected erreur = signal<string | null>(null);
  protected v: NouveauVoyage = { destination: 'lisbonne', date_debut: dansJours(30), date_fin: dansJours(33), nb_voyageurs: 2, budget_mad: null };
  private joursProgramme = computed(() => this.itineraire()?.jours.length ?? 1);

  constructor() {
    // Valeurs proposées après coup (ex. « Créer un voyage à ces dates » sur une réservation) : le formulaire les reprend
    effect(() => {
      const depart = this.depart();
      untracked(() => {
        if (!Object.keys(depart).length) return;
        this.v = { ...this.v, ...depart };
        this.erreur.set(null);
      });
    });
  }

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
