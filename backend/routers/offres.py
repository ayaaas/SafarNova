"""Recherche d'offres (tous) et gestion du catalogue (conseiller)."""
from datetime import date
from typing import Literal, Optional

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from backend.core.deps import exiger_role, get_current_user
from backend.routers.commun import RouteMetier
from db.database import get_db
from metier import offres
from metier.disponibilites import rechercher_offres
from shared.schemas import UtilisateurCourant

router = APIRouter(prefix="/offres", tags=["Offres"], route_class=RouteMetier)
conseiller = exiger_role("conseiller")
TypeOffre = Literal["hebergement", "transport", "activite"]


class NouvelleOffre(BaseModel):
    type_offre: TypeOffre
    destination: str
    titre: str = Field(min_length=3, max_length=160)
    description: str = ""
    tarif_mad: float = Field(gt=0)
    capacite: int = Field(ge=1)                                # → chambres (hébergement) ou places
    personnes_max: Optional[int] = Field(default=None, ge=1)   # → obligatoire pour un hébergement
    accessible_pmr: bool = False


class ModificationOffre(BaseModel):                            # → seuls les champs envoyés sont modifiés
    titre: str = Field(default=None, min_length=3, max_length=160)
    description: str = None
    tarif_mad: float = Field(default=None, gt=0)
    capacite: int = Field(default=None, ge=0)
    personnes_max: int = Field(default=None, ge=1)
    accessible_pmr: bool = None
    actif: bool = None                                         # → False = retirée de la vente


@router.get("")
def rechercher(type_offre: TypeOffre, destination: str, date_debut: date, date_fin: date, nb_voyageurs: int = 1,
               prix_max: Optional[float] = None, db: Session = Depends(get_db),
               _: UtilisateurCourant = Depends(get_current_user)) -> list[dict]:
    """Offres en vente, triées par prix, avec leur disponibilité aux dates demandées."""
    return rechercher_offres(db, type_offre, destination, date_debut, date_fin, nb_voyageurs, prix_max)


@router.get("/catalogue")
def catalogue(type_offre: Optional[TypeOffre] = None, destination: Optional[str] = None,
              db: Session = Depends(get_db), _: UtilisateurCourant = Depends(conseiller)) -> list[dict]:
    """Toutes les offres avec leur capacité, même retirées de la vente (espace conseiller)."""
    return offres.catalogue(db, type_offre, destination)


@router.post("", status_code=201)
def creer(donnees: NouvelleOffre, db: Session = Depends(get_db),
          _: UtilisateurCourant = Depends(conseiller)) -> dict:
    return offres.creer_offre(db, donnees.model_dump())


@router.patch("/{reference}")
def modifier(reference: str, donnees: ModificationOffre, db: Session = Depends(get_db),
             _: UtilisateurCourant = Depends(conseiller)) -> dict:
    return offres.modifier_offre(db, reference, donnees.model_dump(exclude_unset=True))
