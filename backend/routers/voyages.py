"""Dossiers de voyage : un voyageur voit les siens, un conseiller les voit tous."""
import logging
from datetime import date
from typing import Optional

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from backend.core.deps import exiger_role
from backend.agent.agent import _explication
from backend.agent.outils import module_rag
from backend.routers.commun import RouteMetier, voyageur_connecte
from db.database import get_db
from db.models_voyage import Voyageur
from metier import ErreurMetier, voyages
from rag.llm import est_limite_de_debit
from shared.llm import ModeleMalConfigure
from shared.schemas import DemandeItineraire, Itineraire, UtilisateurCourant

journal = logging.getLogger("safarnova.voyages")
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


class NouveauVoyage(BaseModel):
    destination: str
    date_debut: date
    date_fin: date
    nb_voyageurs: int = Field(ge=1, le=50)
    budget_mad: Optional[float] = Field(default=None, gt=0)
    titre: Optional[str] = Field(default=None, max_length=160)
    itineraire: Optional[Itineraire] = None                    # → programme de l'assistant, enregistré en même temps


@router.post("", status_code=201)
def creer(donnees: NouveauVoyage, voyageur: Voyageur = Depends(voyageur_connecte), db: Session = Depends(get_db)) -> dict:
    voyage = voyages.creer_voyage(db, voyageur, donnees.destination, donnees.date_debut, donnees.date_fin,
                                  donnees.nb_voyageurs, donnees.budget_mad, donnees.titre, donnees.itineraire)
    return voyages.voyage_en_detail(voyage)


@router.get("/{voyage_id}")
def detail(voyage_id: int, voyageur: Optional[Voyageur] = Depends(perimetre), db: Session = Depends(get_db)) -> dict:
    return voyages.voyage_en_detail(voyages.obtenir_voyage(db, voyage_id, voyageur))


@router.post("/{voyage_id}/itineraire", status_code=201)
def generer_itineraire(voyage_id: int, voyageur: Voyageur = Depends(voyageur_connecte), db: Session = Depends(get_db)) -> dict:
    """Crée et enregistre un programme pour les dates du voyage, avec les préférences du voyageur et les guides."""
    voyage = voyages.obtenir_voyage(db, voyage_id, voyageur)
    preferences = voyages.lire_preferences(voyageur)
    criteres = {c: preferences[c] for c in ("centres_interet", "rythme", "mobilite_reduite", "composition_groupe")}
    demande = DemandeItineraire(destination=voyage.destination_id, nb_jours=min((voyage.date_fin - voyage.date_debut).days + 1, 14),
                                **{c: v for c, v in criteres.items() if v is not None})
    try:
        itineraire = module_rag().generer_itineraire(demande)
    except ModeleMalConfigure as erreur:
        raise ErreurMetier("AGENT_INDISPONIBLE", str(erreur))
    except Exception as erreur:
        journal.exception("Échec de la création d'un itinéraire")
        raise ErreurMetier("AGENT_INDISPONIBLE", _explication(erreur, est_limite_de_debit(erreur)))
    if not itineraire.jours:
        raison = ("les guides réels ne sont pas activés (USE_RAG_STUB=false dans .env, puis python -m rag.indexer)."
                  if module_rag().__name__.endswith("rag_stub") else
                  "aucun lieu trouvé dans les guides. S'ils ne sont pas encore indexés : python -m rag.indexer.")
        raise ErreurMetier("ITINERAIRE_IMPOSSIBLE", f"Pas de programme possible : {raison}")
    return voyages.voyage_en_detail(voyages.enregistrer_itineraire(db, voyage, itineraire))


@router.put("/{voyage_id}/itineraire")
def enregistrer_itineraire(voyage_id: int, itineraire: Itineraire, voyageur: Optional[Voyageur] = Depends(perimetre),
                           db: Session = Depends(get_db)) -> dict:
    """Enregistre l'itinéraire généré ; remplace celui de la même destination s'il existe."""
    voyage = voyages.obtenir_voyage(db, voyage_id, voyageur)
    return voyages.voyage_en_detail(voyages.enregistrer_itineraire(db, voyage, itineraire))
