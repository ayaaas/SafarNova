import { Component, input } from '@angular/core';
import { MatIconModule } from '@angular/material/icon';
import { MatTooltipModule } from '@angular/material/tooltip';
import { Source } from '../core/modeles';

/** Référence d'un document cité : « Guide de Lisbonne · p. 5 · Lieu : Mosteiro dos Jerónimos ». */
@Component({
  selector: 'app-source',
  imports: [MatIconModule, MatTooltipModule],
  template: `
    <span class="source" [matTooltip]="'Passage : ' + (passageId() ?? source().document_id)">
      <mat-icon>menu_book</mat-icon>
      <span class="titre">{{ source().titre }}</span>
      @if (source().page) {
        <span>· p. {{ source().page }}</span>
      }
      @if (source().section) {
        <span class="section">· {{ source().section }}</span>
      }
    </span>
  `,
  styles: `
    .source { display: inline-flex; align-items: center; gap: 4px; flex-wrap: wrap; font-size: .78rem;
      color: var(--sn-fonce); background: var(--sn-teinte); border-radius: 12px; padding: 3px 10px; }
    .mat-icon { font-size: 15px; width: 15px; height: 15px; color: var(--sn-principale); }
    .titre { font-weight: 600; }
    .section { color: var(--sn-gris); }
  `,
})
export class SourceComponent {
  source = input.required<Source>();
  passageId = input<string>();
}
