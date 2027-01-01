"""Outils communs aux routeurs de la partie B (ce fichier ne déclare aucune route)."""
from fastapi import Depends
from fastapi.responses import JSONResponse
from fastapi.routing import APIRoute
from sqlalchemy.orm import Session

from backend.core.deps import exiger_role
from db.database import get_db
from db.models_voyage import Voyageur
from metier import ErreurMetier
from metier.voyages import obtenir_ou_creer_profil
from shared.schemas import UtilisateurCourant

STATUTS = {"ACCES_REFUSE": 403, "RESERVATION_INTROUVABLE": 404, "OFFRE_COMPLETE": 409, "BUDGET_INSUFFISANT": 409,
           "RESERVATION_DEJA_ANNULEE": 409, "ACTION_EXPIREE": 409,
           "AGENT_INDISPONIBLE": 503, "MCP_INDISPONIBLE": 503}  # → 400 pour les autres codes


class RouteMetier(APIRoute):
    """Traduit une ErreurMetier au format d'erreur de l'API : {"detail": "...", "code": "offre_complete"}."""

    def get_route_handler(self):
        suite = super().get_route_handler()

        async def gerer(requete):
            try:
                return await suite(requete)
            except ErreurMetier as erreur:
                return JSONResponse(status_code=STATUTS.get(erreur.code, 400),
                                    content={"detail": erreur.message, "code": erreur.code.lower()})
        return gerer


def voyageur_connecte(utilisateur: UtilisateurCourant = Depends(exiger_role("voyageur")),
                      db: Session = Depends(get_db)) -> Voyageur:
    """Profil du voyageur de la session (403 pour les autres rôles)."""
    return obtenir_ou_creer_profil(db, utilisateur.id, utilisateur.nom)
