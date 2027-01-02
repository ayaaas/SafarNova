import { Component, input, output } from '@angular/core';

/**
 * Bouton qui affiche ou masque un panneau latéral, avec une icône de panneau (comme dans Claude) : un cadre et
 * la bande du panneau, teintée quand il est visible. Au survol, seule la couleur change.
 *
 *   <app-bouton-panneau cote="gauche" libelle="les conversations" [ouvert]="!reduite()" (basculer)="reduite.set(!$event)" />
 */
@Component({
  selector: 'app-bouton-panneau',
  template: `
    <button type="button" [class.ouvert]="ouvert()" (click)="basculer.emit(!ouvert())" [attr.aria-expanded]="ouvert()"
            [attr.aria-label]="(ouvert() ? 'Masquer ' : 'Afficher ') + libelle()" [attr.title]="(ouvert() ? 'Masquer ' : 'Afficher ') + libelle()">
      <svg viewBox="0 0 24 24" aria-hidden="true">
        <g [attr.transform]="cote() === 'droite' ? 'matrix(-1 0 0 1 24 0)' : null">
          <path class="bande" d="M9.5 4.5h-3a3 3 0 0 0-3 3v9a3 3 0 0 0 3 3h3z" /> <!-- → bande du panneau -->
          <rect x="3.5" y="4.5" width="17" height="15" rx="3" />
          <path d="M9.5 4.5v15" />
        </g>
      </svg>
    </button>
  `,
  styles: `
    :host { display: inline-flex; }
    button { display: grid; place-items: center; width: 36px; height: 36px; padding: 0; border: 0; border-radius: 10px;
      background: none; color: var(--sn-gris); cursor: pointer; transition: color .15s; }
    button:hover { color: var(--sn-principale); }
    button:focus-visible { outline: 2px solid var(--sn-accent); outline-offset: 2px; }
    svg { width: 22px; height: 22px; fill: none; stroke: currentColor; stroke-width: 1.6; stroke-linejoin: round; }
    .bande { stroke: none; fill: currentColor; opacity: 0; transition: opacity .15s; }
    .ouvert .bande { opacity: .18; }
  `,
})
export class BoutonPanneau {
  cote = input<'gauche' | 'droite'>('gauche'); // → côté de l'écran où se trouve le panneau
  libelle = input.required<string>(); // → ce que montre le panneau, pour l'infobulle : « les conversations »
  ouvert = input(false);
  basculer = output<boolean>(); // → nouvel état voulu : true = afficher
}
