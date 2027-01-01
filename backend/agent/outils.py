"""Outils locaux de l'agent : documents de l'agence (RAG) et calculs. Les offres et réservations passent par MCP."""
import importlib
import os
from dataclasses import dataclass, field
from datetime import date
from typing import Annotated, Literal, Optional

from langchain_core.tools import BaseTool, tool
from pydantic import Field
from sqlalchemy.orm import Session

from metier import ErreurMetier, budget, reservations
from shared.schemas import DemandeItineraire, Itineraire, ReponseSourcee

Destination = Literal["lisbonne", "marrakech", "fes", "agadir", "tanger", "chefchaouen"]
Rythme = Literal["calme", "modere", "soutenu"]


def module_rag():
    """Bouchon pendant le travail en parallèle, vrai RAG de la partie A après l'intégration."""
    bouchon = os.getenv("USE_RAG_STUB", "true").strip().lower() != "false"
    return importlib.import_module("backend.agent.rag_stub" if bouchon else "rag.api")


@dataclass
class Tour:
    """Ce qu'un message du voyageur produit, en plus du texte de la réponse."""
    itineraire: Optional[Itineraire] = None                    # → itinéraire courant de la conversation
    itineraire_modifie: bool = False                           # → à afficher avec cette réponse
    sources: list[dict] = field(default_factory=list)
    outils_appeles: list[dict] = field(default_factory=list)
    ecritures_refusees: list[str] = field(default_factory=list)  # → propositions refusées par les règles, au dernier passage

    def citer(self, sources) -> None:
        for source in sources:
            if source.model_dump() not in self.sources:
                self.sources.append(source.model_dump())


def construire_outils(db: Session, utilisateur_id: int, preferences: dict, tour: Tour) -> dict[str, BaseTool]:
    """utilisateur_id et les préférences viennent de la session : le modèle ne les voit pas dans les paramètres."""

    def reponse_rag(reponse: ReponseSourcee) -> dict:
        tour.citer(reponse.sources)
        return {"ok": True, "information_trouvee": reponse.information_trouvee, "reponse": reponse.reponse}

    def reponse_itineraire(itineraire: Itineraire) -> dict:
        if not itineraire.jours:
            return {"ok": False, "erreur": {"code": "ITINERAIRE_IMPOSSIBLE", "message": " ".join(itineraire.avertissements)}}
        tour.itineraire, tour.itineraire_modifie = itineraire, True
        tour.citer(etape.source for jour in itineraire.jours for etape in jour.etapes)
        return {"ok": True, "destination": itineraire.destination,
                "programme": [f"Jour {j.jour} : " + ", ".join(f"{e.lieu} ({e.duree})" for e in j.etapes)
                              for j in itineraire.jours],
                "avertissements": itineraire.avertissements}

    @tool
    def consulter_guides(question: str) -> dict:
        """Répond à une question sur une destination, un lieu, l'accessibilité ou des conseils pratiques, d'après les guides de l'agence."""
        return reponse_rag(module_rag().repondre_question(question, preferences))

    @tool
    def suggerer_destinations(envie: str, budget_mad: Optional[float] = None, duree_jours: Optional[int] = None) -> dict:
        """Propose des destinations quand le voyageur ne sait pas où aller."""
        criteres = {**preferences, "budget_mad": budget_mad or preferences.get("budget_max_mad"), "duree_jours": duree_jours}
        return reponse_rag(module_rag().suggerer_destinations(envie, {c: v for c, v in criteres.items() if v is not None}))

    @tool
    def expliquer_conditions(question: str) -> dict:
        """Explique les conditions de réservation et d'annulation, les bagages ou l'assurance."""
        return reponse_rag(module_rag().expliquer_conditions(question))

    @tool
    def generer_itineraire(
        destination: Destination,
        nb_jours: Annotated[int, Field(ge=1, le=14)],
        centres_interet: Optional[list[str]] = None,
        rythme: Optional[Rythme] = None,
        mobilite_reduite: Optional[bool] = None,
        composition_groupe: Optional[str] = None,
    ) -> dict:
        """Crée un programme jour par jour. Les paramètres absents viennent des préférences du voyageur."""
        demandes = {"centres_interet": centres_interet, "rythme": rythme, "mobilite_reduite": mobilite_reduite,
                    "composition_groupe": composition_groupe}
        criteres = {c: preferences.get(c) if v is None else v for c, v in demandes.items()}
        demande = DemandeItineraire(destination=destination, nb_jours=nb_jours,
                                    **{c: v for c, v in criteres.items() if v is not None})
        return reponse_itineraire(module_rag().generer_itineraire(demande))

    @tool
    def modifier_itineraire(consigne: str) -> dict:
        """Modifie le dernier programme de la conversation (ajouter une journée, alléger, adapter à une personne...)."""
        if tour.itineraire is None:
            raise ErreurMetier("PARAMETRE_INVALIDE", "Aucun programme dans cette conversation : il faut d'abord en créer un.")
        return reponse_itineraire(module_rag().modifier_itineraire(tour.itineraire, consigne))

    @tool
    def calculer_budget_voyage(
        references: Annotated[list[str], Field(description="Références d'offres, ex. OFF-1003", min_length=1, max_length=8)],
        date_debut: date,
        date_fin: date,
        nb_voyageurs: int,
        budget_mad: Optional[float] = None,
    ) -> dict:
        """Calcule le total, le coût par personne et l'écart avec le budget. Propose des offres moins chères en cas de dépassement."""
        references = [r.strip().upper() for r in references]
        calcul = budget.calculer_budget_voyage(db, references, date_debut, date_fin, nb_voyageurs, budget_mad)
        if calcul["dans_le_budget"] is False:
            propositions = budget.proposer_ajustements(db, references, date_debut, date_fin, nb_voyageurs, budget_mad)
            propositions.pop("actuel")
            propositions["remplacements"] = propositions["remplacements"][:5]
            calcul["ajustements"] = propositions
        return {"ok": True, **calcul}

    @tool
    def calculer_frais_annulation(reference_reservation: str) -> dict:
        """Calcule les frais si une réservation était annulée aujourd'hui, sans l'annuler."""
        return {"ok": True, **reservations.estimer_annulation(db, utilisateur_id, reference_reservation)}

    @tool
    def enregistrer_voyage(date_debut: date, nb_voyageurs: Annotated[int, Field(ge=1, le=50)],
                           budget_mad: Optional[float] = None) -> dict:
        """Enregistre le programme actuel dans « Mes voyages », quand le voyageur le valide. Le voyageur confirme ensuite."""
        raise ErreurMetier("ACTION_REFUSEE", "Cet enregistrement passe par la confirmation du voyageur.")  # → voir agent.executer

    return {o.name: o for o in (consulter_guides, suggerer_destinations, expliquer_conditions, generer_itineraire,
                                modifier_itineraire, calculer_budget_voyage, calculer_frais_annulation,
                                enregistrer_voyage)}
