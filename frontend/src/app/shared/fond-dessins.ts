import { Component, computed, input } from '@angular/core';
import { DessinComponent, Motif } from './dessin';

/** Un dessin posé sur le fond : position (CSS), taille, rotation, couleur. */
interface Pose {
  motif: Motif;
  haut?: string; bas?: string; gauche?: string; droite?: string;
  taille: number; // → largeur en px
  rotation?: number; // → degrés
  couleur: 'terre' | 'bleu';
  large?: boolean; // → seulement sur grand écran (marges larges)
}

/** Une route en pointillés (chemin SVG dans un repère 1000 × 600 étiré sur la zone) et l'avion au bout. */
interface Route {
  chemin: string;
  couleur: 'terre' | 'bleu';
  avion: Pose;
}

/**
 * Compositions de dessins de fond, par écran. Les positions restent dans les marges et les espaces vides ;
 * les cartes et photos passent par-dessus.
 */
const COMPOSITIONS: Record<string, { poses: Pose[]; route?: Route }> = {
  connexion: {
    poses: [
      { motif: 'montgolfiere', haut: '6%', gauche: '8%', taille: 58, rotation: -6, couleur: 'terre' },
      { motif: 'minaret', bas: '6%', droite: '7%', taille: 100, couleur: 'terre' },
      { motif: 'tram', bas: '5%', gauche: '6%', taille: 96, rotation: -4, couleur: 'bleu' },
      { motif: 'theiere', haut: '44%', gauche: '4%', taille: 70, rotation: -6, couleur: 'bleu', large: true },
      { motif: 'oiseaux', haut: '46%', droite: '5%', taille: 70, couleur: 'bleu', large: true },
    ],
    route: { chemin: 'M520 40 C 760 -10, 940 90, 880 190', couleur: 'bleu',
      avion: { motif: 'papier', haut: '28.5%', droite: '9.5%', taille: 34, rotation: 115, couleur: 'bleu' } },
  },
  tableau: {
    poses: [
      { motif: 'minaret', haut: '940px', gauche: '1%', taille: 78, couleur: 'bleu', large: true },
      { motif: 'tram', haut: '1230px', droite: '1.2%', taille: 100, rotation: -3, couleur: 'bleu', large: true },
      { motif: 'dromadaire', bas: '34%', gauche: '1.2%', taille: 88, couleur: 'terre', large: true },
      { motif: 'phare', bas: '14%', droite: '2%', taille: 84, couleur: 'bleu', large: true },
      { motif: 'lanterne', bas: '5%', gauche: '2.5%', taille: 60, couleur: 'terre', large: true },
      { motif: 'azulejo', haut: '1010px', droite: '2.5%', taille: 52, rotation: 8, couleur: 'bleu', large: true },
    ],
    route: { chemin: 'M1000 60 C 900 140, 990 280, 962 400', couleur: 'bleu',
      avion: { motif: 'papier', haut: '65.5%', droite: '2.4%', taille: 28, rotation: 100, couleur: 'bleu', large: true } },
  },
  dossier: {
    poses: [
      { motif: 'appareil', haut: '560px', gauche: '1.5%', taille: 64, rotation: -10, couleur: 'bleu', large: true },
      { motif: 'valise', haut: '880px', droite: '1.6%', taille: 66, rotation: 6, couleur: 'terre', large: true },
      { motif: 'tajine', bas: '30%', gauche: '2%', taille: 76, couleur: 'terre', large: true },
      { motif: 'montgolfiere', bas: '12%', droite: '2.2%', taille: 60, couleur: 'bleu', large: true },
      { motif: 'porte', bas: '4%', gauche: '2%', taille: 76, couleur: 'bleu', large: true },
    ],
  },
  offres: {
    poses: [
      { motif: 'valise', haut: '620px', gauche: '1.5%', taille: 66, rotation: -6, couleur: 'bleu', large: true },
      { motif: 'oiseaux', haut: '600px', droite: '1.2%', taille: 66, couleur: 'bleu', large: true },
      { motif: 'belem', haut: '820px', droite: '1.4%', taille: 84, couleur: 'bleu', large: true },
      { motif: 'theiere', haut: '940px', gauche: '2%', taille: 72, couleur: 'terre', large: true },
    ],
  },
  preferences: {
    poses: [
      { motif: 'boussole', haut: '160px', gauche: '3%', taille: 66, rotation: -12, couleur: 'bleu', large: true },
      { motif: 'lanterne', haut: '260px', droite: '4%', taille: 60, couleur: 'bleu', large: true },
      { motif: 'palmier', bas: '12%', gauche: '4%', taille: 84, couleur: 'terre', large: true },
      { motif: 'valise', bas: '18%', droite: '4%', taille: 66, rotation: -6, couleur: 'bleu', large: true },
    ],
  },
  conseiller: {
    poses: [
      { motif: 'phare', haut: '200px', gauche: '1.5%', taille: 76, couleur: 'bleu', large: true },
      { motif: 'tram', haut: '340px', droite: '1.2%', taille: 92, rotation: 3, couleur: 'bleu', large: true },
      { motif: 'dromadaire', bas: '14%', gauche: '1.5%', taille: 80, couleur: 'terre', large: true },
      { motif: 'tajine', bas: '8%', droite: '2%', taille: 72, couleur: 'bleu', large: true },
    ],
  },
  assistant: {
    poses: [
      { motif: 'minaret', bas: '30px', gauche: '22px', taille: 76, couleur: 'terre' },
      { motif: 'palmier', bas: '26px', gauche: '100px', taille: 66, couleur: 'bleu' },
      { motif: 'lanterne', bas: '170px', gauche: '150px', taille: 42, rotation: 8, couleur: 'bleu' },
    ],
    route: { chemin: 'M120 560 C 300 470, 700 520, 860 430', couleur: 'bleu',
      avion: { motif: 'papier', haut: '69.5%', droite: '9%', taille: 24, rotation: -32, couleur: 'bleu' } },
  },
};

/**
 * Calque de dessins au trait derrière un écran : environ 70 % en bleu atlantique pâle
 * (l'accent, rare ailleurs) et 30 % en terre cuite pâle. Le parent doit avoir
 * `position: relative; isolation: isolate` : le calque passe sous son contenu. Ignoré par les lecteurs d'écran.
 *
 *   <app-fond-dessins variante="tableau" />
 */
@Component({
  selector: 'app-fond-dessins',
  imports: [DessinComponent],
  template: `
    @if (composition().route; as r) {
      <svg [class]="'route' + (r.avion.large ? ' large' : '')" viewBox="0 0 1000 600" preserveAspectRatio="none" aria-hidden="true">
        <path [attr.d]="r.chemin" [class]="r.couleur" />
      </svg>
      <app-dessin [motif]="r.avion.motif" [class]="classes(r.avion)" [style]="style(r.avion)" />
    }
    @for (p of composition().poses; track $index) {
      <app-dessin [motif]="p.motif" [class]="classes(p)" [style]="style(p)" />
    }
  `,
  styles: `
    :host { position: absolute; inset: 0; z-index: -1; overflow: hidden; pointer-events: none; }
    app-dessin { position: absolute; opacity: .75; }
    .terre { color: var(--sn-clair); stroke: var(--sn-clair); }
    .bleu { color: var(--sn-bleu-clair); stroke: var(--sn-bleu-clair); }
    .route { position: absolute; inset: 0; width: 100%; height: 100%; opacity: .75; }
    .route path { fill: none; stroke-width: 1.5; stroke-dasharray: 5 8; stroke-linecap: round; vector-effect: non-scaling-stroke; }
    @media (max-width: 1320px) { .large { display: none; } } // → dessins des marges : seulement quand les marges existent
    @media (max-width: 700px) { :host { display: none; } } // → téléphone : pas de place pour les dessins, ils gêneraient la lecture
  `,
})
export class FondDessinsComponent {
  variante = input.required<keyof typeof COMPOSITIONS>();
  protected composition = computed(() => COMPOSITIONS[this.variante()] ?? { poses: [] });

  protected classes(p: Pose): string {
    return p.couleur + (p.large ? ' large' : '');
  }

  protected style(p: Pose): string {
    const position = [
      p.haut && `top: ${p.haut}`, p.bas && `bottom: ${p.bas}`, p.gauche && `left: ${p.gauche}`, p.droite && `right: ${p.droite}`,
    ].filter(Boolean).join('; ');
    return `${position}; width: ${p.taille}px; transform: rotate(${p.rotation ?? 0}deg)`;
  }
}
