/** Réglages du frontend. L'API de B est dans main : les écrans lisent les vrais voyages et le vrai journal. */
export const CONFIG = {
  apiUrl: 'http://localhost:8000/api', // → backend FastAPI (port du plan, section 3.1)
  useMocks: false, // → true : voyages et journal viennent de données fictives (démo sans le backend de B)
  comptesDemo: true, // → affiche les comptes de démo sur l'écran de connexion (pratique pour la vidéo)
};
