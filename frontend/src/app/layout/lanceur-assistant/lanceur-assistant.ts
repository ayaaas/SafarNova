import { Component, inject, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { MatButtonModule } from '@angular/material/button';
import { MatIconModule } from '@angular/material/icon';
import { Router } from '@angular/router';
import { EXEMPLES_ASSISTANT } from '../../shared/assistant';

/**
 * Bouton flottant de l'assistant (voyageur) : ouvre un petit panneau avec des exemples et un champ de saisie.
 * La question choisie part vers l'écran Assistant, qui l'envoie dans une nouvelle conversation.
 */
@Component({
  selector: 'app-lanceur-assistant',
  imports: [FormsModule, MatButtonModule, MatIconModule],
  template: `
    @if (ouvert()) {
      <section class="panneau" role="dialog" aria-label="Assistant de voyage" (keydown.escape)="ouvert.set(false)">
        <header>
          <span class="avatar"><mat-icon>auto_awesome</mat-icon></span>
          <div>
            <strong>Votre assistant de voyage</strong>
            <small>Itinéraires tirés des guides, offres disponibles, réservations après votre accord.</small>
          </div>
          <button mat-icon-button type="button" (click)="ouvert.set(false)" aria-label="Fermer"><mat-icon>close</mat-icon></button>
        </header>
        <div class="exemples">
          @for (e of exemples; track e.texte) {
            <button type="button" (click)="demander(e.texte)"><mat-icon>{{ e.icone }}</mat-icon> {{ e.texte }}</button>
          }
        </div>
        <form (ngSubmit)="demander(question)">
          <input name="question" [(ngModel)]="question" placeholder="Décrivez votre envie…" aria-label="Votre question" autocomplete="off" />
          <button mat-icon-button type="submit" [disabled]="!question.trim()" aria-label="Envoyer"><mat-icon>arrow_upward</mat-icon></button>
        </form>
      </section>
    }
    <button class="bouton" type="button" (click)="ouvert.set(!ouvert())" [attr.aria-expanded]="ouvert()"
            [attr.aria-label]="ouvert() ? 'Fermer l’assistant' : 'Demander à l’assistant'">
      <mat-icon>{{ ouvert() ? 'close' : 'auto_awesome' }}</mat-icon>
      @if (!ouvert()) { <span>Demander à l'assistant</span> }
    </button>
  `,
  styles: `
    :host { position: fixed; right: 24px; bottom: 24px; z-index: 20; display: flex; flex-direction: column; align-items: flex-end; gap: 12px; }
    .bouton { display: flex; align-items: center; gap: 8px; height: 52px; padding: 0 20px 0 16px; border: 0; border-radius: 999px; cursor: pointer;
      background: var(--sn-accent); color: #fff; font: inherit; font-weight: 500; box-shadow: 0 10px 30px color-mix(in srgb, var(--sn-accent) 30%, transparent);
      transition: transform .2s; }
    .bouton:hover { transform: translateY(-2px); background: var(--sn-accent-fonce); }
    .bouton[aria-expanded='true'] { width: 52px; padding: 0; justify-content: center; }
    .panneau { width: min(380px, calc(100vw - 48px)); background: #fff; border-radius: 22px; padding: 18px; box-shadow: 0 24px 60px rgba(58,30,19,.2);
      border: 1px solid var(--sn-bord); animation: apparition .2s ease-out; }
    @keyframes apparition { from { opacity: 0; transform: translateY(8px); } }
    header { display: grid; grid-template-columns: auto 1fr auto; gap: 12px; align-items: start; margin-bottom: 14px; }
    header strong { display: block; font-family: var(--sn-serif); font-weight: 400; font-size: 1.25rem; }
    header small { color: var(--sn-gris); line-height: 1.4; }
    .avatar { display: grid; place-items: center; width: 38px; height: 38px; border-radius: 50%; background: var(--sn-principale); color: #fff; }
    .avatar .mat-icon { font-size: 20px; width: 20px; height: 20px; }
    .exemples { display: grid; gap: 6px; margin-bottom: 14px; }
    .exemples button { display: flex; align-items: center; gap: 10px; text-align: left; padding: 10px 12px; border: 1px solid var(--sn-bord);
      border-radius: 14px; background: #fff; font: inherit; font-size: .88rem; color: var(--sn-encre); cursor: pointer; transition: border-color .15s, background .15s; }
    .exemples button:hover { border-color: var(--sn-accent); color: var(--sn-accent-fonce); }
    .exemples .mat-icon { font-size: 18px; width: 18px; height: 18px; color: var(--sn-principale); }
    form { display: flex; align-items: center; gap: 6px; border: 1px solid var(--sn-bord); border-radius: 999px; padding: 4px 4px 4px 16px; }
    form:focus-within { border-color: var(--sn-accent); }
    input { flex: 1; min-width: 0; border: 0; outline: 0; font: inherit; background: none; }
    form button { background: var(--sn-accent); color: #fff; }
    form button:disabled { background: var(--sn-doux); color: var(--sn-gris); }
    @media (max-width: 700px) { :host { right: 16px; bottom: 16px; } .bouton span { display: none; } .bouton { width: 52px; padding: 0; justify-content: center; } }
  `,
})
export class LanceurAssistant {
  private router = inject(Router);
  protected ouvert = signal(false);
  protected question = '';
  protected exemples = EXEMPLES_ASSISTANT.slice(0, 3);

  protected demander(question: string): void {
    const texte = question.trim();
    if (!texte) return;
    this.ouvert.set(false);
    this.question = '';
    this.router.navigate(['/assistant'], { state: { question: texte } }); // → l'écran Assistant l'envoie à l'arrivée
  }
}
