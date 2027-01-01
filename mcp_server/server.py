"""Serveur MCP de Safarnova (Streamable HTTP) : python -m mcp_server.server

Trois outils : rechercher_offres, consulter_voyages (lecture) et gerer_reservation (écriture).
L'identité vient de l'en-tête X-Utilisateur-Id envoyé par le backend. Elle n'apparaît pas dans les paramètres
des outils : le modèle ne peut donc ni la voir ni la changer.
"""
import logging
from datetime import date
from typing import Annotated, Callable, Optional

from mcp.server.fastmcp import Context, FastMCP
from pydantic import Field
from sqlalchemy.orm import Session

from db.database import SessionLocal
from db.init_db import creer_tables
from db.models_voyage import Voyageur
from metier import ErreurMetier, disponibilites, reservations, voyages

journal = logging.getLogger("safarnova.mcp")

mcp = FastMCP(
    "safarnova",
    instructions="Offres, dossiers et réservations de l'agence Safarnova. Dates au format AAAA-MM-JJ.",
    host="127.0.0.1", port=8001,                     # → accessible seulement depuis cette machine
    stateless_http=True, json_response=True,         # → chaque appel porte sa propre identité
)


def choix(*valeurs: str, description: str) -> Field:
    """Le modèle voit la liste des valeurs ; une valeur fausse donne notre format d'erreur, pas celui de Pydantic."""
    return Field(description=description, json_schema_extra={"enum": list(valeurs)})


DateISO = Annotated[str, Field(description="Date au format AAAA-MM-JJ")]


def lire_date(valeur: Optional[str], nom: str) -> Optional[date]:
    if not valeur:
        return None
    try:
        return date.fromisoformat(valeur)
    except ValueError:
        raise ErreurMetier("DATES_INVALIDES", f"{nom} doit être une date réelle au format AAAA-MM-JJ.")


def exiger(**parametres) -> None:
    manquants = [nom for nom, valeur in parametres.items() if valeur in (None, "")]
    if manquants:
        raise ErreurMetier("PARAMETRE_INVALIDE", f"Paramètre manquant : {', '.join(manquants)}.")


def utilisateur_de_la_session(ctx: Context) -> int:
    requete = ctx.request_context.request
    valeur = requete.headers.get("x-utilisateur-id", "") if requete is not None else ""
    if not valeur.isdigit():
        raise ErreurMetier("ACCES_REFUSE", "Utilisateur non identifié.")
    return int(valeur)


def voyageur_de_la_session(db: Session, ctx: Context) -> Voyageur:
    voyageur = voyages.profil_voyageur(db, utilisateur_de_la_session(ctx))
    if voyageur is None:
        raise ErreurMetier("ACCES_REFUSE", "Aucun profil voyageur pour cet utilisateur.")
    return voyageur


def executer(action: Callable[[Session], dict]) -> dict:
    """Ouvre une session et garantit une réponse {"ok": true, ...} ou {"ok": false, "erreur": {...}}."""
    with SessionLocal() as db:
        try:
            return {"ok": True, **action(db)}
        except ErreurMetier as erreur:
            db.rollback()
            return erreur.en_dict()
        except Exception:
            db.rollback()
            journal.exception("Erreur inattendue dans un outil MCP")       # → le détail reste dans la console
            return ErreurMetier("ERREUR_INTERNE", "Erreur interne du serveur MCP.").en_dict()


@mcp.tool()
def rechercher_offres(
    ctx: Context,
    type_offre: Annotated[str, choix(*disponibilites.TYPES_OFFRE, description="Type d'offre")],
    destination: Annotated[str, Field(description="lisbonne, marrakech, fes, agadir, tanger ou chefchaouen")],
    date_debut: DateISO,
    date_fin: DateISO,
    nb_voyageurs: int,
    prix_max: Annotated[Optional[float], Field(description="Tarif maximum en MAD, par nuit ou par personne")] = None,
) -> dict:
    """Cherche les hébergements, transports ou activités d'une destination, avec les tarifs et les places restantes."""
    def action(db: Session) -> dict:
        utilisateur_de_la_session(ctx)
        exiger(date_debut=date_debut, date_fin=date_fin)
        return {"offres": disponibilites.rechercher_offres(
            db, type_offre, destination, lire_date(date_debut, "date_debut"), lire_date(date_fin, "date_fin"),
            nb_voyageurs, prix_max)}
    return executer(action)


@mcp.tool()
def consulter_voyages(
    ctx: Context,
    rubrique: Annotated[str, choix("preferences", "itineraires", "reservations", description="Ce qu'il faut lire")],
    voyage_id: Annotated[Optional[int], Field(description="Limiter à un dossier de voyage")] = None,
    date_debut: Annotated[Optional[str], Field(description="Début de la période (AAAA-MM-JJ)")] = None,
    date_fin: Annotated[Optional[str], Field(description="Fin de la période (AAAA-MM-JJ)")] = None,
) -> dict:
    """Lit les préférences, les itinéraires ou les réservations du voyageur connecté."""
    def action(db: Session) -> dict:
        voyageur = voyageur_de_la_session(db, ctx)
        debut, fin = lire_date(date_debut, "date_debut"), lire_date(date_fin, "date_fin")
        if rubrique == "preferences":
            return {"preferences": voyages.lire_preferences(voyageur)}
        if rubrique == "reservations":
            trouvees = voyages.lister_reservations(db, voyageur, voyage_id, debut, fin)
            return {"reservations": [voyages.reservation_en_dict(r) for r in trouvees]}
        if rubrique == "itineraires":
            dossiers = ([voyages.obtenir_voyage(db, voyage_id, voyageur)] if voyage_id is not None
                        else voyages.lister_voyages(db, voyageur, debut, fin))
            return {"voyages": [{**voyages.voyage_en_resume(v),
                                 "itineraires": [voyages.itineraire_en_dict(i) for i in v.itineraires]}
                                for v in dossiers]}
        raise ErreurMetier("PARAMETRE_INVALIDE", "rubrique doit valoir : preferences, itineraires ou reservations.")
    return executer(action)


@mcp.tool()
def gerer_reservation(
    ctx: Context,
    operation: Annotated[str, choix("creer", "modifier", "annuler", description="Action à effectuer")],
    reference_offre: Annotated[Optional[str], Field(description="Pour creer, ex. OFF-1003")] = None,
    reference_reservation: Annotated[Optional[str], Field(description="Pour modifier ou annuler, ex. RSV-3012")] = None,
    date_debut: Annotated[Optional[str], Field(description="AAAA-MM-JJ, obligatoire pour creer")] = None,
    date_fin: Annotated[Optional[str], Field(description="AAAA-MM-JJ ; pour une activité, même jour que date_debut")] = None,
    nb_voyageurs: Annotated[Optional[int], Field(description="Obligatoire pour creer")] = None,
) -> dict:
    """Crée, modifie ou annule une réservation du voyageur connecté. Action d'écriture, à confirmer par le voyageur."""
    def action(db: Session) -> dict:
        utilisateur_id = utilisateur_de_la_session(ctx)
        debut, fin = lire_date(date_debut, "date_debut"), lire_date(date_fin, "date_fin")
        if operation == "creer":
            exiger(reference_offre=reference_offre, date_debut=debut, date_fin=fin, nb_voyageurs=nb_voyageurs)
            return reservations.creer_reservation(db, utilisateur_id, reference_offre, debut, fin, nb_voyageurs)
        if operation == "modifier":
            exiger(reference_reservation=reference_reservation)
            if debut is None and fin is None and nb_voyageurs is None:
                raise ErreurMetier("PARAMETRE_INVALIDE", "Indiquez au moins une date ou un nombre de voyageurs.")
            return reservations.modifier_reservation(db, utilisateur_id, reference_reservation, debut, fin, nb_voyageurs)
        if operation == "annuler":
            exiger(reference_reservation=reference_reservation)
            return reservations.annuler_reservation(db, utilisateur_id, reference_reservation)
        raise ErreurMetier("PARAMETRE_INVALIDE", "operation doit valoir : creer, modifier ou annuler.")
    return executer(action)


if __name__ == "__main__":
    creer_tables()
    mcp.run(transport="streamable-http")             # → http://127.0.0.1:8001/mcp
