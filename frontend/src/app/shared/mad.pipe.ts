import { Pipe, PipeTransform } from '@angular/core';

const FORMAT = new Intl.NumberFormat('fr-FR', { maximumFractionDigits: 0 });

/** 7300 → « 7 300 MAD » ; null → « — ». */
@Pipe({ name: 'mad' })
export class MadPipe implements PipeTransform {
  transform(montant: number | null | undefined): string {
    return montant === null || montant === undefined ? '—' : `${FORMAT.format(montant)} MAD`;
  }
}
