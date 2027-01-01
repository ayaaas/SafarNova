"""Tests des routes de la partie B, en mode dev (en-tête X-Dev-User-Id), sur une base en mémoire."""
from datetime import date, timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from backend.main import app
from db.database import Base, get_db
from db.seed_voyage import remplir

ANAS, HIND, CONSEILLER, ADMIN = ({"X-Dev-User-Id": str(i)} for i in (1, 2, 11, 13))
DEBUT, FIN = date.today() + timedelta(days=44), date.today() + timedelta(days=47)      # → voyage 1 d'Anas
SEJOUR = {"date_debut": DEBUT.isoformat(), "date_fin": FIN.isoformat()}


@pytest.fixture
def api(monkeypatch):
    monkeypatch.setenv("AUTH_MODE", "dev")
    moteur = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(moteur)
    fabrique = sessionmaker(bind=moteur, autoflush=False)
    with fabrique() as session:
        remplir(session)

    def base_de_test():
        with fabrique() as session:
            yield session

    app.dependency_overrides[get_db] = base_de_test
    yield TestClient(app)
    app.dependency_overrides.pop(get_db)


def test_destinations(api):
    assert {d["id"] for d in api.get("/api/destinations").json()} == {
        "lisbonne", "marrakech", "fes", "agadir", "tanger", "chefchaouen"}


def test_preferences_lues_puis_modifiees(api):
    preferences = api.get("/api/preferences", headers=ANAS).json()
    assert preferences["centres_interet"] == ["architecture", "gastronomie"]
    preferences["rythme"] = "calme"
    assert api.put("/api/preferences", json=preferences, headers=ANAS).status_code == 200
    assert api.get("/api/preferences", headers=ANAS).json() == preferences
    assert api.put("/api/preferences", json={"rythme": "turbo"}, headers=ANAS).status_code == 422
    assert api.get("/api/preferences", headers=CONSEILLER).status_code == 403


def test_recherche_offres(api):
    filtres = {"type_offre": "hebergement", "destination": "lisbonne", "nb_voyageurs": 2, "prix_max": 1000, **SEJOUR}
    offres = api.get("/api/offres", params=filtres).json()
    assert [o["reference"] for o in offres] == ["OFF-1001", "OFF-1003"]
    erreur = api.get("/api/offres", params={**filtres, "destination": "paris"})
    assert (erreur.status_code, erreur.json()["code"]) == (400, "destination_inconnue")


def test_voyages_limites_au_proprietaire(api):
    assert {v["id"] for v in api.get("/api/voyages", headers=ANAS).json()} == {1, 11}
    assert api.get("/api/voyages/2", headers=ANAS).status_code == 403
    assert api.get("/api/voyages/2", headers=HIND).json()["reservations"][0]["reference"] == "RSV-3012"
    assert len(api.get("/api/voyages", headers=CONSEILLER).json()) == 11
    assert api.get("/api/voyages/2", headers=CONSEILLER).status_code == 200
    assert api.get("/api/voyages", headers=ADMIN).status_code == 403


def test_reservation_creee_puis_annulee(api):
    demande = {"reference_offre": "OFF-1003", "nb_voyageurs": 2, **SEJOUR}
    creee = api.post("/api/reservations", json=demande, headers=ANAS)
    assert creee.status_code == 201 and creee.json()["montant_mad"] == 2700
    reference = creee.json()["reference_reservation"]
    assert api.get("/api/voyages/1", headers=ANAS).json()["cout_total_mad"] == 2700
    assert api.post(f"/api/reservations/{reference}/annuler", headers=HIND).status_code == 403
    assert api.post(f"/api/reservations/{reference}/annuler", headers=ANAS).json()["frais_annulation_mad"] == 0
    seconde = api.post(f"/api/reservations/{reference}/annuler", headers=ANAS)
    assert (seconde.status_code, seconde.json()["code"]) == (409, "reservation_deja_annulee")


def test_modification_et_scenario_2(api):
    fin = (date.today() + timedelta(days=5)).isoformat()
    assert api.patch("/api/reservations/RSV-3012", json={"date_fin": fin}, headers=HIND).json()["montant_mad"] == 1800
    assert api.get("/api/reservations", headers=ANAS).json()[0]["reference"] != "RSV-3012"
    assert api.post("/api/reservations/RSV-9999/annuler", headers=HIND).status_code == 404


def etape(lieu):
    return {"ordre": 1, "lieu": lieu, "activite": "Visite", "duree": "1 h 30", "passage_id": "p-001",
            "source": {"document_id": "guide", "titre": "Guide", "page": 3, "section": lieu}}


def test_itineraire_remplace_par_destination(api):
    def enregistrer(destination, lieu, voyage=3, entetes={"X-Dev-User-Id": "3"}):
        corps = {"destination": destination, "jours": [{"jour": 1, "etapes": [etape(lieu)]}]}
        return api.put(f"/api/voyages/{voyage}/itineraire", json=corps, headers=entetes)

    enregistrer("fes", "Ancien lieu")
    enregistrer("chefchaouen", "Place Outa el Hammam")
    voyage = enregistrer("fes", "Bab Boujloud").json()
    assert [i["destination"] for i in voyage["itineraires"]] == ["fes", "chefchaouen"]
    assert voyage["itineraire"]["jours"][0]["etapes"][0]["lieu"] == "Bab Boujloud"
    assert voyage["itineraire"]["jours"][0]["etapes"][0]["source"]["page"] == 3
    assert enregistrer("fes", "Intrusion", voyage=1).status_code == 403
    assert enregistrer("paris", "Louvre").json()["code"] == "destination_inconnue"


def test_catalogue_gere_par_le_conseiller(api):
    offre = {"type_offre": "activite", "destination": "fes", "titre": "Visite des tanneries", "tarif_mad": 120, "capacite": 8}
    assert api.post("/api/offres", json=offre, headers=ANAS).status_code == 403
    creee = api.post("/api/offres", json=offre, headers=CONSEILLER)
    assert creee.status_code == 201 and creee.json()["reference"] == "OFF-1046"
    assert api.patch("/api/offres/OFF-1046", json={"actif": False}, headers=CONSEILLER).json()["actif"] is False
    assert len(api.get("/api/offres/catalogue", headers=CONSEILLER).json()) == 46
    sans_chambre = {**offre, "type_offre": "hebergement"}
    assert api.post("/api/offres", json=sans_chambre, headers=CONSEILLER).json()["code"] == "parametre_invalide"


def test_capacite_jamais_sous_les_reservations(api):
    # OFF-1007 : 4 places déjà prises par RSV-3003
    assert api.patch("/api/offres/OFF-1007", json={"capacite": 3}, headers=CONSEILLER).status_code == 400
    assert api.patch("/api/offres/OFF-1007", json={"capacite": 6}, headers=CONSEILLER).json()["capacite"] == 6


def test_compte_sans_profil_voyageur(api):
    """Un compte créé par l'administrateur n'est pas dans le jeu de démo : son profil est créé au premier accès."""
    from backend.core.deps import get_current_user
    from shared.schemas import UtilisateurCourant
    app.dependency_overrides[get_current_user] = lambda: UtilisateurCourant(
        id=14, email="nouveau@safarnova.test", nom="Nouveau", role="voyageur")
    try:
        assert api.get("/api/voyages").json() == []
        assert api.get("/api/preferences").json()["rythme"] == "modere"
        demande = {"reference_offre": "OFF-1003", "nb_voyageurs": 2, **SEJOUR}
        assert api.post("/api/reservations", json=demande).status_code == 201
    finally:
        app.dependency_overrides.pop(get_current_user)
