"""Liste des destinations de l'agence."""
from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.core.deps import get_current_user
from db.database import get_db
from db.models_voyage import Destination
from shared.schemas import UtilisateurCourant

router = APIRouter(prefix="/destinations", tags=["Destinations"])


@router.get("")
def lister(db: Session = Depends(get_db), _: UtilisateurCourant = Depends(get_current_user)) -> list[dict]:
    return [{"id": d.id, "nom": d.nom, "pays": d.pays, "description": d.description}
            for d in db.scalars(select(Destination).order_by(Destination.nom))]
