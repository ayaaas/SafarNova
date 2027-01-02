import { Component, input, output } from '@angular/core';
import { MatIconModule } from '@angular/material/icon';
import { RouterLink } from '@angular/router';
import { BoutonPanneau } from '../../shared/bouton-panneau';
import { PhotoHeroComponent } from '../../shared/photo-hero';
import { Photo } from '../../shared/photos';

const RACCOURCIS = [
  { icone: 'tune', titre: 'Vos préférences comptent', texte: "Centres d'intérêt, rythme et budget guident les propositions.", lien: '/preferences', libelle: 'Mes préférences' },
  { icone: 'travel_explore', titre: 'Chercher vous-même', texte: 'Hébergements, transports et activités avec les places restantes.', lien: '/offres', libelle: 'Réserver' },
  { icone: 'luggage', titre: 'Vos voyages', texte: 'Les itinéraires enregistrés et vos réservations y sont rassemblés.', lien: '/voyages', libelle: 'Mes voyages' },
];

/**
 * Colonne de droite de l'assistant : photos de la destination et raccourcis. Masquée, elle devient une colonne
 * étroite avec le bouton de panneau et les raccourcis en icônes (comme la liste des conversations à gauche).
 */
@Component({
  selector: 'app-panneau-droit',
  imports: [RouterLink, MatIconModule, PhotoHeroComponent, BoutonPanneau],
  template: `
    <app-bouton-panneau class="bascule" cote="droite" libelle="le panneau de droite" [ouvert]="!reduit()" (basculer)="basculer.emit(!$event)" />
    @if (!reduit()) {
      <app-photo-hero [carte]="true" [photos]="photos()" [surtitre]="surtitre()" [titre]="titre()" />
      <ul class="raccourcis">
        @for (r of raccourcis; track r.lien) {
          <li>
            <mat-icon>{{ r.icone }}</mat-icon>
            <div><strong>{{ r.titre }}</strong><span>{{ r.texte }}</span><a class="lien" [routerLink]="r.lien">{{ r.libelle }}</a></div>
          </li>
        }
      </ul>
    } @else {
      <nav class="icones" aria-label="Raccourcis">
        @for (r of raccourcis; track r.lien) {
          <a [routerLink]="r.lien" [attr.aria-label]="r.libelle" [attr.title]="r.libelle"><mat-icon>{{ r.icone }}</mat-icon></a>
        }
      </nav>
    }
  `,
  styles: `
    :host { display: flex; flex-direction: column; gap: 14px; flex: 1 0 auto; }
    .bascule { align-self: flex-end; margin-right: -6px; } // → en haut à droite, comme dans Claude
    app-photo-hero { flex: 1 1 0; min-height: 190px; }
    .raccourcis { flex: none; list-style: none; margin: 4px 0 0; padding: 0; display: grid; gap: 12px; }
    .raccourcis li { display: flex; gap: 12px; padding-bottom: 12px; border-bottom: 1px solid var(--sn-bord); }
    .raccourcis li:last-child { border-bottom: 0; }
    .raccourcis .mat-icon { flex: none; color: var(--sn-principale); }
    .raccourcis div { display: flex; flex-direction: column; gap: 3px; font-size: .85rem; color: var(--sn-gris); }
    .raccourcis strong { color: var(--sn-encre); font-weight: 600; }
    .raccourcis .lien { margin-top: 2px; font-weight: 500; }

    // Masquée : le bouton et les raccourcis en icônes, centrés
    :host(.reduit) { align-items: center; }
    :host(.reduit) .bascule { align-self: center; margin: 0; }
    .icones { display: grid; gap: 6px; justify-items: center; }
    .icones a { display: grid; place-items: center; width: 36px; height: 36px; color: var(--sn-gris); transition: color .15s; }
    .icones a:hover { color: var(--sn-principale); }
    .icones a:focus-visible { outline: 2px solid var(--sn-accent); outline-offset: 2px; border-radius: 10px; }
  `,
  host: { '[class.reduit]': 'reduit()' },
})
export class PanneauDroit {
  photos = input<Photo[]>([]);
  surtitre = input('');
  titre = input('');
  reduit = input(false);
  basculer = output<boolean>(); // → nouvel état voulu : true = masquer (colonne étroite)

  protected raccourcis = RACCOURCIS;
}
