import { Component, DestroyRef, ElementRef, inject, input, signal, viewChild } from '@angular/core';
import { MatButtonModule } from '@angular/material/button';
import { MatIconModule } from '@angular/material/icon';

/**
 * Rangée de cartes qui défile, comme la galerie de photos : flèches, doigt ou défilement automatique.
 * Pause au survol ou au clavier ; immobile si tout tient à l'écran ou si l'utilisateur réduit les animations.
 *
 *   <app-bande-defilante titre="À venir"> …cartes… </app-bande-defilante>
 */
@Component({
  selector: 'app-bande-defilante',
  imports: [MatButtonModule, MatIconModule],
  template: `
    <section [attr.aria-label]="titre()" (mouseenter)="pause.set(true)" (mouseleave)="pause.set(false)"
             (focusin)="pause.set(true)" (focusout)="pause.set(false)" (touchstart)="pause.set(true)">
      <header>
        <h2>{{ titre() }}</h2>
        @if (deborde()) {
          <div class="fleches">
            <button mat-icon-button type="button" (click)="defiler(-1)" aria-label="Précédent"><mat-icon>arrow_back</mat-icon></button>
            <button mat-icon-button type="button" (click)="defiler(1)" aria-label="Suivant"><mat-icon>arrow_forward</mat-icon></button>
          </div>
        }
      </header>
      <div class="bande" #bande><ng-content /></div>
    </section>
  `,
  styles: `
    :host { display: block; }
    header { display: flex; align-items: center; justify-content: space-between; gap: 12px; min-height: 48px; margin-bottom: 12px; }
    h2 { margin: 0; }
    .fleches { display: flex; gap: 6px; }
    .fleches button { border: 1px solid var(--sn-bord); }
    .bande { position: relative; display: flex; gap: 32px; overflow-x: auto; padding: 4px 4px 8px; margin: 0 -4px; scroll-snap-type: x mandatory; scroll-padding-left: 4px;
      scroll-behavior: smooth; scrollbar-width: none; }
    .bande::-webkit-scrollbar { display: none; }
  `,
})
export class BandeDefilante {
  titre = input.required<string>();
  intervalle = input(5000); // → ms entre deux cartes

  protected pause = signal(false);
  protected deborde = signal(false); // → plus de cartes que de place
  private bande = viewChild.required<ElementRef<HTMLElement>>('bande');

  constructor() {
    const reduit = typeof matchMedia !== 'undefined' && matchMedia('(prefers-reduced-motion: reduce)').matches;
    let dernier = Date.now();
    const minuteur = setInterval(() => {
      const b = this.bande().nativeElement;
      this.deborde.set(b.scrollWidth > b.clientWidth + 8);
      if (reduit || this.pause() || document.hidden || !this.deborde() || Date.now() - dernier < this.intervalle()) return;
      dernier = Date.now();
      this.defiler(1, true);
    }, 400);
    inject(DestroyRef).onDestroy(() => clearInterval(minuteur));
  }

  protected defiler(sens: 1 | -1, automatique = false): void {
    const b = this.bande().nativeElement;
    if (automatique && b.scrollLeft + b.clientWidth >= b.scrollWidth - 8) {
      b.scrollTo({ left: 0 }); // → retour au début
      return;
    }
    const premiere = b.firstElementChild as HTMLElement | null;
    if (premiere) b.scrollBy({ left: sens * (premiere.offsetWidth + 32) });
  }
}
