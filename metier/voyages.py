"""Lecture des dossiers d'un voyageur (préférences, itinéraires, réservations) et enregistrement d'un itinéraire.

Utilisé par l'API REST et par le serveur MCP : le contrôle d'accès n'est donc écrit qu'une seule fois.
"""
from datetime import date
from typing import Optional

from sqlalchemy import select
from sqlalchemy.orm import Session

from db.models_voyage import (Destination, EtapeItineraire, ItineraireVoyage, Preference, Reservation, Voyage,
                              Voyageur)
from metier import ErreurMetier
from shared.schemas import Itineraire

DUREE_MAXIMALE = 60  # → jours
CHAMPS_PREFERENCES = ("centres_interet", "rythme", "mobilite_reduite", "composition_groupe", "budget_max_mad")


def profil_voyageur(db: Session, utilisateur_id: int) -> Optional[Voyageur]:
    return db.scalar(select(Voyageur).where(Voyageur.utilisateur_id == utilisateur_id))


def obtenir_ou_creer_profil(db: Session, utilisateur_id: int, nom: str) -> Voyageur:
    """Un compte créé par l'administrateur n'a pas encore de profil : il est créé à la première utilisation."""
    voyageur = profil_voyageur(db, utilisateur_id)
    if voyageur is None:
        voyageur = Voyageur(utilisateur_id=utilisateur_id, nom=nom, ville_depart="Casablanca")
        db.add(voyageur)
        db.commit()
    return voyageur


# --- Préférences ---

def lire_preferences(voyageur: Voyageur) -> dict:
    p = voyageur.preferences or Preference(centres_interet=[], rythme="modere", mobilite_reduite=False)
    return {"ville_depart": voyageur.ville_depart, **{champ: getattr(p, champ) for champ in CHAMPS_PREFERENCES}}


def enregistrer_preferences(db: Session, voyageur: Voyageur, valeurs: dict) -> dict:
    if voyageur.preferences is None:
        voyageur.preferences = Preference()
    for champ in CHAMPS_PREFERENCES:
        setattr(voyageur.preferences, champ, valeurs[champ])
    voyageur.ville_depart = valeurs["ville_depart"]
    db.commit()
    return lire_preferences(voyageur)


# --- Conversion en dictionnaires (formats de la section 3.5 du plan) ---

def reservation_en_dict(r: Reservation) -> dict:
    return {"reference": r.reference, "voyage_id": r.voyage_id, "reference_offre": r.offre_reference,
            "type_offre": r.offre.type_offre, "titre": r.offre.titre, "destination": r.offre.destination_id,
            "date_debut": r.date_debut.isoformat(), "date_fin": r.date_fin.isoformat(),
            "nb_voyageurs": r.nb_voyageurs, "montant_mad": r.montant_mad,
            "frais_annulation_mad": r.frais_annulation_mad, "statut": r.statut}


def itineraire_en_dict(itineraire: ItineraireVoyage) -> dict:
    """Même forme que shared.schemas.Itineraire : les étapes sont regroupées par jour."""
    jours: dict[int, list] = {}
    for e in itineraire.etapes:
        jours.setdefault(e.jour, []).append({
            "ordre": e.ordre, "lieu": e.lieu, "activite": e.activite, "duree": e.duree,
            "cout_estime_mad": e.cout_estime_mad, "passage_id": e.passage_id,
            "source": {"document_id": e.source_document_id, "titre": e.source_titre,
                       "page": e.source_page, "section": e.source_section}})
    return {"destination": itineraire.destination_id,
            "jours": [{"jour": jour, "etapes": etapes} for jour, etapes in sorted(jours.items())],
            "avertissements": itineraire.avertissements}


def cout_total(voyage: Voyage) -> float:
    """Somme des réservations confirmées, comme pour le contrôle du budget."""
    return round(sum(r.montant_mad for r in voyage.reservations if r.statut == "confirmee"), 2)


def voyage_en_resume(voyage: Voyage) -> dict:
    return {"id": voyage.id, "titre": voyage.titre, "destination": voyage.destination_id,
            "voyageur": voyage.voyageur.nom,
            "date_debut": voyage.date_debut.isoformat(), "date_fin": voyage.date_fin.isoformat(),
            "nb_voyageurs": voyage.nb_voyageurs, "budget_mad": voyage.budget_mad,
            "cout_total_mad": cout_total(voyage)}


def voyage_en_detail(voyage: Voyage) -> dict:
    """`itineraire` suit le contrat ; `itineraires` les contient tous (ex. Fès puis Chefchaouen)."""
    itineraires = [itineraire_en_dict(i) for i in sorted(voyage.itineraires, key=lambda i: i.id)]
    return {**voyage_en_resume(voyage), "itineraire": itineraires[0] if itineraires else None,
            "itineraires": itineraires,
            "reservations": [reservation_en_dict(r) for r in sorted(voyage.reservations, key=lambda r: r.reference)]}


# --- Lecture avec contrôle d'accès ---

def _dans_la_periode(requete, modele, debut: Optional[date], fin: Optional[date]):
    """Garde les éléments qui chevauchent la période (chaque borne est facultative)."""
    if debut and fin and fin < debut:
        raise ErreurMetier("DATES_INVALIDES", "La date de fin est avant la date de début.")
    if debut:
        requete = requete.where(modele.date_fin >= debut)
    if fin:
        requete = requete.where(modele.date_debut <= fin)
    return requete


def lister_voyages(db: Session, voyageur: Optional[Voyageur], debut: Optional[date] = None,
                   fin: Optional[date] = None) -> list[Voyage]:
    """voyageur=None : tous les dossiers (réservé au conseiller, contrôlé dans le routeur)."""
    requete = _dans_la_periode(select(Voyage), Voyage, debut, fin)
    if voyageur is not None:
        requete = requete.where(Voyage.voyageur_id == voyageur.id)
    return list(db.scalars(requete.order_by(Voyage.date_debut)))


def obtenir_voyage(db: Session, voyage_id: int, voyageur: Optional[Voyageur]) -> Voyage:
    """Même message si le dossier n'existe pas ou appartient à quelqu'un d'autre : rien n'est révélé."""
    voyage = db.get(Voyage, voyage_id)
    if voyage is None or (voyageur is not None and voyage.voyageur_id != voyageur.id):
        raise ErreurMetier("ACCES_REFUSE", f"Le voyage {voyage_id} n'est pas dans vos dossiers.")
    return voyage


def lister_reservations(db: Session, voyageur: Voyageur, voyage_id: Optional[int] = None,
                        debut: Optional[date] = None, fin: Optional[date] = None) -> list[Reservation]:
    requete = select(Reservation).where(Reservation.voyageur_id == voyageur.id)
    if voyage_id is not None:
        requete = requete.where(Reservation.voyage_id == obtenir_voyage(db, voyage_id, voyageur).id)
    requete = _dans_la_periode(requete, Reservation, debut, fin)
    return list(db.scalars(requete.order_by(Reservation.date_debut, Reservation.reference)))


# --- Création d'un voyage ---

def titre_par_defaut(db: Session, destination: str, debut: date, fin: date) -> str:
    jours = (fin - debut).days + 1
    return f"{db.get(Destination, destination).nom} — {jours} jour{'s' if jours > 1 else ''}"


def villes(db: Session, voyage: Voyage) -> set[str]:
    """Villes du voyage : sa destination, celles de ses itinéraires et celles de son titre (« Fès et Chefchaouen »)."""
    titre = voyage.titre.lower()
    nommees = {d.id for d in db.scalars(select(Destination)) if d.nom.lower() in titre}
    return {voyage.destination_id, *(i.destination_id for i in voyage.itineraires), *nommees}


def est_libre(voyage: Voyage) -> bool:
    """Sans budget ni itinéraire : ses dates peuvent suivre les réservations ou un voyage plus complet."""
    return voyage.budget_mad is None and not voyage.itineraires


def voyage_aux_dates(db: Session, voyageur: Voyageur, destination: str, debut: date, fin: date) -> Optional[Voyage]:
    """Voyage du voyageur vers cette destination qui contient ces dates."""
    return db.scalar(select(Voyage).where(Voyage.voyageur_id == voyageur.id, Voyage.destination_id == destination,
                                          Voyage.date_debut <= debut, Voyage.date_fin >= fin).order_by(Voyage.id))


def verifier_nouveau_voyage(db: Session, destination: str, debut: date, fin: date, nb_voyageurs: int,
                            budget_mad: Optional[float]) -> None:
    if db.get(Destination, destination) is None:
        raise ErreurMetier("DESTINATION_INCONNUE", f"Destination inconnue : {destination}.")
    if debut < date.today():
        raise ErreurMetier("DATES_INVALIDES", "La date de départ est déjà passée.")
    if fin < debut:
        raise ErreurMetier("DATES_INVALIDES", "La date de retour est avant la date de départ.")
    if (fin - debut).days >= DUREE_MAXIMALE:
        raise ErreurMetier("DATES_INVALIDES", f"Un voyage dure au plus {DUREE_MAXIMALE} jours.")
    if nb_voyageurs < 1:
        raise ErreurMetier("PARAMETRE_INVALIDE", "Le nombre de voyageurs doit être au moins 1.")
    if budget_mad is not None and budget_mad <= 0:
        raise ErreurMetier("PARAMETRE_INVALIDE", "Le budget doit être supérieur à 0.")


def creer_voyage(db: Session, voyageur: Voyageur, destination: str, debut: date, fin: date, nb_voyageurs: int,
                 budget_mad: Optional[float] = None, titre: Optional[str] = None,
                 itineraire: Optional[Itineraire] = None) -> Voyage:
    """Crée le voyage et y range les réservations déjà faites à ces dates vers cette destination."""
    destination = destination.strip().lower()
    verifier_nouveau_voyage(db, destination, debut, fin, nb_voyageurs, budget_mad)
    if itineraire is not None and len(itineraire.jours) > (fin - debut).days + 1:
        raise ErreurMetier("DATES_INVALIDES", f"Le programme dure {len(itineraire.jours)} jours : choisissez un séjour aussi long.")
    # Un voyage ouvert par une réservation à ces dates est complété, pas doublé
    voyage = next((v for v in db.scalars(select(Voyage).where(
        Voyage.voyageur_id == voyageur.id, Voyage.destination_id == destination, Voyage.date_debut >= debut,
        Voyage.date_fin <= fin).order_by(Voyage.id)) if est_libre(v)), None) or Voyage(voyageur_id=voyageur.id, destination_id=destination)
    voyage.date_debut, voyage.date_fin, voyage.nb_voyageurs, voyage.budget_mad = debut, fin, nb_voyageurs, budget_mad
    voyage.titre = (titre or "").strip() or titre_par_defaut(db, destination, debut, fin)
    db.add(voyage)
    db.flush()
    for r in db.scalars(select(Reservation).where(Reservation.voyageur_id == voyageur.id, Reservation.voyage_id.is_(None),
                                                  Reservation.statut == "confirmee", Reservation.date_debut >= debut,
                                                  Reservation.date_fin <= fin)):
        if r.offre.destination_id == destination:
            r.voyage_id = voyage.id
    if itineraire is not None:
        return enregistrer_itineraire(db, voyage, itineraire)  # → enregistre tout ensemble
    db.commit()
    db.refresh(voyage)
    return voyage


# --- Enregistrement d'un itinéraire ---

def enregistrer_itineraire(db: Session, voyage: Voyage, itineraire: Itineraire) -> Voyage:
    """Remplace l'itinéraire de cette destination ; ceux des autres destinations du voyage sont gardés."""
    destination = itineraire.destination.strip().lower()
    if db.get(Destination, destination) is None:
        raise ErreurMetier("DESTINATION_INCONNUE", f"Destination inconnue : {itineraire.destination}.")
    enregistre = next((i for i in voyage.itineraires if i.destination_id == destination), None)
    if enregistre is None:
        enregistre = ItineraireVoyage(destination_id=destination)
        voyage.itineraires.append(enregistre)
    enregistre.avertissements = itineraire.avertissements
    enregistre.etapes = [
        EtapeItineraire(jour=jour.jour, ordre=e.ordre, lieu=e.lieu, activite=e.activite, duree=e.duree,
                        cout_estime_mad=e.cout_estime_mad, passage_id=e.passage_id,
                        source_document_id=e.source.document_id, source_titre=e.source.titre,
                        source_page=e.source.page, source_section=e.source.section)
        for jour in itineraire.jours for e in jour.etapes]
    db.commit()
    db.refresh(voyage)
    return voyage
