import { NgTemplateOutlet } from '@angular/common';
import { Component, computed, input } from '@angular/core';
import { RouterLink } from '@angular/router';
import { Photo, urlPhoto } from './photos';

/**
 * Carte menée par la photo : image arrondie en haut, texte dessous. Cliquable si `lien` est donné ; sans lien,
 * elle peut contenir des boutons (ex. « Réserver » sur une offre).
 * Contenu projeté : [surPhoto] pour une puce posée sur l'image ; le reste sous le titre.
 *
 *   <app-carte-photo [photo]="photo" surtitre="Agadir · 3 nuits" titre="Agadir — 3 nuits" [lien]="['/voyages', 2]">
 *     <span surPhoto class="puce-photo">Dans 3 jours</span>
 *     <p>…</p>
 *   </app-carte-photo>
 */
@Component({
  selector: 'app-carte-photo',
  imports: [RouterLink, NgTemplateOutlet],
  template: `
    <ng-template #interieur>
      <div class="image" [style.aspect-ratio]="format()">
        @if (photo(); as ph) {
          <img [src]="url()" [alt]="ph.alt" loading="lazy" />
        }
        <div class="sur-photo"><ng-content select="[surPhoto]" /></div>
      </div>
      <div class="texte">
        @if (surtitre()) {
          <span class="surtitre-carte">{{ surtitre() }}</span>
        }
        <h3 class="titre">{{ titre() }}</h3>
        <ng-content />
      </div>
    </ng-template>
    @if (lien()) {
      <a class="carte-photo cliquable" [routerLink]="lien()"><ng-container *ngTemplateOutlet="interieur" /></a>
    } @else {
      <div class="carte-photo"><ng-container *ngTemplateOutlet="interieur" /></div>
    }
  `,
  styles: `
    :host { display: block; }
    .carte-photo { display: flex; flex-direction: column; gap: 14px; color: inherit; text-decoration: none; }
    .image { position: relative; border-radius: 18px; overflow: hidden; background: var(--sn-doux); }
    img { width: 100%; height: 100%; object-fit: cover; display: block; transition: transform .5s ease; }
    .cliquable { cursor: pointer; }
    .cliquable:hover img { transform: scale(1.035); }
    .cliquable:focus-visible { outline: 2px solid var(--sn-accent); outline-offset: 4px; border-radius: 18px; }
    .sur-photo { position: absolute; top: 12px; left: 12px; right: 12px; display: flex; gap: 6px; flex-wrap: wrap; }
    .texte { display: flex; flex-direction: column; gap: 6px; padding: 0 2px; }
    .surtitre-carte { font-size: .75rem; font-weight: 600; letter-spacing: .12em; text-transform: uppercase; color: var(--sn-gris); }
    .titre { margin: 0; font-family: var(--sn-serif); font-weight: 400; font-size: 1.4rem; line-height: 1.2; letter-spacing: -0.01em; }
    .cliquable:hover .titre { text-decoration: underline; text-underline-offset: 4px; text-decoration-thickness: 1px; }
  `,
})
export class CartePhotoComponent {
  photo = input<Photo | null>(null);
  titre = input.required<string>();
  surtitre = input<string>();
  lien = input<unknown[] | string | null>(null);
  format = input('4 / 3'); // → proportions de l'image (CSS aspect-ratio)

  protected url = computed(() => (this.photo() ? urlPhoto(this.photo()!) : ''));
}
