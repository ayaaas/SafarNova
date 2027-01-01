"""Préférences du voyageur connecté."""
from typing import Literal, Optional

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from backend.routers.commun import RouteMetier, voyageur_connecte
from db.database import get_db
from db.models_voyage import Voyageur
from metier.voyages import enregistrer_preferences, lire_preferences

router = APIRouter(prefix="/preferences", tags=["Préférences"], route_class=RouteMetier)


class Preferences(BaseModel):
    ville_depart: str = Field(default="Casablanca", min_length=2, max_length=60)
    centres_interet: list[str] = []
    rythme: Literal["calme", "modere", "soutenu"] = "modere"
    mobilite_reduite: bool = False
    composition_groupe: Optional[str] = Field(default=None, max_length=120)
    budget_max_mad: Optional[float] = Field(default=None, ge=0)


@router.get("", response_model=Preferences)
def lire(voyageur: Voyageur = Depends(voyageur_connecte)):
    return lire_preferences(voyageur)


@router.put("", response_model=Preferences)
def enregistrer(donnees: Preferences, voyageur: Voyageur = Depends(voyageur_connecte),
                db: Session = Depends(get_db)):
    """Remplace toutes les préférences."""
    return enregistrer_preferences(db, voyageur, donnees.model_dump())
