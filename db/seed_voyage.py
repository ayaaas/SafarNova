"""Jeu de démonstration du domaine (partie B) : python -m db.seed_voyage

Efface puis recrée les données de voyage. Les dates sont relatives au jour du lancement,
pour que les scénarios de démo restent valables. Les comptes de connexion sont créés par db.seed_auth (A).
"""
from datetime import date, datetime, time, timedelta
from typing import Optional

from sqlalchemy import delete
from sqlalchemy.orm import Session

from db.database import SessionLocal
from db.init_db import creer_tables
from db.models_voyage import (Destination, EtapeItineraire, ItineraireVoyage, Offre, Preference, Reservation,
                              Voyage, Voyageur)
from metier.budget import calculer_frais_annulation, montant_offre

DESTINATIONS = [
    ("lisbonne", "Lisbonne", "Portugal", "Capitale portugaise : azulejos, collines et bord du Tage."),
    ("marrakech", "Marrakech", "Maroc", "Médina, palais, jardins et place Jemaa el-Fna."),
    ("fes", "Fès", "Maroc", "Médina médiévale, artisanat et médersas."),
    ("agadir", "Agadir", "Maroc", "Station balnéaire au climat doux."),
    ("tanger", "Tanger", "Maroc", "Ville du détroit, entre Atlantique et Méditerranée."),
    ("chefchaouen", "Chefchaouen", "Maroc", "Ville bleue au pied du Rif."),
]

# Hébergement : titre, tarif par nuit, chambres, personnes par chambre, accessible PMR
# Transport (aller-retour) et activité : titre, tarif par personne, places, accessible PMR
OFFRES = {
    "lisbonne": {
        "hebergement": [("Pension Graça", 620, 6, 2, False), ("Hôtel Avenida", 1450, 10, 4, True),
                        ("Hôtel Alfama", 900, 8, 3, True)],
        "transport": [("Vol Casablanca–Lisbonne", 1950, 40, True),
                      ("Vol Casablanca–Lisbonne avec escale", 1600, 30, True)],
        "activite": [("Visite guidée de Belém et de ses monuments", 350, 20, True),
                     ("Atelier de peinture sur azulejos", 280, 4, True),
                     ("Dîner-spectacle de fado", 480, 25, False)],
    },
    "marrakech": {
        "hebergement": [("Riad Zitoun", 550, 1, 3, False), ("Hôtel Ménara", 780, 15, 4, True),
                        ("Riad des Orangers", 1200, 5, 2, False)],
        "transport": [("Train Casablanca–Marrakech", 240, 60, True), ("Autocar Casablanca–Marrakech", 180, 45, False)],
        "activite": [("Visite guidée de la médina", 200, 15, False), ("Atelier de cuisine marocaine", 380, 10, True),
                     ("Excursion dans la vallée de l'Ourika", 320, 16, False)],
    },
    "fes": {
        "hebergement": [("Dar Attarine", 420, 6, 2, False), ("Hôtel Bab Boujloud", 650, 12, 5, True),
                        ("Riad des Andalous", 980, 5, 4, False)],
        "transport": [("Train Casablanca–Fès", 260, 60, True), ("Autocar Casablanca–Fès", 170, 45, False)],
        "activite": [("Circuit des artisans de la médina", 220, 12, False), ("Atelier de poterie", 250, 10, True),
                     ("Tour panoramique de Fès en minibus", 180, 14, True)],
    },
    "agadir": {
        "hebergement": [("Hôtel Front de Mer", 900, 20, 4, True), ("Résidence Souss", 520, 15, 5, True),
                        ("Resort Taghazout", 1600, 12, 4, True)],
        "transport": [("Vol Casablanca–Agadir", 850, 40, True), ("Autocar Casablanca–Agadir", 260, 45, False)],
        "activite": [("Initiation au surf à Taghazout", 300, 12, False), ("Sortie en bateau dans la baie", 280, 20, True)],
    },
    "tanger": {
        "hebergement": [("Pension du Détroit", 380, 8, 2, False), ("Hôtel Malabata", 820, 18, 4, True),
                        ("Dar Kasbah", 1100, 5, 2, False)],
        "transport": [("Train à grande vitesse Casablanca–Tanger", 380, 60, True), ("Autocar Casablanca–Tanger", 200, 45, False)],
        "activite": [("Visite de la kasbah", 180, 15, False), ("Excursion au cap Spartel", 230, 16, True)],
    },
    "chefchaouen": {
        "hebergement": [("Dar Zarqa", 400, 6, 3, False), ("Hôtel Rif Bleu", 580, 10, 5, True),
                        ("Riad Ras El Ma", 850, 4, 2, False)],
        "transport": [("Autocar Casablanca–Chefchaouen", 210, 45, False), ("Minibus adapté Fès–Chefchaouen", 190, 12, True)],
        "activite": [("Balade photo dans la médina bleue", 150, 12, False), ("Atelier de tissage traditionnel", 170, 10, True)],
    },
}

# nom, ville de départ, centres d'intérêt, rythme, mobilité réduite, groupe, budget habituel
VOYAGEURS = [
    ("Anas", "Casablanca", ["architecture", "gastronomie"], "modere", False, "2 adultes", 9000),
    ("Hind", "Casablanca", ["plage", "détente"], "calme", False, "2 adultes", 5000),
    ("Famille Bennani", "Casablanca", ["artisanat", "histoire"], "calme", True, "famille avec grand-parent", 6000),
    ("Salma", "Rabat", ["art", "histoire"], "modere", False, "4 adultes", 16000),
    ("Youssef", "Casablanca", ["randonnée", "nature"], "soutenu", False, "1 adulte", 4000),
    ("Imane", "Tanger", ["gastronomie", "marchés"], "modere", False, "2 adultes", 7000),
    ("Karim", "Casablanca", ["surf", "sport"], "soutenu", False, "3 adultes", 8000),
    ("Nadia", "Fès", ["architecture", "photographie"], "calme", False, "2 adultes", 6500),
    ("Omar", "Rabat", ["histoire", "musées"], "modere", True, "2 adultes", 7500),
    ("Leila", "Casablanca", ["famille", "plage"], "calme", False, "2 adultes et 2 enfants", 12000),
]

# id, voyageur, destination, titre, départ (jours à partir d'aujourd'hui), nuits, voyageurs, budget
VOYAGES = [
    (1, 1, "lisbonne", "Lisbonne — 4 jours", 44, 3, 2, 9000),
    (2, 2, "agadir", "Agadir — 3 nuits", 3, 3, 2, 5000),
    (3, 3, "fes", "Fès et Chefchaouen en famille", 30, 4, 5, 6000),
    (4, 4, "lisbonne", "Lisbonne entre amis", 43, 4, 4, 16000),
    (5, 5, "marrakech", "Marrakech et l'Ourika", 20, 3, 1, 4000),
    (6, 6, "fes", "Fès gourmande", -25, 2, 2, 7000),
    (7, 7, "agadir", "Surf à Taghazout", 15, 4, 3, 8000),
    (8, 8, "chefchaouen", "Chefchaouen en photos", 12, 2, 2, 6500),
    (9, 9, "tanger", "Tanger et le détroit", 5, 2, 2, 7500),
    (10, 10, "agadir", "Vacances en famille à Agadir", -10, 5, 4, 12000),
    (11, 1, "marrakech", "Week-end à Marrakech", 25, 2, 2, 5000),
]

# voyage, titre de l'offre, décalage par rapport au début du voyage, nuits, statut
# (les réservations annulées le sont à la date du seed : les frais suivent la règle normale)
RESERVATIONS = [
    (4, "Hôtel Avenida", 0, 4, "confirmee"),                              # RSV-3001
    (4, "Vol Casablanca–Lisbonne avec escale", 0, 4, "confirmee"),        # RSV-3002
    (4, "Atelier de peinture sur azulejos", 2, 0, "confirmee"),           # RSV-3003 : atelier complet ce jour-là
    (5, "Riad Zitoun", 0, 3, "confirmee"),                                # RSV-3004 : seule chambre du riad
    (5, "Train Casablanca–Marrakech", 0, 3, "confirmee"),                 # RSV-3005
    (5, "Excursion dans la vallée de l'Ourika", 1, 0, "confirmee"),       # RSV-3006
    (6, "Riad des Andalous", 0, 2, "confirmee"),                          # RSV-3007 : voyage passé
    (6, "Atelier de poterie", 1, 0, "confirmee"),                         # RSV-3008
    (7, "Résidence Souss", 0, 4, "confirmee"),                            # RSV-3009
    (7, "Initiation au surf à Taghazout", 1, 0, "confirmee"),             # RSV-3010
    (7, "Vol Casablanca–Agadir", 0, 4, "annulee"),                        # RSV-3011 : sans frais
    (2, "Hôtel Front de Mer", 0, 3, "confirmee"),                         # RSV-3012 : scénario 2 (Hind)
    (8, "Dar Zarqa", 0, 2, "confirmee"),                                  # RSV-3013
    (8, "Balade photo dans la médina bleue", 1, 0, "confirmee"),          # RSV-3014
    (9, "Hôtel Malabata", 0, 2, "confirmee"),                             # RSV-3015
    (9, "Excursion au cap Spartel", 1, 0, "annulee"),                     # RSV-3016 : frais de 20 %
    (11, "Visite guidée de la médina", 1, 0, "confirmee"),                # RSV-3017 : annulation gratuite (Anas)
    (11, "Train Casablanca–Marrakech", 0, 2, "confirmee"),                # RSV-3018
    (10, "Hôtel Front de Mer", 0, 5, "confirmee"),                        # RSV-3019 : voyage passé
    (10, "Sortie en bateau dans la baie", 2, 0, "confirmee"),             # RSV-3020
]


def _vider(db: Session) -> None:
    for modele in (EtapeItineraire, ItineraireVoyage, Reservation, Voyage, Preference, Voyageur, Offre, Destination):
        db.execute(delete(modele))


def _offres() -> list[Offre]:
    offres = []
    for destination, par_type in OFFRES.items():
        for type_offre, lignes in par_type.items():
            for ligne in lignes:
                titre, tarif, capacite, *reste = ligne
                offres.append(Offre(
                    reference=f"OFF-{1001 + len(offres)}", type_offre=type_offre, destination_id=destination,
                    titre=titre, tarif_mad=tarif, capacite=capacite, accessible_pmr=reste[-1],
                    unite="nuit" if type_offre == "hebergement" else "personne",
                    personnes_max=reste[0] if type_offre == "hebergement" else None, actif=True))
    return offres


def remplir(db: Session, aujourd_hui: Optional[date] = None) -> dict:
    aujourd_hui = aujourd_hui or date.today()
    _vider(db)
    db.add_all(Destination(id=i, nom=n, pays=p, description=d) for i, n, p, d in DESTINATIONS)
    offres = _offres()
    db.add_all(offres)
    for i, (nom, ville, interets, rythme, pmr, groupe, budget) in enumerate(VOYAGEURS, start=1):
        db.add(Voyageur(id=i, utilisateur_id=i, nom=nom, ville_depart=ville))
        db.add(Preference(voyageur_id=i, centres_interet=interets, rythme=rythme, mobilite_reduite=pmr,
                          composition_groupe=groupe, budget_max_mad=budget))

    voyages = {}
    for id_, voyageur, destination, titre, depart, nuits, nb, budget in VOYAGES:
        debut = aujourd_hui + timedelta(days=depart)
        voyages[id_] = Voyage(id=id_, voyageur_id=voyageur, destination_id=destination, titre=titre,
                              date_debut=debut, date_fin=debut + timedelta(days=nuits),
                              nb_voyageurs=nb, budget_mad=budget)
    db.add_all(voyages.values())

    par_titre = {offre.titre: offre for offre in offres}
    for numero, (id_voyage, titre, decalage, nuits, statut) in enumerate(RESERVATIONS, start=3001):
        voyage, offre = voyages[id_voyage], par_titre[titre]
        debut = voyage.date_debut + timedelta(days=decalage)
        fin = debut + timedelta(days=nuits)
        montant = montant_offre(offre.type_offre, offre.tarif_mad, debut, fin, voyage.nb_voyageurs)
        annulee = statut == "annulee"
        frais = calculer_frais_annulation(montant, debut, aujourd_hui)["frais_annulation_mad"] if annulee else 0
        db.add(Reservation(
            reference=f"RSV-{numero}", voyageur_id=voyage.voyageur_id, voyage_id=voyage.id,
            offre_reference=offre.reference, date_debut=debut, date_fin=fin, nb_voyageurs=voyage.nb_voyageurs,
            montant_mad=montant, frais_annulation_mad=frais, statut=statut,
            annulee_le=datetime.combine(aujourd_hui, time(9)) if annulee else None))
    db.commit()
    return {"destinations": len(DESTINATIONS), "offres": len(offres), "voyageurs": len(VOYAGEURS),
            "voyages": len(VOYAGES), "reservations": len(RESERVATIONS)}


if __name__ == "__main__":
    creer_tables()
    with SessionLocal() as session:
        for nom, nombre in remplir(session).items():
            print(f"{nom:13} {nombre}")
