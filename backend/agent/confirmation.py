"""Confirmation avant écriture : le modèle propose, le voyageur décide, le backend exécute.

Un appel du modèle à gerer_reservation ne fait qu'enregistrer une action en attente. Seule la fonction
`decider`, appelée après un clic ou un « oui » du voyageur, l'envoie au serveur MCP.
"""
import re
from datetime import date, datetime, timedelta
from typing import Literal, Optional

from pydantic import BaseModel, Field
from sqlalchemy import select, update
from sqlalchemy.orm import Session

from backend.agent import client_mcp, journal
from backend.agent.journal import mad
from db.models_agent import ActionEnAttente
from db.models_voyage import Offre, Reservation
from metier import ErreurMetier, reservations, voyages
from shared.schemas import Itineraire

OUTIL_ECRITURE = "gerer_reservation"
OUTIL_VOYAGE = "enregistrer_voyage"                           # → exécuté par le backend, sans passer par MCP
OUI = {"oui", "oui je confirme", "oui merci", "oui vas y", "oui c est bon", "je confirme", "confirme", "confirmer",
       "ok", "d accord", "vas y", "c est bon", "yes"}
NON = {"non", "non merci", "je refuse", "refuse", "refuser", "pas maintenant", "laisse tomber", "no"}


class DemandeReservation(BaseModel):
    operation: Literal["creer", "modifier", "annuler"]
    reference_offre: Optional[str] = None
    reference_reservation: Optional[str] = None
    date_debut: Optional[date] = None
    date_fin: Optional[date] = None
    nb_voyageurs: Optional[int] = None


class DemandeVoyage(BaseModel):
    date_debut: date
    nb_voyageurs: int = Field(ge=1, le=50)
    budget_mad: Optional[float] = Field(default=None, gt=0)


def lire_decision(message: str) -> Optional[str]:
    """Seul un « oui » ou un « non » sans rien d'autre compte : « oui mais 3 nuits » est une nouvelle demande."""
    texte = " ".join(re.sub(r"[^\w]+", " ", message.lower()).split())
    return "confirmer" if texte in OUI else "refuser" if texte in NON else None


def _periode(debut: date, fin: date) -> str:
    return f"le {debut:%d/%m/%Y}" if debut == fin else f"du {debut:%d/%m/%Y} au {fin:%d/%m/%Y}"


def _simuler(db: Session, utilisateur_id: int, d: DemandeReservation) -> str:
    """Vérifie toutes les règles sans rien enregistrer, puis décrit l'action avec les vrais montants."""
    if d.operation == "creer":
        manquants = [c for c in ("reference_offre", "date_debut", "date_fin", "nb_voyageurs") if getattr(d, c) is None]
        if manquants:
            raise ErreurMetier("PARAMETRE_INVALIDE", f"Paramètre manquant : {', '.join(manquants)}.")
        resultat = reservations.creer_reservation(db, utilisateur_id, d.reference_offre, d.date_debut, d.date_fin,
                                                  d.nb_voyageurs, simuler=True)
        offre = db.get(Offre, d.reference_offre.strip().upper())
        return (f"Réserver {offre.titre} ({offre.reference}) {_periode(d.date_debut, d.date_fin)} "
                f"pour {d.nb_voyageurs} pers. : {mad(resultat['montant_mad'])}")

    if not d.reference_reservation:
        raise ErreurMetier("PARAMETRE_INVALIDE", "Paramètre manquant : reference_reservation.")
    if d.operation == "annuler":
        frais = reservations.estimer_annulation(db, utilisateur_id, d.reference_reservation)
        return (f"Annuler {frais['reference']} ({frais['titre']}) : frais de {mad(frais['frais_annulation_mad'])}, "
                f"remboursement de {mad(frais['montant_rembourse_mad'])}")

    if d.date_debut is None and d.date_fin is None and d.nb_voyageurs is None:
        raise ErreurMetier("PARAMETRE_INVALIDE", "Indiquez au moins une date ou un nombre de voyageurs.")
    resultat = reservations.modifier_reservation(db, utilisateur_id, d.reference_reservation, d.date_debut, d.date_fin,
                                                 d.nb_voyageurs, simuler=True)
    actuelle = db.get(Reservation, resultat["reference_reservation"])
    periode = _periode(d.date_debut or actuelle.date_debut, d.date_fin or actuelle.date_fin)
    return (f"Modifier {actuelle.reference} ({actuelle.offre.titre}) : {periode} pour "
            f"{d.nb_voyageurs or actuelle.nb_voyageurs} pers., {mad(resultat['montant_mad'])} "
            f"au lieu de {mad(actuelle.montant_mad)}")


def proposer(db: Session, utilisateur_id: int, conversation_id: int, parametres: dict) -> ActionEnAttente:
    demande = DemandeReservation(**parametres)
    with Session(bind=db.get_bind(), autoflush=False) as essai:  # → session à part : la simulation finit par un rollback
        resume = _simuler(essai, utilisateur_id, demande)
    action = ActionEnAttente(conversation_id=conversation_id, outil=OUTIL_ECRITURE, resume=resume,
                             parametres=demande.model_dump(mode="json", exclude_none=True), statut="en_attente")
    db.add(action)
    db.commit()
    return action


def proposer_voyage(db: Session, utilisateur_id: int, conversation_id: int, parametres: dict,
                    itineraire: Optional[Itineraire]) -> ActionEnAttente:
    """Le programme est copié dans l'action : ce qui est enregistré est exactement ce que le voyageur a validé."""
    if itineraire is None:
        raise ErreurMetier("PARAMETRE_INVALIDE", "Aucun programme dans cette conversation : il faut d'abord en créer un.")
    d = DemandeVoyage(**parametres)
    fin = d.date_debut + timedelta(days=len(itineraire.jours) - 1)
    voyages.verifier_nouveau_voyage(db, itineraire.destination, d.date_debut, fin, d.nb_voyageurs, d.budget_mad)
    nb_jours = len(itineraire.jours)
    programme = f"Enregistrer le programme de {nb_jours} jour{'s' if nb_jours > 1 else ''}"
    voyageur = voyages.profil_voyageur(db, utilisateur_id)
    existant = voyageur and voyages.voyage_aux_dates(db, voyageur, itineraire.destination, d.date_debut, fin)
    if existant:
        resume = f"{programme} dans votre voyage « {existant.titre} »"
        if any(i.destination_id == itineraire.destination for i in existant.itineraires):
            resume += " (remplace l'itinéraire actuel)"
    else:
        budget = f", budget {mad(d.budget_mad)}" if d.budget_mad else ""
        resume = (f"{programme} dans un nouveau voyage « {voyages.titre_par_defaut(db, itineraire.destination, d.date_debut, fin)} », "
                  f"{_periode(d.date_debut, fin)} pour {d.nb_voyageurs} pers.{budget}")
    action = ActionEnAttente(conversation_id=conversation_id, outil=OUTIL_VOYAGE, resume=resume, statut="en_attente",
                             parametres={**d.model_dump(mode="json"), "date_fin": fin.isoformat(),
                                         "voyage_id": existant.id if existant else None,
                                         "itineraire": itineraire.model_dump(mode="json")})
    db.add(action)
    db.commit()
    return action


def _enregistrer_voyage(db: Session, utilisateur_id: int, p: dict) -> str:
    voyageur = voyages.profil_voyageur(db, utilisateur_id)
    itineraire = Itineraire(**p["itineraire"])
    if p["voyage_id"]:
        voyage = voyages.enregistrer_itineraire(db, voyages.obtenir_voyage(db, p["voyage_id"], voyageur), itineraire)
    else:
        voyage = voyages.creer_voyage(db, voyageur, itineraire.destination, date.fromisoformat(p["date_debut"]),
                                      date.fromisoformat(p["date_fin"]), p["nb_voyageurs"], p["budget_mad"],
                                      itineraire=itineraire)
    return f"C'est enregistré : « {voyage.titre} » est dans Mes voyages."


def actions_en_attente(db: Session, conversation_id: int) -> list[ActionEnAttente]:
    return list(db.scalars(select(ActionEnAttente).where(
        ActionEnAttente.conversation_id == conversation_id,
        ActionEnAttente.statut == "en_attente").order_by(ActionEnAttente.id)))


def action_en_dict(action: Optional[ActionEnAttente]) -> Optional[dict]:
    return action and {"id": f"act-{action.id}", "outil": action.outil, "resume": action.resume}


def expirer(db: Session, conversation_id: int) -> list[str]:
    """Le voyageur a répondu autre chose : un « oui » ultérieur ne doit pas valider une ancienne proposition."""
    abandonnees = actions_en_attente(db, conversation_id)
    resumes = [a.resume for a in abandonnees]
    for action in abandonnees:
        action.statut, action.traitee_le = "expiree", datetime.now()
    db.commit()
    return resumes


def _changer_statut(db: Session, action_id: int, avant: str, apres: str) -> bool:
    """Passage atomique d'un statut à l'autre : un double clic n'exécute l'action qu'une fois."""
    lignes = db.execute(update(ActionEnAttente).where(ActionEnAttente.id == action_id, ActionEnAttente.statut == avant)
                        .values(statut=apres, traitee_le=None if apres == "en_attente" else datetime.now())).rowcount
    db.commit()
    return lignes == 1


def _phrase(operation: str, resultat: dict) -> str:
    reference, montant = resultat["reference_reservation"], mad(resultat["montant_mad"])
    if operation == "creer":
        return f"C'est réservé : {reference}, {montant}."
    if operation == "modifier":
        return f"La réservation {reference} est modifiée : {montant}."
    return f"La réservation {reference} est annulée, avec {mad(resultat['frais_annulation_mad'])} de frais."


def decider(db: Session, utilisateur_id: int, conversation_id: int, action_id: int, decision: str) -> tuple[str, dict]:
    """Exécute ou refuse une action. Renvoie la phrase à afficher et la ligne « outil appelé »."""
    action = db.get(ActionEnAttente, action_id)
    if action is None or action.conversation_id != conversation_id:
        raise ErreurMetier("ACTION_EXPIREE", "Cette action n'existe pas dans cette conversation.")
    outil, parametres, resume = action.outil, dict(action.parametres), action.resume
    if not _changer_statut(db, action_id, "en_attente", "confirmee" if decision == "confirmer" else "refusee"):
        raise ErreurMetier("ACTION_EXPIREE", "Cette action a déjà été traitée ou n'est plus valable.")

    def noter(texte: str, statut: str) -> dict:
        visibles = {c: v for c, v in parametres.items() if c != "itineraire"}    # → le programme complet alourdirait le journal
        journal.enregistrer(db, utilisateur_id, conversation_id, outil, visibles, texte, statut)
        return {"outil": outil, "statut": statut, "resume": texte}

    if decision == "refuser":
        return "D'accord, je n'ai rien enregistré.", noter(f"Refusé par le voyageur : {resume}", "refuse")

    if outil == OUTIL_VOYAGE:
        try:
            phrase = _enregistrer_voyage(db, utilisateur_id, parametres)
        except ErreurMetier as erreur:                                          # → ex. date de départ passée entre-temps
            db.rollback()
            _changer_statut(db, action_id, "confirmee", "echec")
            return f"Je n'ai pas pu enregistrer ce programme : {erreur.message}", noter(f"{erreur.code} : {erreur.message}", "erreur")
        return phrase, noter(phrase, "succes")

    try:
        resultat = client_mcp.appeler_outil(client_mcp.decouvrir_outils(utilisateur_id)[outil], parametres)
    except client_mcp.ServeurMCPIndisponible as erreur:
        noter("MCP_INDISPONIBLE : le serveur de réservation ne répond pas", "erreur")
        if not erreur.envoye:
            _changer_statut(db, action_id, "confirmee", "en_attente")           # → rien n'est parti : on peut réessayer
            raise ErreurMetier("MCP_INDISPONIBLE", "Le service de réservation ne répond pas. Rien n'a été enregistré, "
                                                   "réessayez dans un instant.")
        _changer_statut(db, action_id, "confirmee", "echec")
        raise ErreurMetier("MCP_INDISPONIBLE", "Le service de réservation a cessé de répondre. Vérifiez vos réservations "
                                               "avant de recommencer.")
    if not resultat.get("ok"):                                                  # → ex. offre devenue complète entre-temps
        _changer_statut(db, action_id, "confirmee", "echec")
        return (f"Je n'ai pas pu terminer cette action : {resultat['erreur']['message']}",
                noter(journal.resumer(outil, resultat), "erreur"))
    phrase = _phrase(parametres["operation"], resultat)
    return phrase, noter(phrase, "succes")
