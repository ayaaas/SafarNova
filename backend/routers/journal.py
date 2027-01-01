"""Journal des outils appelés par l'agent (administrateur)."""
from typing import Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.core.deps import exiger_role
from db.database import get_db
from db.models_agent import JournalAgent
from shared.schemas import UtilisateurCourant

router = APIRouter(prefix="/admin/journal-agent", tags=["Journal de l'agent"])


@router.get("")
def lister(utilisateur_id: Optional[int] = None, limite: int = Query(default=200, ge=1, le=1000),
           db: Session = Depends(get_db), _: UtilisateurCourant = Depends(exiger_role("admin"))) -> list[dict]:
    """Les appels les plus récents d'abord."""
    requete = select(JournalAgent).order_by(JournalAgent.id.desc()).limit(limite)
    if utilisateur_id is not None:
        requete = requete.where(JournalAgent.utilisateur_id == utilisateur_id)
    return [{"id": j.id, "horodatage": j.horodatage, "utilisateur_id": j.utilisateur_id,
             "conversation_id": j.conversation_id, "outil": j.outil, "parametres": j.parametres,
             "resume_resultat": j.resume_resultat, "statut": j.statut} for j in db.scalars(requete)]
