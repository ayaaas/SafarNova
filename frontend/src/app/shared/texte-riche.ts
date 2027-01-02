import { NgTemplateOutlet } from '@angular/common';
import { Component, computed, input } from '@angular/core';

/** Morceau de texte d'une ligne, avec sa mise en forme. */
export interface Segment {
  texte: string;
  gras?: boolean;
  italique?: boolean;
}

/** Bloc affiché : paragraphe (lignes séparées par un retour), liste à puces ou numérotée, petit titre. */
export type Bloc =
  | { type: 'paragraphe'; lignes: Segment[][] }
  | { type: 'liste'; numerotee: boolean; depart: number; elements: Segment[][] }
  | { type: 'titre'; segments: Segment[] };

const PUCE = /^\s*[-*•]\s+(.*)$/; // → « - Train… », « * Train… », « • Train… »
const NUMERO = /^\s*(\d+)[.)]\s+(.*)$/; // → « 1. Jour 1… », « 2) … »
const TITRE = /^\s*#{1,6}\s+(.*)$/; // → « ### Jour 1 »
const EN_LIGNE = /\*\*(.+?)\*\*|__(.+?)__|\*([^*\s](?:[^*]*[^*\s])?)\*|`([^`]+)`/g; // → **gras**, __gras__, *italique*, `code`

/**
 * Découpe une ligne en segments : **gras**, *italique*. Les accents graves de `code` et les « ** » restés seuls
 * (réponse coupée) sont retirés.
 */
export function segmenter(ligne: string): Segment[] {
  const segments: Segment[] = [];
  const simple = (texte: string) => segments.push({ texte: texte.replaceAll('**', '') });
  let debut = 0;
  for (const m of ligne.matchAll(EN_LIGNE)) {
    if (m.index > debut) simple(ligne.slice(debut, m.index));
    if (m[1] ?? m[2]) segments.push({ texte: (m[1] ?? m[2])!, gras: true });
    else if (m[3]) segments.push({ texte: m[3], italique: true });
    else segments.push({ texte: m[4] });
    debut = m.index + m[0].length;
  }
  if (debut < ligne.length) simple(ligne.slice(debut));
  return segments;
}

/**
 * Transforme la réponse de l'assistant (texte avec un peu de Markdown) en blocs à afficher.
 * Aucun HTML n'est produit : le gabarit affiche chaque segment comme du texte, rien ne peut être injecté.
 */
export function decouper(texte: string): Bloc[] {
  const blocs: Bloc[] = [];
  let courant: Bloc | null = null;
  for (const ligne of texte.replace(/\r\n?/g, '\n').split('\n')) {
    if (!ligne.trim()) {
      courant = null; // → ligne vide : le bloc suivant commence
      continue;
    }
    const puce = PUCE.exec(ligne);
    const numero = puce ? null : NUMERO.exec(ligne);
    const titre = TITRE.exec(ligne);
    if (puce || numero) {
      const numerotee = !!numero;
      if (courant?.type !== 'liste' || courant.numerotee !== numerotee) {
        courant = { type: 'liste', numerotee, depart: numero ? Number(numero[1]) : 1, elements: [] }; // → « 3. » garde son numéro
        blocs.push(courant);
      }
      courant.elements.push(segmenter(puce ? puce[1] : numero![2]));
    } else if (titre) {
      blocs.push({ type: 'titre', segments: segmenter(titre[1]) });
      courant = null;
    } else if (courant?.type === 'paragraphe') {
      courant.lignes.push(segmenter(ligne));
    } else {
      courant = { type: 'paragraphe', lignes: [segmenter(ligne)] };
      blocs.push(courant);
    }
  }
  return blocs;
}

/**
 * Affiche un texte de l'assistant avec gras, italique, listes et petits titres, au lieu des astérisques bruts.
 *
 *   <app-texte-riche [texte]="m.contenu" />
 */
@Component({
  selector: 'app-texte-riche',
  imports: [NgTemplateOutlet],
  // → gabarit sans espaces autour du texte : « l'**hôtel** » doit rester « l'hôtel », sans espace ajouté
  template: `
    <ng-template #enLigne let-segments>@for (s of segments; track $index) {@if (s.gras) {<strong>{{ s.texte }}</strong>} @else if (s.italique) {<em>{{ s.texte }}</em>} @else {<ng-container>{{ s.texte }}</ng-container>}}</ng-template>
    @for (b of blocs(); track $index) {
      @switch (b.type) {
        @case ('liste') {
          @if (b.numerotee) {
            <ol [attr.start]="b.depart > 1 ? b.depart : null">@for (e of b.elements; track $index) {<li><ng-container *ngTemplateOutlet="enLigne; context: { $implicit: e }" /></li>}</ol>
          } @else {
            <ul>@for (e of b.elements; track $index) {<li><ng-container *ngTemplateOutlet="enLigne; context: { $implicit: e }" /></li>}</ul>
          }
        }
        @case ('titre') {<p class="titre"><ng-container *ngTemplateOutlet="enLigne; context: { $implicit: b.segments }" /></p>}
        @default {<p>@for (l of b.lignes; track $index) {@if (!$first) {<br />}<ng-container *ngTemplateOutlet="enLigne; context: { $implicit: l }" />}</p>}
      }
    }
  `,
  styles: `
    :host { display: block; white-space: normal; }
    p, ul, ol { margin: 0; }
    :is(p, ul, ol) + :is(p, ul, ol) { margin-top: .6em; } // → espace entre deux blocs
    ul, ol { padding-left: 1.3em; display: grid; gap: .3em; }
    li::marker { color: var(--sn-principale); }
    strong, .titre { font-weight: 600; }
  `,
})
export class TexteRiche {
  texte = input.required<string>();
  protected blocs = computed(() => decouper(this.texte()));
}
