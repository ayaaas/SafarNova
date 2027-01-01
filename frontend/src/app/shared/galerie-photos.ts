import { Component, DestroyRef, ElementRef, inject, input, signal, viewChild } from '@angular/core';
import { MatButtonModule } from '@angular/material/button';
import { MatIconModule } from '@angular/material/icon';
import { legende, Photo, urlPhoto } from './photos';

/**
 * Bande de photos légendées qui défile doucement (une photo toutes les `intervalle` ms, retour au début à la fin).
 * Pause au survol ou au clavier, flèches pour avancer, immobile si l'utilisateur réduit les animations.
 *
 *   <app-galerie-photos titre="Agadir en images" [photos]="photos" />
 */
@Component({
  selector: 'app-galerie-photos',
  imports: [MatButtonModule, MatIconModule],
  template: `
    <section class="galerie" [attr.aria-label]="titre()" (mouseenter)="pause.set(true)" (mouseleave)="pause.set(false)"
             (focusin)="pause.set(true)" (focusout)="pause.set(false)">
      <header>
        <h2>{{ titre() }}</h2>
        <div class="fleches">
          <button mat-icon-button type="button" (click)="defiler(-1)" aria-label="Photos précédentes"><mat-icon>arrow_back</mat-icon></button>
          <button mat-icon-button type="button" (click)="defiler(1)" aria-label="Photos suivantes"><mat-icon>arrow_forward</mat-icon></button>
        </div>
      </header>
      <ul class="bande" #bande>
        @for (ph of photos(); track ph.nom) {
          <li>
            <img [src]="url(ph)" [alt]="ph.alt" loading="lazy" />
            <span class="legende">{{ legendeDe(ph) }}</span>
          </li>
        }
      </ul>
    </section>
  `,
  styles: `
    :host { display: block; }
    header { display: flex; align-items: baseline; justify-content: space-between; gap: 12px; margin-bottom: 18px; }
    h2 { margin: 0; font-size: 1.9rem; }
    .fleches { display: flex; gap: 6px; }
    .fleches button { border: 1px solid var(--sn-bord); }
    .bande { position: relative; list-style: none; margin: 0; padding: 0 0 6px; display: flex; gap: 16px; overflow-x: auto; scroll-snap-type: x mandatory;
      scroll-behavior: smooth; scrollbar-width: none; }
    .bande::-webkit-scrollbar { display: none; }
    li { flex: none; width: min-content; scroll-snap-align: start; display: flex; flex-direction: column; gap: 8px; }
    img { height: 280px; width: auto; max-width: 440px; min-width: 190px; object-fit: cover; border-radius: 18px; display: block;
      background: var(--sn-doux); transition: transform .4s ease; }
    li:hover img { transform: translateY(-3px); }
    .legende { font-size: .8rem; color: var(--sn-gris); padding-left: 2px; }
    @media (max-width: 700px) { img { height: 220px; max-width: 300px; } h2 { font-size: 1.5rem; } }
  `,
})
export class GaleriePhotosComponent {
  titre = input.required<string>();
  photos = input<Photo[]>([]);
  intervalle = input(5000);

  protected pause = signal(false);
  protected legendeDe = legende;
  private bande = viewChild<ElementRef<HTMLElement>>('bande');
  private prochain?: ReturnType<typeof setTimeout>;

  constructor() {
    if (typeof matchMedia !== 'undefined' && matchMedia('(prefers-reduced-motion: reduce)').matches) return;
    const avancer = () => {
      if (!this.pause() && !document.hidden) this.defiler(1, true);
      this.prochain = setTimeout(avancer, this.intervalle());
    };
    this.prochain = setTimeout(avancer, this.intervalle());
    inject(DestroyRef).onDestroy(() => clearTimeout(this.prochain));
  }

  protected url(photo: Photo): string {
    return urlPhoto(photo);
  }

  /** Avance ou recule d'une photo (flèches) ; en défilement automatique, revient au début à la fin de la bande. */
  protected defiler(sens: 1 | -1, automatique = false): void {
    const bande = this.bande()?.nativeElement;
    if (!bande) return;
    const fin = bande.scrollLeft + bande.clientWidth >= bande.scrollWidth - 4;
    if (automatique && fin) {
      bande.scrollTo({ left: 0 });
      return;
    }
    const elements = Array.from(bande.children) as HTMLElement[];
    const depart = bande.getBoundingClientRect().left;
    const courant = elements.findIndex((e) => e.getBoundingClientRect().left - depart >= -4);
    const cible = elements[Math.min(Math.max((courant < 0 ? 0 : courant) + sens, 0), elements.length - 1)];
    if (cible) bande.scrollTo({ left: cible.offsetLeft }); // → la bande est en position relative : offsetLeft part de son bord
  }
}
