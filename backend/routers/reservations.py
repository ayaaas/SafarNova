"""Réservations du voyageur connecté. Les règles sont dans metier/reservations.py."""
from datetime import date
from typing import Optional

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from backend.routers.commun import RouteMetier, voyageur_connecte
from db.database import get_db
from db.models_voyage import Voyageur
from metier import reservations
from metier.voyages import lister_reservations, reservation_en_dict

router = APIRouter(prefix="/reservations", tags=["Réservations"], route_class=RouteMetier)


class NouvelleReservation(BaseModel):
    reference_offre: str
    date_debut: date
    date_fin: date
    nb_voyageurs: int = Field(ge=1)


class ModificationReservation(BaseModel):                      # → un champ absent garde sa valeur
    date_debut: Optional[date] = None
    date_fin: Optional[date] = None
    nb_voyageurs: Optional[int] = Field(default=None, ge=1)


@router.get("")
def lister(voyageur: Voyageur = Depends(voyageur_connecte), db: Session = Depends(get_db)) -> list[dict]:
    return [reservation_en_dict(r) for r in lister_reservations(db, voyageur)]


@router.post("", status_code=201)
def creer(donnees: NouvelleReservation, voyageur: Voyageur = Depends(voyageur_connecte),
          db: Session = Depends(get_db)) -> dict:
    return reservations.creer_reservation(db, voyageur.utilisateur_id, **donnees.model_dump())


@router.patch("/{reference}")
def modifier(reference: str, donnees: ModificationReservation, voyageur: Voyageur = Depends(voyageur_connecte),
             db: Session = Depends(get_db)) -> dict:
    return reservations.modifier_reservation(db, voyageur.utilisateur_id, reference, **donnees.model_dump())


@router.post("/{reference}/annuler")
def annuler(reference: str, voyageur: Voyageur = Depends(voyageur_connecte), db: Session = Depends(get_db)) -> dict:
    """Annule et renvoie les frais : 0 % à plus de 7 jours, 20 % ensuite, 100 % après le début."""
    return reservations.annuler_reservation(db, voyageur.utilisateur_id, reference)
