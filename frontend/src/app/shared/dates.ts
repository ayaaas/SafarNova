/** Dates au format AAAA-MM-JJ, celui de l'API et des champs <input type="date">. */

export function dansJours(jours: number): string {
  const jour = new Date();
  jour.setDate(jour.getDate() + jours);
  const deux = (n: number) => String(n).padStart(2, '0');
  return `${jour.getFullYear()}-${deux(jour.getMonth() + 1)}-${deux(jour.getDate())}`;
}

/** Nombre de nuits entre deux dates (calcul en UTC : un changement d'heure ne fausse pas le résultat). */
export function nuits(debut: string, fin: string): number {
  return Math.round((Date.parse(fin) - Date.parse(debut)) / 86_400_000);
}

/** Date décalée de n jours : plusJours('2027-02-14', 3) → '2027-02-17'. */
export function plusJours(date: string, jours: number): string {
  return new Date(Date.parse(date) + jours * 86_400_000).toISOString().slice(0, 10);
}
