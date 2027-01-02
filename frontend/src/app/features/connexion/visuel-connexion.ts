import { Component, DestroyRef, inject, signal } from '@angular/core';
import { Logo } from '../../shared/logo';
import { legende, PHOTOS_CONNEXION, urlPhoto } from '../../shared/photos';

/** Moitié gauche des écrans Connexion et Inscription : photos des villes en fondu, logo et phrase d'accueil. */
@Component({
  selector: 'app-visuel-connexion',
  imports: [Logo],
  template: `
    <section class="visuel" aria-label="Destinations de l'agence">
      @for (p of photos; track p.url; let i = $index) {
        <img [src]="p.url" [alt]="p.photo.alt" [class.visible]="i === indexPhoto()" [attr.aria-hidden]="i !== indexPhoto()" />
      }
      <div class="voile">
        <div class="haut"><app-logo class="marque" /><span class="legende">{{ photos[indexPhoto()].legende }}</span></div>
        <h1>Des voyages préparés à partir de <em>vraies sources.</em></h1>
      </div>
    </section>
  `,
  styles: `
    :host { display: block; }
    .visuel { position: relative; overflow: hidden; background: #1c1c1c; min-height: 560px; }
    .visuel img { position: absolute; inset: 0; width: 100%; height: 100%; object-fit: cover; opacity: 0; transform: scale(1.04);
      transition: opacity 1.4s ease, transform 8s ease-out; }
    .visuel img.visible { opacity: 1; transform: scale(1); }
    .voile { position: absolute; inset: 0; display: flex; flex-direction: column; justify-content: space-between; padding: 36px 40px; color: #fff;
      background: linear-gradient(180deg, rgba(0,0,0,.28) 0%, rgba(0,0,0,0) 30%, rgba(0,0,0,0) 45%, rgba(0,0,0,.6) 100%); }
    .haut { display: flex; justify-content: space-between; align-items: center; gap: 12px; }
    .marque { font-size: 76px; margin-top: -14px; }
    .legende { padding: 6px 12px; border-radius: 999px; font-size: .78rem; font-weight: 500; background: rgba(58,30,19,.4);
      backdrop-filter: blur(10px); box-shadow: inset 0 0 0 1px rgba(255,255,255,.22); }
    .voile h1 { color: #fff; max-width: 16ch; margin: 0; font-size: clamp(2rem, 3.2vw, 2.9rem); }
    @media (min-width: 901px) { .visuel { position: sticky; top: 0; height: 100vh; } } // → reste visible si le formulaire est long
    @media (max-width: 900px) {
      .visuel { min-height: 220px; }
      .voile { padding: 22px; }
      .voile h1, .legende { display: none; }
    }
  `,
})
export class VisuelConnexion {
  // Visuel : deux vues larges par ville, en fondu toutes les 6 secondes (immobile si l'utilisateur réduit les animations)
  protected photos = PHOTOS_CONNEXION.map((photo) => ({ photo, url: urlPhoto(photo, true), legende: legende(photo) }));
  protected indexPhoto = signal(0);

  constructor() {
    if (matchMedia('(prefers-reduced-motion: reduce)').matches) return;
    const minuteur = setInterval(() => this.indexPhoto.update((i) => (i + 1) % this.photos.length), 6000);
    inject(DestroyRef).onDestroy(() => clearInterval(minuteur)); // → arrêté en quittant l'écran
  }
}
