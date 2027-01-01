"""Gestion du catalogue d'offres par les conseillers."""
from collections import Counter
from datetime import date
from typing import Optional

from sqlalchemy import select
from sqlalchemy.orm import Session

from db.models_voyage import Destination, Offre, Reservation
from metier import ErreurMetier
from metier.disponibilites import jours_occupes, unites_demandees


def offre_en_dict(offre: Offre) -> dict:
    return {"reference": offre.reference, "type_offre": offre.type_offre, "destination": offre.destination_id,
            "titre": offre.titre, "description": offre.description, "tarif_mad": offre.tarif_mad,
            "unite": offre.unite, "capacite": offre.capacite, "personnes_max": offre.personnes_max,
            "accessible_pmr": offre.accessible_pmr, "actif": offre.actif}


def catalogue(db: Session, type_offre: Optional[str] = None, destination: Optional[str] = None) -> list[dict]:
    """Toutes les offres, y compris celles retirées de la vente."""
    requete = select(Offre)
    if type_offre:
        requete = requete.where(Offre.type_offre == type_offre)
    if destination:
        requete = requete.where(Offre.destination_id == destination)
    return [offre_en_dict(o) for o in db.scalars(requete.order_by(Offre.reference))]


def creer_offre(db: Session, valeurs: dict) -> dict:
    destination = valeurs.pop("destination")
    if db.get(Destination, destination) is None:
        raise ErreurMetier("DESTINATION_INCONNUE", f"Destination inconnue : {destination}.")
    hebergement = valeurs["type_offre"] == "hebergement"
    if hebergement and not valeurs.get("personnes_max"):
        raise ErreurMetier("PARAMETRE_INVALIDE", "Indiquez le nombre de personnes par chambre (personnes_max).")
    if not hebergement:
        valeurs["personnes_max"] = None
    numeros = [int(ref.split("-")[1]) for ref in db.scalars(select(Offre.reference))]
    offre = Offre(reference=f"OFF-{max(numeros, default=1000) + 1}", destination_id=destination,
                  unite="nuit" if hebergement else "personne", actif=True, **valeurs)
    db.add(offre)
    db.commit()
    return offre_en_dict(offre)


def _maximum_reserve(db: Session, offre: Offre, aujourd_hui: date) -> int:
    """Nombre de chambres ou de places déjà réservées le jour à venir le plus chargé."""
    occupation: Counter = Counter()
    for r in db.scalars(select(Reservation).where(Reservation.offre_reference == offre.reference,
                                                  Reservation.statut == "confirmee",
                                                  Reservation.date_fin >= aujourd_hui)):
        for jour in jours_occupes(offre.type_offre, r.date_debut, r.date_fin):
            if jour >= aujourd_hui:
                occupation[jour] += unites_demandees(offre, r.nb_voyageurs)
    return max(occupation.values(), default=0)


def modifier_offre(db: Session, reference: str, valeurs: dict, aujourd_hui: Optional[date] = None) -> dict:
    """Ne change que les champs fournis. Les réservations existantes gardent leur montant."""
    offre = db.get(Offre, reference.strip().upper())
    if offre is None:
        raise ErreurMetier("PARAMETRE_INVALIDE", f"Offre inconnue : {reference}.")
    if "capacite" in valeurs:
        reserve = _maximum_reserve(db, offre, aujourd_hui or date.today())
        if valeurs["capacite"] < reserve:
            raise ErreurMetier("PARAMETRE_INVALIDE",
                               f"Capacité trop basse : {reserve} déjà réservées le jour le plus chargé.")
    if offre.type_offre != "hebergement":
        valeurs.pop("personnes_max", None)
    for champ, valeur in valeurs.items():
        setattr(offre, champ, valeur)
    db.commit()
    return offre_en_dict(offre)
