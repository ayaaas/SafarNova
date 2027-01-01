"""Dossiers de voyage : un voyageur voit les siens, un conseiller les voit tous."""
from typing import Optional

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from backend.core.deps import exiger_role
from backend.routers.commun import RouteMetier
from db.database import get_db
from db.models_voyage import Voyageur
from metier import voyages
from shared.schemas import Itineraire, UtilisateurCourant

router = APIRouter(prefix="/voyages", tags=["Voyages"], route_class=RouteMetier)


def perimetre(utilisateur: UtilisateurCourant = Depends(exiger_role("voyageur", "conseiller")),
              db: Session = Depends(get_db)) -> Optional[Voyageur]:
    """None = tous les dossiers (conseiller) ; sinon, seulement ceux de ce voyageur."""
    if utilisateur.role == "conseiller":
        return None
    return voyages.obtenir_ou_creer_profil(db, utilisateur.id, utilisateur.nom)


@router.get("")
def lister(voyageur: Optional[Voyageur] = Depends(perimetre), db: Session = Depends(get_db)) -> list[dict]:
    return [voyages.voyage_en_resume(v) for v in voyages.lister_voyages(db, voyageur)]


@router.get("/{voyage_id}")
def detail(voyage_id: int, voyageur: Optional[Voyageur] = Depends(perimetre), db: Session = Depends(get_db)) -> dict:
    return voyages.voyage_en_detail(voyages.obtenir_voyage(db, voyage_id, voyageur))


@router.put("/{voyage_id}/itineraire")
def enregistrer_itineraire(voyage_id: int, itineraire: Itineraire, voyageur: Optional[Voyageur] = Depends(perimetre),
                           db: Session = Depends(get_db)) -> dict:
    """Enregistre l'itinéraire généré ; remplace celui de la même destination s'il existe."""
    voyage = voyages.obtenir_voyage(db, voyage_id, voyageur)
    return voyages.voyage_en_detail(voyages.enregistrer_itineraire(db, voyage, itineraire))
