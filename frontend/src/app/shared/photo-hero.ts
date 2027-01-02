import { Component, computed, DestroyRef, effect, inject, input, signal } from '@angular/core';
import { legende, Photo, urlPhoto } from './photos';

/**
 * Bandeau photo en haut d'un écran : grande photo arrondie, dégradé sombre en bas, titre en serif blanc.
 * Avec plusieurs photos (`photos`), il devient un carrousel : fondu toutes les `intervalle` ms, légende de la
 * photo et points de navigation en haut à droite, pause au survol. Immobile si l'utilisateur réduit les animations.
 * Contenu projeté : puces sous le titre ; [coin] pour un élément en bas à droite (ex. compte à rebours).
 * `pleineLargeur` : photo d'un bord à l'autre de l'écran, haute, texte centré verticalement à gauche (accueil du voyageur) ;
 * le bas reste libre pour une barre posée à cheval sur la photo.
 *
 *   <app-photo-hero [photos]="photos" surtitre="Lisbonne" titre="Lisbonne — 4 jours">  (ou titre="Mes" accent="voyages")
 *     <span class="puce-photo">4 jours</span>
 *     <div coin>…</div>
 *   </app-photo-hero>
 */
@Component({
  selector: 'app-photo-hero',
  template: `
    <figure class="hero" [class.compact]="compact()" [class.etroite]="carte()" [class.plein]="pleineLargeur()" (mouseenter)="pause.set(true)" (mouseleave)="pause.set(false)">
      @for (ph of liste(); track ph.nom; let i = $index) {
        @if (chargees().has(i)) {
          <img [src]="url(ph)" [alt]="ph.alt" [class.visible]="i === index()" [attr.aria-hidden]="i !== index()"
               [attr.fetchpriority]="i === 0 ? 'high' : null" />
        }
      }
      @if (liste().length > 1) {
        <div class="carrousel">
          <span class="legende">{{ legendeCourante() }}</span>
          <div class="points" role="tablist" aria-label="Photos">
            @for (ph of liste(); track ph.nom; let i = $index) {
              <button type="button" role="tab" [class.actif]="i === index()" [attr.aria-selected]="i === index()"
                      [attr.aria-label]="legendeDe(ph)" (click)="aller(i)"></button>
            }
          </div>
        </div>
      } @else if (liste().length === 1 && avecLegende()) {
        <div class="carrousel"><span class="legende">{{ legendeCourante() }}</span></div>
      }
      <figcaption>
        <div class="texte">
          @if (surtitre()) {
            <span class="surtitre-hero">{{ surtitre() }}</span>
          }
          <h1>{{ titre() }} @if (accent()) {<em>{{ accent() }}</em>}</h1>
          @if (sousTitre()) {
            <p class="sous-titre-hero">{{ sousTitre() }}</p>
          }
          <div class="puces"><ng-content /></div>
        </div>
        <ng-content select="[coin]" />
      </figcaption>
    </figure>
  `,
  styles: `
    :host { display: block; }
    .hero { position: relative; margin: 0; height: clamp(300px, 42vw, 460px); border-radius: 24px; overflow: hidden; background: #1c1c1c; }
    .hero.compact { height: clamp(240px, 30vw, 340px); }
    .hero.etroite { height: 100%; min-height: 190px; border-radius: 20px; } // → la colonne décide de la hauteur (classe « etroite » : « carte » est déjà une classe globale)
    .hero.plein { height: clamp(540px, 76vh, 720px); border-radius: 0; } // → d'un bord à l'autre, sans arrondi
    .plein figcaption { align-items: center; padding: 48px max(32px, calc((100% - 1240px) / 2 + 32px)) 132px; // → texte aligné sur le contenu de la page ; le bas accueille la barre
      background: linear-gradient(90deg, rgba(0,0,0,.58) 0%, rgba(0,0,0,.32) 42%, rgba(0,0,0,0) 72%),
        linear-gradient(180deg, rgba(0,0,0,.2) 0%, rgba(0,0,0,0) 25%, rgba(0,0,0,0) 70%, rgba(0,0,0,.25) 100%); }
    .plein h1 { font-size: clamp(2.6rem, 4.6vw, 4rem); line-height: 1.06; max-width: 17ch; margin-bottom: 18px; }
    .plein .sous-titre-hero { font-size: 1.08rem; max-width: 32rem; margin-bottom: 26px; opacity: .95; text-shadow: 0 1px 12px rgba(0,0,0,.35); }
    .plein .puces { gap: 12px; align-items: center; }
    .plein .carrousel { top: 24px; right: max(18px, calc((100% - 1240px) / 2 + 32px)); }
    .etroite figcaption { padding: 20px; }
    .etroite h1 { font-size: 1.8rem; margin-bottom: 8px; }
    .etroite .sous-titre-hero { font-size: .9rem; }
    .etroite .carrousel { top: 14px; right: 14px; left: 14px; }
    .etroite .points { display: none; } // → colonne étroite : la légende seule
    img { position: absolute; inset: 0; width: 100%; height: 100%; object-fit: cover; opacity: 0; transform: scale(1.06);
      transition: opacity 1.2s ease, transform 9s ease-out; }
    img.visible { opacity: 1; transform: scale(1); }
    figcaption { position: absolute; inset: 0; display: flex; align-items: flex-end; justify-content: space-between; gap: 24px;
      padding: 32px; color: #fff; pointer-events: none;
      background: linear-gradient(90deg, rgba(0,0,0,.28) 0%, rgba(0,0,0,0) 65%), // → côté du texte un peu plus sombre, pour le lire sur une photo chargée
        linear-gradient(180deg, rgba(0,0,0,.18) 0%, rgba(0,0,0,0) 22%, rgba(0,0,0,0) 38%, rgba(0,0,0,.35) 62%, rgba(0,0,0,.72) 100%); }
    figcaption > * { pointer-events: auto; }
    .surtitre-hero { display: block; margin-bottom: 10px; font-size: .75rem; font-weight: 600; letter-spacing: .16em; text-transform: uppercase; opacity: .9; }
    h1 { margin: 0 0 14px; color: #fff; font-size: clamp(2rem, 4.2vw, 3.4rem); max-width: 18ch; }
    .sous-titre-hero { margin: -4px 0 14px; max-width: 42rem; line-height: 1.5; opacity: .9; white-space: pre-line; } // → un retour à la ligne dans le texte sépare deux phrases
    .puces { display: flex; gap: 8px; flex-wrap: wrap; }
    .puces:empty { display: none; }
    .carrousel { position: absolute; top: 18px; right: 18px; z-index: 1; display: flex; align-items: center; gap: 12px; }
    .legende { white-space: nowrap; overflow: hidden; text-overflow: ellipsis; max-width: 100%; padding: 6px 12px; border-radius: 999px; font-size: .78rem; font-weight: 500; color: #fff;
      background: rgba(58,30,19,.4); backdrop-filter: blur(10px); box-shadow: inset 0 0 0 1px rgba(255,255,255,.22); }
    .points { display: flex; gap: 6px; }
    .points button { width: 7px; height: 7px; padding: 0; border: 0; border-radius: 999px; background: rgba(255,255,255,.55);
      cursor: pointer; transition: width .3s, background .3s; }
    .points button.actif { width: 22px; background: #fff; }
    .points button:focus-visible { outline: 2px solid #fff; outline-offset: 2px; }
    @media (max-width: 700px) {
      .hero, .hero.compact { height: auto; min-height: 380px; border-radius: 18px; }
      figcaption { position: relative; min-height: 380px; padding: 64px 20px 20px; flex-direction: column; align-items: flex-start; justify-content: flex-end; gap: 14px; } // → le texte donne sa hauteur au bandeau, sous la légende
      .hero.compact, .hero.compact figcaption { min-height: 240px; }
      .hero.plein { border-radius: 0; }
      .plein figcaption { min-height: 560px; padding: 72px 20px 150px; }
      .plein h1 { font-size: 2.5rem; }
      h1 { font-size: 2rem; }
      .carrousel { top: 12px; right: 12px; left: 12px; justify-content: space-between; }
    }
  `,
})
export class PhotoHeroComponent {
  photo = input<Photo | null>(null); // → une seule photo
  photos = input<Photo[]>([]); // → plusieurs photos : carrousel
  titre = input.required<string>();
  accent = input<string>(); // → mot ajouté en italique après le titre : titre="Mes" accent="voyages"
  surtitre = input<string>();
  sousTitre = input<string>();
  compact = input(false); // → bandeau moins haut (en-tête d'un écran de liste)
  carte = input(false); // → format carte pour une colonne étroite (ex. colonne de droite de l'assistant)
  pleineLargeur = input(false); // → bandeau d'accueil d'un bord à l'autre de l'écran
  intervalle = input(7000); // → durée d'affichage de chaque photo (ms)
  avecLegende = input(false); // → affiche la légende même pour une seule photo

  protected liste = computed(() => (this.photos().length ? this.photos() : this.photo() ? [this.photo()!] : []));
  protected index = signal(0);
  protected pause = signal(false);
  protected chargees = signal(new Set<number>([0, 1])); // → n'affiche (donc ne télécharge) que la photo courante et la suivante
  protected legendeCourante = computed(() => (this.liste()[this.index()] ? legende(this.liste()[this.index()]) : ''));
  protected legendeDe = legende;
  private prochain?: ReturnType<typeof setTimeout>;

  constructor() {
    effect(() => {
      this.liste(); // → nouvelle liste (autre voyage) : on repart de la première photo
      this.index.set(0);
      this.chargees.set(new Set([0, 1]));
    });
    const reduit = typeof matchMedia !== 'undefined' && matchMedia('(prefers-reduced-motion: reduce)').matches;
    if (reduit) return;
    const avancer = () => { // → photo suivante, sauf si la souris est sur le bandeau ou l'onglet caché
      if (!this.pause() && this.liste().length > 1 && !document.hidden) this.aller(this.index() + 1);
      this.prochain = setTimeout(avancer, this.intervalle());
    };
    this.prochain = setTimeout(avancer, this.intervalle());
    inject(DestroyRef).onDestroy(() => clearTimeout(this.prochain)); // → arrêté en quittant l'écran
  }

  protected url(photo: Photo): string {
    return urlPhoto(photo, true);
  }

  protected aller(i: number): void {
    const n = this.liste().length;
    if (!n) return;
    const suivant = ((i % n) + n) % n;
    this.chargees.update((s) => new Set([...s, suivant, (suivant + 1) % n])); // → précharge la photo d'après
    this.index.set(suivant);
  }
}
