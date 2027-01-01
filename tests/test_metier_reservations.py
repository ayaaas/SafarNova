"""Tests des règles métier, sur une base en mémoire (safarnova.db n'est pas touchée)."""
from datetime import date, timedelta

import pytest
from sqlalchemy import create_engine, func, select
from sqlalchemy.orm import Session

import db.models_agent  # noqa: F401  → enregistre les tables
import db.models_auth  # noqa: F401
from db.database import Base
from db.models_voyage import Destination, Offre, Reservation, Voyageur
from db.seed_voyage import remplir
from metier import ErreurMetier
from metier.budget import calculer_budget_voyage, calculer_frais_annulation, proposer_ajustements
from metier.disponibilites import capacite_restante, rechercher_offres
from metier.reservations import annuler_reservation, creer_reservation, modifier_reservation

JOUR = date(2027, 1, 5)
ANAS, HIND, YOUSSEF, CONSEILLER = 1, 2, 5, 11
DEBUT, FIN = JOUR + timedelta(days=44), JOUR + timedelta(days=47)      # → voyage 1 d'Anas
HOTEL, VOL, BELEM, AZULEJOS = "OFF-1003", "OFF-1004", "OFF-1006", "OFF-1007"


@pytest.fixture
def base():
    moteur = create_engine("sqlite://")
    Base.metadata.create_all(moteur)
    with Session(moteur, autoflush=False) as session:
        remplir(session, JOUR)
        yield session


def code_erreur(fonction, *args, **kwargs):
    with pytest.raises(ErreurMetier) as erreur:
        fonction(*args, aujourd_hui=JOUR, **kwargs)
    return erreur.value.code


# --- Jeu de démonstration ---

def test_volumes_du_seed(base):
    volumes = [base.scalar(select(func.count()).select_from(m)) for m in (Voyageur, Destination, Offre, Reservation)]
    assert volumes == [10, 6, 45, 20]


def test_seed_relancable_et_sans_surreservation(base):
    remplir(base, JOUR)
    assert base.scalar(select(func.count()).select_from(Reservation)) == 20
    for r in base.scalars(select(Reservation).where(Reservation.statut == "confirmee")):
        libre = capacite_restante(base, r.offre, r.date_debut, r.date_fin, ignorer_reservation=r.reference)
        assert libre >= (1 if r.offre.type_offre == "hebergement" else r.nb_voyageurs)
        assert r.offre.personnes_max is None or r.nb_voyageurs <= r.offre.personnes_max


# --- Budget et annulation ---

def test_scenario_1_budget_lisbonne(base):
    budget = calculer_budget_voyage(base, [HOTEL, VOL, BELEM], DEBUT, FIN, 2, 9000)
    assert (budget["total_mad"], budget["cout_par_personne_mad"], budget["ecart_mad"]) == (7300, 3650, 1700)
    assert budget["dans_le_budget"]


@pytest.mark.parametrize("jours, taux", [(30, 0), (8, 0), (7, 20), (3, 20), (0, 20), (-1, 100)])
def test_taux_annulation(jours, taux):
    assert calculer_frais_annulation(2700, JOUR + timedelta(days=jours), JOUR)["taux_pourcent"] == taux


def test_ajustements_budget_atteignable(base):
    resultat = proposer_ajustements(base, [HOTEL, VOL, BELEM], DEBUT, FIN, 2, 6500, JOUR)
    economies = [r["economie_mad"] for r in resultat["remplacements"]]
    assert economies == sorted(economies, reverse=True) and economies[0] == 840
    assert resultat["budget_atteignable"]
    assert resultat["combinaison_moins_chere"]["total_mad"] == 620 * 3 + 1600 * 2 + 280 * 2


def test_ajustements_budget_impossible(base):
    resultat = proposer_ajustements(base, [HOTEL, VOL, BELEM], DEBUT, FIN, 2, 5000, JOUR)
    assert not resultat["budget_atteignable"] and resultat["ecart_minimal_mad"] == 620


# --- Disponibilités ---

def test_recherche_triee_et_prix_max(base):
    offres = rechercher_offres(base, "hebergement", "lisbonne", DEBUT, FIN, 2, 1000, JOUR)
    assert [o["tarif_mad"] for o in offres] == [620, 900] and all(o["disponible"] for o in offres)


def test_chambre_liberee_le_jour_du_depart(base):
    riad = base.get(Offre, "OFF-1009")                                    # → une chambre, occupée de J+20 à J+23
    depart = JOUR + timedelta(days=23)
    assert capacite_restante(base, riad, depart - timedelta(days=1), depart) == 0
    assert capacite_restante(base, riad, depart, depart + timedelta(days=1)) == 1


@pytest.mark.parametrize("arguments, code", [
    (("hebergement", "paris", DEBUT, FIN, 2), "DESTINATION_INCONNUE"),
    (("hebergement", "lisbonne", FIN, DEBUT, 2), "DATES_INVALIDES"),
    (("hebergement", "lisbonne", DEBUT, DEBUT, 2), "DATES_INVALIDES"),
    (("transport", "lisbonne", JOUR - timedelta(days=1), FIN, 2), "DATES_INVALIDES"),
    (("croisiere", "lisbonne", DEBUT, FIN, 2), "PARAMETRE_INVALIDE"),
    (("hebergement", "lisbonne", DEBUT, FIN, 0), "PARAMETRE_INVALIDE"),
])
def test_recherche_invalide(base, arguments, code):
    assert code_erreur(rechercher_offres, base, *arguments) == code


# --- Réservations ---

def test_scenario_1_reservations(base):
    creees = [creer_reservation(base, ANAS, HOTEL, DEBUT, FIN, 2, JOUR),
              creer_reservation(base, ANAS, VOL, DEBUT, FIN, 2, JOUR),
              creer_reservation(base, ANAS, BELEM, DEBUT, DEBUT, 2, JOUR)]
    assert [r["reference_reservation"] for r in creees] == ["RSV-3021", "RSV-3022", "RSV-3023"]
    assert sum(r["montant_mad"] for r in creees) == 7300
    assert base.get(Reservation, "RSV-3021").voyage_id == 1


def test_budget_du_voyage_depasse(base):
    creer_reservation(base, ANAS, "OFF-1002", DEBUT, FIN, 2, JOUR)        # → 4 350 MAD
    creer_reservation(base, ANAS, VOL, DEBUT, FIN, 2, JOUR)               # → 3 900 MAD
    assert code_erreur(creer_reservation, base, ANAS, "OFF-1008", DEBUT, DEBUT, 2) == "BUDGET_INSUFFISANT"


def test_offre_complete(base):
    jour_complet = JOUR + timedelta(days=45)                              # → 4 places prises par RSV-3003
    assert code_erreur(creer_reservation, base, ANAS, AZULEJOS, jour_complet, jour_complet, 2) == "OFFRE_COMPLETE"


def test_activite_sur_plusieurs_jours_refusee(base):
    assert code_erreur(creer_reservation, base, ANAS, BELEM, DEBUT, FIN, 2) == "DATES_INVALIDES"


def test_scenario_2_annulation_tardive(base):
    resultat = annuler_reservation(base, HIND, "RSV-3012", JOUR)
    assert resultat == {"reference_reservation": "RSV-3012", "statut": "annulee",
                        "montant_mad": 2700, "frais_annulation_mad": 540}
    assert code_erreur(annuler_reservation, base, HIND, "RSV-3012") == "RESERVATION_DEJA_ANNULEE"


def test_annulations_du_seed(base):
    assert base.get(Reservation, "RSV-3011").frais_annulation_mad == 0
    assert base.get(Reservation, "RSV-3016").frais_annulation_mad == 92          # → 20 % de 2 × 230 MAD


def test_annulation_gratuite(base):
    assert annuler_reservation(base, ANAS, "RSV-3017", JOUR)["frais_annulation_mad"] == 0


def test_annulation_libere_la_place(base):
    riad = base.get(Offre, "OFF-1009")
    debut, fin = JOUR + timedelta(days=20), JOUR + timedelta(days=23)
    annuler_reservation(base, YOUSSEF, "RSV-3004", JOUR)
    assert capacite_restante(base, riad, debut, fin) == 1


def test_modification(base):
    resultat = modifier_reservation(base, HIND, "RSV-3012", date_fin=JOUR + timedelta(days=5), aujourd_hui=JOUR)
    assert resultat["montant_mad"] == 1800


def test_acces_et_references(base):
    assert code_erreur(annuler_reservation, base, ANAS, "RSV-3012") == "ACCES_REFUSE"
    assert code_erreur(annuler_reservation, base, CONSEILLER, "RSV-3012") == "ACCES_REFUSE"
    assert code_erreur(annuler_reservation, base, ANAS, "RSV-9999") == "RESERVATION_INTROUVABLE"
