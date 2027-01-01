"""Créer, modifier et annuler une réservation.

utilisateur_id vient toujours de la session du backend, jamais du modèle.
Avec simuler=True, toutes les règles sont vérifiées et le résultat est calculé, mais rien n'est enregistré :
l'agent s'en sert pour présenter une action avant de demander la confirmation.
"""
from datetime import date, datetime, timedelta
from typing import Optional

from sqlalchemy import select
from sqlalchemy.orm import Session

from db.models_voyage import Offre, Reservation, Voyage, Voyageur
from metier import ErreurMetier
from metier.budget import calculer_frais_annulation, montant_offre
from metier import voyages as dossiers
from metier.disponibilites import verifier_dates, verifier_disponibilite, verifier_nb_voyageurs


def _voyageur(db: Session, utilisateur_id: int) -> Voyageur:
    voyageur = db.scalar(select(Voyageur).where(Voyageur.utilisateur_id == utilisateur_id))
    if voyageur is None:
        raise ErreurMetier("ACCES_REFUSE", "Seul un voyageur peut gérer des réservations.")
    return voyageur


def _reservation(db: Session, utilisateur_id: int, reference: str) -> Reservation:
    voyageur = _voyageur(db, utilisateur_id)
    reservation = db.get(Reservation, reference.strip().upper())
    if reservation is None:
        raise ErreurMetier("RESERVATION_INTROUVABLE", f"Aucune réservation {reference}.")
    if reservation.voyageur_id != voyageur.id:
        raise ErreurMetier("ACCES_REFUSE", "Cette réservation ne vous appartient pas.")
    return reservation


def _nouvelle_reference(db: Session) -> str:
    numeros = [int(ref.split("-")[1]) for ref in db.scalars(select(Reservation.reference))]
    return f"RSV-{max(numeros, default=3000) + 1}"


def _trouver_voyage(db: Session, voyageur: Voyageur, offre: Offre, debut: date, fin: date) -> Optional[Voyage]:
    """Voyage du voyageur qui contient ces dates et passe par la ville de l'offre."""
    voyages = list(db.scalars(select(Voyage).where(
        Voyage.voyageur_id == voyageur.id, Voyage.date_debut <= debut, Voyage.date_fin >= fin
    ).order_by(Voyage.id)))
    return next((v for v in voyages if v.destination_id == offre.destination_id),
                next((v for v in voyages if offre.destination_id in dossiers.villes(db, v)), None))


def _changer_dates(db: Session, voyage: Voyage, debut: date, fin: date) -> Voyage:
    automatique = voyage.titre == dossiers.titre_par_defaut(db, voyage.destination_id, voyage.date_debut, voyage.date_fin)
    voyage.date_debut, voyage.date_fin = debut, fin
    if automatique:
        voyage.titre = dossiers.titre_par_defaut(db, voyage.destination_id, debut, fin)
    return voyage


def _ouvrir_voyage(db: Session, voyageur: Voyageur, offre: Offre, debut: date, fin: date, nb: int) -> Voyage:
    """Aucun voyage vers cette ville à ces dates : on prolonge celui qui touche ces dates, sinon on en crée un."""
    for v in db.scalars(select(Voyage).where(
            Voyage.voyageur_id == voyageur.id, Voyage.destination_id == offre.destination_id,
            Voyage.date_debut <= fin + timedelta(days=1), Voyage.date_fin >= debut - timedelta(days=1)).order_by(Voyage.id)):
        premier, dernier = min(v.date_debut, debut), max(v.date_fin, fin)
        if dossiers.est_libre(v) and (dernier - premier).days < dossiers.DUREE_MAXIMALE:
            return _changer_dates(db, v, premier, dernier)
    voyage = Voyage(voyageur_id=voyageur.id, destination_id=offre.destination_id, date_debut=debut, date_fin=fin,
                    titre=dossiers.titre_par_defaut(db, offre.destination_id, debut, fin), nb_voyageurs=nb, budget_mad=None)
    db.add(voyage)
    db.flush()
    return voyage


def ranger_reservations(db: Session) -> int:
    """Remet dans un voyage de leur ville les réservations mal rangées ou sans voyage. Renvoie leur nombre."""
    deplacees = 0
    for r in db.scalars(select(Reservation).where(Reservation.statut == "confirmee").order_by(Reservation.date_debut,
                                                                                            Reservation.reference)):
        if r.voyage is not None and r.offre.destination_id in dossiers.villes(db, r.voyage):
            continue
        voyage = (_trouver_voyage(db, r.voyageur, r.offre, r.date_debut, r.date_fin)
                  or _ouvrir_voyage(db, r.voyageur, r.offre, r.date_debut, r.date_fin, r.nb_voyageurs))
        r.voyage = voyage
        db.flush()
        deplacees += 1
    db.commit()
    return deplacees


def _verifier_budget(db: Session, voyage: Optional[Voyage], montant: float, ignorer: Optional[str] = None) -> None:
    if voyage is None or voyage.budget_mad is None:
        return
    engage = sum(r.montant_mad for r in db.scalars(select(Reservation).where(
        Reservation.voyage_id == voyage.id, Reservation.statut == "confirmee")) if r.reference != ignorer)
    if engage + montant > voyage.budget_mad:
        raise ErreurMetier("BUDGET_INSUFFISANT",
                           f"Il reste {voyage.budget_mad - engage:.0f} MAD sur le budget de « {voyage.titre} », "
                           f"mais cette réservation coûte {montant:.0f} MAD.")


def _verifier_demande(offre: Offre, debut: date, fin: date, nb: int, aujourd_hui: Optional[date]) -> None:
    verifier_nb_voyageurs(nb)
    verifier_dates(offre.type_offre, debut, fin, aujourd_hui)
    if offre.type_offre == "activite" and debut != fin:
        raise ErreurMetier("DATES_INVALIDES", "Une activité dure un jour : choisissez une seule date.")


def _resultat(reservation: Reservation) -> dict:
    return {"reference_reservation": reservation.reference, "statut": reservation.statut,
            "montant_mad": reservation.montant_mad, "frais_annulation_mad": reservation.frais_annulation_mad}


def _terminer(db: Session, reservation: Reservation, simuler: bool) -> dict:
    resultat = _resultat(reservation)
    if simuler:
        db.rollback()
    else:
        db.commit()
    return resultat


def creer_reservation(db: Session, utilisateur_id: int, reference_offre: str, date_debut: date, date_fin: date,
                      nb_voyageurs: int, aujourd_hui: Optional[date] = None, simuler: bool = False) -> dict:
    voyageur = _voyageur(db, utilisateur_id)
    offre = db.get(Offre, reference_offre.strip().upper())
    if offre is None or not offre.actif:
        raise ErreurMetier("PARAMETRE_INVALIDE", f"Offre inconnue ou retirée de la vente : {reference_offre}.")
    _verifier_demande(offre, date_debut, date_fin, nb_voyageurs, aujourd_hui)
    verifier_disponibilite(db, offre, date_debut, date_fin, nb_voyageurs)
    montant = montant_offre(offre.type_offre, offre.tarif_mad, date_debut, date_fin, nb_voyageurs)
    voyage = _trouver_voyage(db, voyageur, offre, date_debut, date_fin)
    _verifier_budget(db, voyage, montant)
    voyage = voyage or _ouvrir_voyage(db, voyageur, offre, date_debut, date_fin, nb_voyageurs)

    reservation = Reservation(
        reference=_nouvelle_reference(db), voyageur_id=voyageur.id, voyage_id=voyage.id,
        offre_reference=offre.reference, date_debut=date_debut, date_fin=date_fin,
        nb_voyageurs=nb_voyageurs, montant_mad=montant, frais_annulation_mad=0, statut="confirmee")
    db.add(reservation)
    return _terminer(db, reservation, simuler)


def modifier_reservation(db: Session, utilisateur_id: int, reference: str, date_debut: Optional[date] = None,
                         date_fin: Optional[date] = None, nb_voyageurs: Optional[int] = None,
                         aujourd_hui: Optional[date] = None, simuler: bool = False) -> dict:
    """Les champs absents gardent leur valeur. Le montant est recalculé au tarif actuel."""
    aujourd_hui = aujourd_hui or date.today()
    reservation = _reservation(db, utilisateur_id, reference)
    if reservation.statut == "annulee":
        raise ErreurMetier("RESERVATION_DEJA_ANNULEE", f"{reservation.reference} est déjà annulée.")
    if reservation.date_debut < aujourd_hui:
        raise ErreurMetier("DATES_INVALIDES", "Cette réservation a déjà commencé, elle n'est plus modifiable.")

    debut = date_debut or reservation.date_debut
    fin = date_fin or reservation.date_fin
    nb = reservation.nb_voyageurs if nb_voyageurs is None else nb_voyageurs
    offre = reservation.offre
    _verifier_demande(offre, debut, fin, nb, aujourd_hui)
    verifier_disponibilite(db, offre, debut, fin, nb, ignorer_reservation=reservation.reference)
    montant = montant_offre(offre.type_offre, offre.tarif_mad, debut, fin, nb)
    voyage = _trouver_voyage(db, reservation.voyageur, offre, debut, fin)
    _verifier_budget(db, voyage, montant, ignorer=reservation.reference)
    if voyage is None:
        actuel = reservation.voyage
        seule = actuel is not None and dossiers.est_libre(actuel) and all(r is reservation for r in actuel.reservations)
        voyage = (_changer_dates(db, actuel, debut, fin) if seule                # → le voyage suit son unique réservation
                  else _ouvrir_voyage(db, reservation.voyageur, offre, debut, fin, nb))

    reservation.date_debut, reservation.date_fin, reservation.nb_voyageurs = debut, fin, nb
    reservation.montant_mad = montant
    reservation.voyage_id = voyage.id
    return _terminer(db, reservation, simuler)


def annuler_reservation(db: Session, utilisateur_id: int, reference: str,
                        aujourd_hui: Optional[date] = None, simuler: bool = False) -> dict:
    reservation = _reservation(db, utilisateur_id, reference)
    if reservation.statut == "annulee":
        raise ErreurMetier("RESERVATION_DEJA_ANNULEE", f"{reservation.reference} est déjà annulée.")
    frais = calculer_frais_annulation(reservation.montant_mad, reservation.date_debut, aujourd_hui)
    reservation.statut = "annulee"
    reservation.frais_annulation_mad = frais["frais_annulation_mad"]
    reservation.annulee_le = datetime.now()
    return _terminer(db, reservation, simuler)


def estimer_annulation(db: Session, utilisateur_id: int, reference: str, aujourd_hui: Optional[date] = None) -> dict:
    """Frais d'une annulation aujourd'hui, sans annuler."""
    reservation = _reservation(db, utilisateur_id, reference)
    if reservation.statut == "annulee":
        raise ErreurMetier("RESERVATION_DEJA_ANNULEE", f"{reservation.reference} est déjà annulée.")
    return {"reference": reservation.reference, "titre": reservation.offre.titre,
            "montant_mad": reservation.montant_mad,
            **calculer_frais_annulation(reservation.montant_mad, reservation.date_debut, aujourd_hui)}
