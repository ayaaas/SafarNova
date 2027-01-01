/** Accès au localStorage protégé : certains navigateurs le refusent (navigation privée, iframe). */
export function lire(cle: string): string | null {
  try {
    return localStorage.getItem(cle);
  } catch {
    return null;
  }
}

export function ecrire(cle: string, valeur: string | null): void {
  try {
    if (valeur === null) localStorage.removeItem(cle);
    else localStorage.setItem(cle, valeur);
  } catch {
    // → stockage indisponible : la session reste en mémoire seulement
  }
}
