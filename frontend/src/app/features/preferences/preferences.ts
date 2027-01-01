import { Component, inject, OnInit, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { MatButtonModule } from '@angular/material/button';
import { MatButtonToggleModule } from '@angular/material/button-toggle';
import { MatChipsModule } from '@angular/material/chips';
import { MatFormFieldModule } from '@angular/material/form-field';
import { MatIconModule } from '@angular/material/icon';
import { MatInputModule } from '@angular/material/input';
import { MatProgressBarModule } from '@angular/material/progress-bar';
import { MatSlideToggleModule } from '@angular/material/slide-toggle';
import { MatSnackBar, MatSnackBarModule } from '@angular/material/snack-bar';
import { messageErreur } from '../../core/erreurs';
import { PreferencesService, PreferencesVoyageur } from '../../services/preferences.service';

const INTERETS = ['architecture', 'histoire', 'gastronomie', 'artisanat', 'nature', 'plage', 'culture', 'shopping', 'photographie', 'famille'];

/** Préférences du voyageur, lues par l'assistant pour ses suggestions et ses itinéraires. */
@Component({
  selector: 'app-preferences',
  imports: [FormsModule, MatButtonModule, MatButtonToggleModule, MatChipsModule, MatFormFieldModule, MatIconModule, MatInputModule,
    MatProgressBarModule, MatSlideToggleModule, MatSnackBarModule],
  templateUrl: './preferences.html',
  styleUrl: './preferences.scss',
})
export class Preferences implements OnInit {
  private service = inject(PreferencesService);
  private snackBar = inject(MatSnackBar);

  protected preferences = signal<PreferencesVoyageur | null>(null);
  protected interets = signal<string[]>(INTERETS);
  protected erreur = signal<string | null>(null);
  protected envoi = signal(false);
  protected autre = '';

  ngOnInit(): void {
    this.service.lire().subscribe({ next: (p) => this.afficher(p), error: (e) => this.erreur.set(messageErreur(e)) });
  }

  protected ajouterInteret(): void {
    const interet = this.autre.trim().toLowerCase();
    const preferences = this.preferences();
    if (!interet || !preferences) return;
    this.interets.update((liste) => [...new Set([...liste, interet])]);
    if (!preferences.centres_interet.includes(interet)) preferences.centres_interet = [...preferences.centres_interet, interet];
    this.autre = '';
  }

  protected enregistrer(): void {
    const p = this.preferences();
    if (!p || this.envoi()) return;
    this.envoi.set(true);
    this.erreur.set(null);
    this.service.enregistrer({ ...p, ville_depart: p.ville_depart.trim(), composition_groupe: p.composition_groupe?.trim() || null }).subscribe({
      next: (enregistrees) => {
        this.afficher(enregistrees);
        this.envoi.set(false);
        this.snackBar.open('Préférences enregistrées', 'OK', { duration: 4000 });
      },
      error: (e) => {
        this.erreur.set(messageErreur(e));
        this.envoi.set(false);
      },
    });
  }

  private afficher(p: PreferencesVoyageur): void {
    this.interets.set([...new Set([...INTERETS, ...p.centres_interet])]);
    this.preferences.set(p);
  }
}
