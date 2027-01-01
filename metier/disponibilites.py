"""Recherche d'offres et calcul des places restantes."""
from datetime import date, timedelta
from typing import Optional

from sqlalchemy import select
from sqlalchemy.orm import Session

from db.models_voyage import Destination, Offre, Reservation
from metier import ErreurMetier

TYPES_OFFRE = ("hebergement", "transport", "activite")


def verifier_dates(type_offre: str, date_debut: date, date_fin: date, aujourd_hui: Optional[date] = None) -> None:
    aujourd_hui = aujourd_hui or date.today()
    if date_fin < date_debut:
        raise ErreurMetier("DATES_INVALIDES", "La date de fin est avant la date de début.")
    if date_debut < aujourd_hui:
        raise ErreurMetier("DATES_INVALIDES", "La date de début est déjà passée.")
    if type_offre == "hebergement" and date_fin == date_debut:
        raise ErreurMetier("DATES_INVALIDES", "Un hébergement se réserve pour au moins une nuit.")


def verifier_nb_voyageurs(nb_voyageurs: int) -> None:
    if nb_voyageurs < 1:
        raise ErreurMetier("PARAMETRE_INVALIDE", "Le nombre de voyageurs doit être au moins 1.")


def jours_occupes(type_offre: str, date_debut: date, date_fin: date) -> set[date]:
    """Jours pendant lesquels une réservation prend de la capacité.

    - hébergement : chaque nuit, donc le jour du départ est libre pour le client suivant ;
    - transport (aller-retour) : le jour de l'aller et celui du retour ;
    - activité : chaque jour de la période.
    """
    if type_offre == "transport":
        return {date_debut, date_fin}
    nb_jours = (date_fin - date_debut).days + (0 if type_offre == "hebergement" else 1)
    return {date_debut + timedelta(days=i) for i in range(nb_jours)}


def unites_demandees(offre: Offre, nb_voyageurs: int) -> int:
    """Un groupe prend une chambre, ou une place par personne pour le transport et les activités."""
    return 1 if offre.type_offre == "hebergement" else nb_voyageurs


def places_par_jour(db: Session, offre: Offre, date_debut: date, date_fin: date,
                    ignorer_reservation: Optional[str] = None) -> dict[date, int]:
    """Places (ou chambres) restantes pour chaque jour concerné."""
    restantes = {jour: offre.capacite for jour in jours_occupes(offre.type_offre, date_debut, date_fin)}
    requete = select(Reservation).where(
        Reservation.offre_reference == offre.reference,
        Reservation.statut == "confirmee",
        Reservation.date_debut <= date_fin,
        Reservation.date_fin >= date_debut,
    )
    for reservation in db.scalars(requete):
        if reservation.reference == ignorer_reservation:       # → en modification, on ne se bloque pas soi-même
            continue
        prises = unites_demandees(offre, reservation.nb_voyageurs)
        for jour in jours_occupes(offre.type_offre, reservation.date_debut, reservation.date_fin):
            if jour in restantes:
                restantes[jour] -= prises
    return restantes


def capacite_restante(db: Session, offre: Offre, date_debut: date, date_fin: date,
                      ignorer_reservation: Optional[str] = None) -> int:
    """Capacité garantie sur toute la période : celle du jour le plus chargé."""
    return max(0, min(places_par_jour(db, offre, date_debut, date_fin, ignorer_reservation).values()))


def verifier_disponibilite(db: Session, offre: Offre, date_debut: date, date_fin: date, nb_voyageurs: int,
                           ignorer_reservation: Optional[str] = None) -> None:
    if offre.personnes_max and nb_voyageurs > offre.personnes_max:
        raise ErreurMetier("PARAMETRE_INVALIDE",
                           f"{offre.titre} accueille au maximum {offre.personnes_max} personnes par chambre.")
    restante = capacite_restante(db, offre, date_debut, date_fin, ignorer_reservation)
    if restante < unites_demandees(offre, nb_voyageurs):
        raise ErreurMetier("OFFRE_COMPLETE",
                           f"{offre.titre} est complet à ces dates (capacité restante : {restante}).")


def rechercher_offres(db: Session, type_offre: str, destination: str, date_debut: date, date_fin: date,
                      nb_voyageurs: int, prix_max: Optional[float] = None,
                      aujourd_hui: Optional[date] = None) -> list[dict]:
    """Offres triées par prix, avec leur disponibilité (les offres complètes restent visibles)."""
    if type_offre not in TYPES_OFFRE:
        raise ErreurMetier("PARAMETRE_INVALIDE", f"type_offre doit valoir : {', '.join(TYPES_OFFRE)}.")
    if prix_max is not None and prix_max < 0:
        raise ErreurMetier("PARAMETRE_INVALIDE", "Le prix maximum ne peut pas être négatif.")
    verifier_nb_voyageurs(nb_voyageurs)
    destination = destination.strip().lower()
    if db.get(Destination, destination) is None:
        connues = ", ".join(db.scalars(select(Destination.id).order_by(Destination.id)))
        raise ErreurMetier("DESTINATION_INCONNUE", f"Destination inconnue : {destination}. Choix : {connues}.")
    verifier_dates(type_offre, date_debut, date_fin, aujourd_hui)

    requete = select(Offre).where(Offre.type_offre == type_offre, Offre.destination_id == destination,
                                  Offre.actif.is_(True))
    if prix_max is not None:
        requete = requete.where(Offre.tarif_mad <= prix_max)

    resultats = []
    for offre in db.scalars(requete.order_by(Offre.tarif_mad, Offre.reference)):
        if offre.personnes_max and nb_voyageurs > offre.personnes_max:
            continue                                            # → chambre trop petite pour le groupe
        par_jour = places_par_jour(db, offre, date_debut, date_fin).values()
        # → une activité dure un seul jour : il suffit qu'un jour du séjour ait assez de places
        restante = max(0, max(par_jour) if type_offre == "activite" else min(par_jour))
        resultats.append({
            "reference": offre.reference, "type_offre": offre.type_offre, "titre": offre.titre,
            "destination": offre.destination_id, "tarif_mad": offre.tarif_mad, "unite": offre.unite,
            "capacite_restante": restante,
            "disponible": restante >= unites_demandees(offre, nb_voyageurs),
        })
    return resultats
