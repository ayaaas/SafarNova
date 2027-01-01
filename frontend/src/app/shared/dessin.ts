import { Component, input } from '@angular/core';

/** Motifs disponibles : dessins au trait, faits pour Safarnova (aucune image externe). */
export type Motif =
  | 'avion' | 'papier' | 'envol' | 'minaret' | 'tram' | 'porte' | 'palmier' | 'phare' | 'theiere' | 'tajine' | 'etoile' | 'azulejo'
  | 'soleil' | 'vagues' | 'boussole' | 'valise' | 'lanterne' | 'dromadaire' | 'montgolfiere' | 'belem' | 'appareil' | 'oiseaux';

/**
 * Un dessin au trait (64 × 64), dans la couleur du texte parent (currentColor).
 * Le trait garde la même épaisseur quelle que soit la taille du dessin.
 *
 *   <app-dessin motif="minaret" style="width: 80px; color: var(--sn-clair)" />
 */
@Component({
  selector: 'app-dessin',
  template: `
    <svg viewBox="0 0 64 64" fill="none" stroke="currentColor" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
      @switch (motif()) {
        @case ('avion') { <!-- avion de ligne vu de côté, hublots en pointillé -->
          <path d="M10 34c0-2 3-3 7-3h28c6 0 11 1.5 13 3.5-2 2-7 3.5-13 3.5H17c-4 0-7-1.5-7-4z" />
          <path d="M13 31L9 20h4l9 11M29 35l-7 12h5l13-12M31 31l-4-6h4l7 6M52 33.2h3" />
          <path d="M34 33.5h.01M38 33.5h.01M42 33.5h.01M46 33.5h.01" stroke-width="2.4" />
        }
        @case ('papier') { <!-- avion en papier, pointe à droite (bout des routes en pointillés) -->
          <path d="M58 30L6 14l14 18-8 18zM20 32l38-2M20 32l-2 10 8-7" />
        }
        @case ('envol') { <!-- avion en papier et son trajet en boucle -->
          <path d="M4 58c8-2 14-7 15-14 1-6-5-9-8-5-4 5 3 11 11 9 9-2 16-12 23-20" stroke-dasharray="1.5 4" />
          <path d="M42 16l18-9-7 19-4-7zM49 19l11-12M49 19l-1 7 3-4" />
        }
        @case ('minaret') { <!-- la Koutoubia : créneaux, lanterne et ses trois boules -->
          <path d="M12 60h40M21 60V22h22v38M21 26h22M21 22v-3h3v3m3 0v-3h3v3m3 0v-3h3v3m3 0v-3h3v3" />
          <path d="M27 19v-7h10v7M27 12c0-3 2-5 5-5s5 2 5 5M32 7V2" />
          <circle cx="32" cy="4.5" r="1" /><circle cx="32" cy="1.8" r=".7" />
          <path d="M29 30h6v5h-6zM28 43v-4a4 4 0 0 1 8 0v4zM26 47h12v9H26zM26 47l12 9M38 47l-12 9" />
        }
        @case ('tram') { <!-- le tram jaune de Lisbonne, toit à lanterneau et perche -->
          <path d="M4 57h56M9 48V29c0-3 2-5 5-5h36c3 0 5 2 5 5v19zM12 24c4-3 36-3 40 0M17 21.5h30" />
          <path d="M40 21l9-13M44 8h16M9 42h46M9 48h46" />
          <path d="M13 28h7v9h-7zM23 28h7v9h-7zM33 28h7v9h-7zM43 28h8v9h-8z" />
          <circle cx="19" cy="51" r="3.5" /><circle cx="45" cy="51" r="3.5" />
        }
        @case ('porte') { <!-- porte en fer à cheval, clous, et un pot de fleurs -->
          <path d="M6 60h52M10 60V16h34v44M18 60V36A10 10 0 1 1 36 36V60M27 60V24" />
          <circle cx="14" cy="20" r="1.2" /><circle cx="40" cy="20" r="1.2" />
          <path d="M22 44h.01M22 50h.01M31.5 44h.01M31.5 50h.01M22 38h.01M31.5 38h.01" stroke-width="2.4" />
          <path d="M47 60l1.5-6h7l1.5 6M52 54c-3-5-2-10 2-14M52 54c3-3 6-4 9-3M52 54c-3-2-6-2-8 0" />
        }
        @case ('palmier') { <!-- palmier : palmes, anneaux du tronc, dattes -->
          <path d="M31 60c1-12 3-24 1-34M20 60h24M29.6 52h4M30.4 44h3.6M31 36h3.2" />
          <path d="M32 26c-7-6-17-6-24 1 8-3 16-3 24-1zM32 26c-4-9-11-13-19-12 7 2 13 6 19 12zM32 26c4-9 11-13 19-12-7 2-13 6-19 12zM32 26c7-6 17-6 24 1-8-3-16-3-24-1zM32 26c-1-7 1-13 5-17-2 5-3 11-5 17z" />
          <circle cx="30" cy="29" r="1.5" /><circle cx="33.5" cy="29.5" r="1.5" />
        }
        @case ('phare') { <!-- phare du cap Spartel, rayons et vagues -->
          <path d="M24 56l3-32h10l3 32zM23 24h18M28 24v-7h8v7M27 17c0-3 2-5 5-5s5 2 5 5M32 12V9M26 36h12M25 46h14" />
          <path d="M40 17l9-4M40 20.5h11M40 24l9 4M24 17l-9-4M24 20.5H13M24 24l-9 4" />
          <path d="M4 60c3-2 5-2 8 0s5 2 8 0 5-2 8 0 5 2 8 0 5-2 8 0 5 2 8 0 5-2 8 0" />
        }
        @case ('theiere') { <!-- théière marocaine et son verre de thé -->
          <path d="M19 47c-4-3-4-10 0-13 3-2 8-3 12-3s9 1 12 3c4 3 4 10 0 13zM21 47h20l-1 4H22zM25 31c0-3 3-5 6-5s6 2 6 5" />
          <path d="M26 26c1-4 3-7 5-10 2 3 4 6 5 10" /><circle cx="31" cy="14" r="1.4" />
          <path d="M19 43c-5-1-9-5-11-10-1-3-3-5-6-5M43 35c7-1 9 9 2 12M20 40c7 2 15 2 22 0" />
          <path d="M25 44h.01M31 45h.01M37 44h.01" stroke-width="2.4" />
          <path d="M48 51l1-9h8l1 9zM48.7 45h8.6M51 39c0-2 2-2 2-4M54 39c0-2 2-2 2-4" />
        }
        @case ('tajine') { <!-- tajine : couvercle conique décoré, plat -->
          <path d="M8 44h48c-2 6-10 8-24 8S10 50 8 44zM14 44c6-4 12-14 15-27h6c3 13 9 23 15 27" />
          <path d="M29 17c-1-2 0-4 3-5 3 1 4 3 3 5" /><circle cx="32" cy="10" r="1.8" />
          <path d="M19 40c8 2 18 2 26 0M22 35l2.5-2 2.5 2 2.5-2 2.5 2 2.5-2 2.5 2 2.5-2 2.5 2" />
        }
        @case ('etoile') { <!-- étoile à huit branches du zellige -->
          <path d="M18 18h28v28H18zM32 12l20 20-20 20-20-20zM26 32l6-6 6 6-6 6z" /><circle cx="32" cy="32" r="2" />
          <path d="M32 8v2M32 54v2M8 32h2M54 32h2" />
        }
        @case ('azulejo') { <!-- carreau d'azulejo : losange, coins et pétales -->
          <path d="M10 10h44v44H10zM32 18l14 14-14 14-14-14z" />
          <path d="M10 20a10 10 0 0 0 10-10M44 10a10 10 0 0 0 10 10M54 44a10 10 0 0 0-10 10M20 54a10 10 0 0 0-10-10" />
          <path d="M32 29c-2-2-2-5 0-7 2 2 2 5 0 7zM32 35c-2 2-2 5 0 7 2-2 2-5 0-7zM29 32c-2-2-5-2-7 0 2 2 5 2 7 0zM35 32c2-2 5-2 7 0-2 2-5 2-7 0z" />
        }
        @case ('soleil') {
          <circle cx="32" cy="32" r="9" />
          <path d="M32 8v8M32 48v8M8 32h8M48 32h8M15 15l6 6M43 43l6 6M15 49l6-6M43 21l6-6" />
        }
        @case ('vagues') {
          <path d="M4 26c5-5 9-5 14 0s9 5 14 0 9-5 14 0 9 5 14 0M4 38c5-5 9-5 14 0s9 5 14 0 9-5 14 0 9 5 14 0" />
        }
        @case ('boussole') {
          <circle cx="32" cy="32" r="22" /><circle cx="32" cy="32" r="18" />
          <path d="M32 16l5 16-5 16-5-16zM27 32h10M32 6v4M32 54v4M6 32h4M54 32h4" />
        }
        @case ('valise') { <!-- valise ancienne : poignée, sangles, étiquettes -->
          <path d="M12 24h40a4 4 0 0 1 4 4v24a4 4 0 0 1-4 4H12a4 4 0 0 1-4-4V28a4 4 0 0 1 4-4zM25 24v-4a2 2 0 0 1 2-2h10a2 2 0 0 1 2 2v4M18 24v32M46 24v32" />
          <circle cx="29" cy="38" r="5" /><path d="M35 44h8v6h-8z" />
        }
        @case ('lanterne') { <!-- lanterne marocaine suspendue -->
          <path d="M32 2v6M26 17l6-7 6 7zM24 17h16v4l-3 20H27l-3-20zM24 21h16M27 41l5 7 5-7M32 48v3" />
          <path d="M29 37v-8a3 3 0 0 1 6 0v8M26.5 25l1.3 12M37.5 25l-1.3 12" /><circle cx="32" cy="53" r="1.2" />
          <path d="M17 30h-4M47 30h4M19 21l-3-2M45 21l3-2M19 39l-3 2M45 39l3 2" />
        }
        @case ('dromadaire') { <!-- dromadaire et sa couverture -->
          <path d="M14 38c0-8 6-16 13-16 6 0 8 8 13 9 4 0 6-7 9-11 1-2 4-3 7-2l2 2c0 2-2 2-4 2-2 2-4 10-8 16-2 3-4 4-6 4H20c-4 0-6-1-6-4z" />
          <path d="M20 42l-1 16M24 42l1 16M38 42l-1 16M43 40l2 18M14 36c-2 2-3 5-2 8M8 60h50" />
          <path d="M21 27c4 3 10 3 14 0M22 32c4 2 9 2 13 0" /><path d="M54 19.5h.01" stroke-width="2.4" />
        }
        @case ('montgolfiere') { <!-- montgolfière au-dessus de Marrakech -->
          <path d="M32 6c-11 0-18 8-18 18 0 9 8 15 14 22h8c6-7 14-13 14-22 0-10-7-18-18-18z" />
          <path d="M32 6c-6 6-7 26-4 40M32 6c6 6 7 26 4 40M15 28c8 3 26 3 34 0M28 46l1 6M36 46l-1 6M28 52h8v6h-8z" />
        }
        @case ('belem') { <!-- tour de Belém au bord du Tage -->
          <path d="M12 54V42h40v12M22 42V16h20v26M12 42v-3h4v3m4 0v-3h4v3m16 0v-3h4v3m4 0v-3h4v3M22 16v-3h4v3m4 0v-3h4v3m4 0v-3h4v3" />
          <path d="M27 31v-4a5 5 0 0 1 10 0v4zM25 31h14M30 20h4v4h-4zM18 54v-5a2 2 0 0 1 4 0v5M42 54v-5a2 2 0 0 1 4 0v5M30 54v-6a2 2 0 0 1 4 0v6" />
          <path d="M4 60c3-2 5-2 8 0s5 2 8 0 5-2 8 0 5 2 8 0 5-2 8 0 5 2 8 0 5-2 8 0" />
        }
        @case ('appareil') { <!-- appareil photo ancien -->
          <path d="M12 24h40a4 4 0 0 1 4 4v22a4 4 0 0 1-4 4H12a4 4 0 0 1-4-4V28a4 4 0 0 1 4-4zM22 24l3-5h14l3 5M46 29h5M8 34h12M44 34h12" />
          <circle cx="32" cy="39" r="9" /><circle cx="32" cy="39" r="5" />
        }
        @case ('oiseaux') { <!-- mouettes -->
          <path d="M8 30c3-3 6-3 8 0 2-3 5-3 8 0M30 20c2-2 4-2 6 0 2-2 4-2 6 0M38 38c3-3 6-3 8 0 2-3 5-3 8 0" />
        }
      }
    </svg>
  `,
  styles: `
    :host { display: block; }
    svg { display: block; width: 100%; height: auto; stroke-width: 1.5; }
    svg * { vector-effect: non-scaling-stroke; }
  `,
})
export class DessinComponent {
  motif = input.required<Motif>();
}
