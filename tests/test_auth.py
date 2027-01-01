"""Tests de l'authentification JWT, des rôles, de la gestion des comptes et du format des erreurs.

Base SQLite temporaire (la vraie safarnova.db n'est pas modifiée) et bcrypt allégé pour aller vite.
Lancer : python -m pytest tests/test_auth.py
"""
import bcrypt                                                                 # → coût réduit pendant les tests
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient                                     # → appelle l'API sans lancer uvicorn
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from backend.core.erreurs import ErreurMetier, installer_gestion_erreurs
from backend.main import app
from db import models_auth, models_documents                                  # noqa: F401 → enregistre les tables
from db.database import Base, get_db
from db.seed_auth import creer_comptes

GENSALT = bcrypt.gensalt


@pytest.fixture
def client(tmp_path, monkeypatch):
    """API branchée sur une base temporaire contenant les 13 comptes de démo, en AUTH_MODE=jwt."""
    monkeypatch.setattr(bcrypt, "gensalt", lambda: GENSALT(rounds=4))         # → hachage rapide (tests seulement)
    moteur = create_engine(f"sqlite:///{(tmp_path / 'test.db').as_posix()}", connect_args={"check_same_thread": False})
    Sessions = sessionmaker(bind=moteur, autoflush=False)
    Base.metadata.create_all(moteur)
    with Sessions() as session:
        creer_comptes(session)

    def session_de_test():
        with Sessions() as session:
            yield session

    app.dependency_overrides[get_db] = session_de_test                        # → toutes les routes utilisent la base temporaire
    monkeypatch.setenv("AUTH_MODE", "jwt")
    monkeypatch.setenv("JWT_SECRET", "secret-de-test-assez-long-pour-hs256-0123456789")
    yield TestClient(app)
    app.dependency_overrides.clear()


def connecter(client, email, mot_de_passe="Demo1234!"):
    reponse = client.post("/api/auth/login", json={"email": email, "mot_de_passe": mot_de_passe})
    assert reponse.status_code == 200, reponse.text
    return {"Authorization": f"Bearer {reponse.json()['access_token']}"}


def test_connexion_puis_profil(client):
    reponse = client.post("/api/auth/login", json={"email": "Anas@safarnova.test", "mot_de_passe": "Demo1234!"})
    assert reponse.status_code == 200
    corps = reponse.json()
    assert corps["utilisateur"] == {"id": 1, "email": "anas@safarnova.test", "nom": "Anas El Idrissi", "role": "voyageur"}
    profil = client.get("/api/auth/moi", headers={"Authorization": f"Bearer {corps['access_token']}"})
    assert profil.json()["id"] == 1


def test_mauvais_mot_de_passe_et_email_inconnu_meme_message(client):
    faux_mdp = client.post("/api/auth/login", json={"email": "anas@safarnova.test", "mot_de_passe": "faux"})
    inconnu = client.post("/api/auth/login", json={"email": "personne@safarnova.test", "mot_de_passe": "faux"})
    assert faux_mdp.status_code == inconnu.status_code == 401
    assert faux_mdp.json() == inconnu.json() == {"detail": "Email ou mot de passe incorrect", "code": "non_authentifie"}


def test_mode_jwt_identite_uniquement_depuis_le_jeton(client):
    assert client.get("/api/auth/moi").status_code == 401                     # → aucun jeton
    assert client.get("/api/auth/moi", headers={"X-Dev-User-Id": "13"}).status_code == 401  # → en-tête de dev ignoré
    assert client.get("/api/auth/moi", headers={"Authorization": "Bearer abc.def.ghi"}).status_code == 401


def test_jeton_expire_refuse(client, monkeypatch):
    monkeypatch.setenv("JWT_EXPIRATION_MINUTES", "-1")                        # → jeton déjà expiré à sa création
    entetes = connecter(client, "hind@safarnova.test")
    reponse = client.get("/api/auth/moi", headers=entetes)
    assert reponse.status_code == 401 and "expirée" in reponse.json()["detail"]


def test_routes_admin_refusees_aux_autres_roles(client):
    for email in ("anas@safarnova.test", "conseiller1@safarnova.test"):
        reponse = client.get("/api/admin/utilisateurs", headers=connecter(client, email))
        assert reponse.status_code == 403 and reponse.json()["code"] == "acces_refuse"
    comptes = client.get("/api/admin/utilisateurs", headers=connecter(client, "admin@safarnova.test")).json()
    assert len(comptes) == 13 and {c["role"] for c in comptes} == {"voyageur", "conseiller", "admin"}


def test_admin_cree_un_compte_qui_peut_se_connecter(client):
    admin = connecter(client, "admin@safarnova.test")
    nouveau = {"email": "salma@safarnova.test", "nom": "Salma", "role": "voyageur", "mot_de_passe": "Secret123"}
    assert client.post("/api/admin/utilisateurs", json=nouveau, headers=admin).status_code == 201
    assert client.post("/api/admin/utilisateurs", json=nouveau, headers=admin).json()["code"] == "conflit"
    assert connecter(client, "salma@safarnova.test", "Secret123")


def test_compte_desactive_ne_peut_plus_rien_faire(client):
    jeton_hind = connecter(client, "hind@safarnova.test")
    admin = connecter(client, "admin@safarnova.test")
    assert client.patch("/api/admin/utilisateurs/2", json={"actif": False}, headers=admin).json()["actif"] is False
    assert client.post("/api/auth/login", json={"email": "hind@safarnova.test", "mot_de_passe": "Demo1234!"}).status_code == 403
    assert client.get("/api/auth/moi", headers=jeton_hind).status_code == 401  # → l'ancien jeton ne suffit plus


def test_admin_ne_peut_pas_se_desactiver(client):
    admin = connecter(client, "admin@safarnova.test")
    reponse = client.patch("/api/admin/utilisateurs/13", json={"actif": False}, headers=admin)
    assert reponse.status_code == 400


def test_erreur_de_validation_au_format_commun(client):
    reponse = client.post("/api/auth/login", json={"email": "anas@safarnova.test"})
    corps = reponse.json()
    assert reponse.status_code == 422 and corps["code"] == "donnees_invalides"
    assert corps["erreurs"][0]["champ"] == "mot_de_passe"


def test_route_inconnue_au_format_commun(client):
    assert client.get("/api/inexistant").json() == {"detail": "Ressource introuvable", "code": "introuvable"}


def test_mode_dev_conserve_pour_le_travail_en_parallele(client, monkeypatch):
    monkeypatch.setenv("AUTH_MODE", "dev")
    assert client.get("/api/auth/moi", headers={"X-Dev-User-Id": "13"}).json()["role"] == "admin"
    assert client.get("/api/auth/moi", headers=connecter(client, "anas@safarnova.test")).json()["id"] == 1


def test_erreur_metier_et_erreur_inattendue():
    application = FastAPI()
    installer_gestion_erreurs(application)

    @application.get("/offre")
    def offre_complete():
        raise ErreurMetier("offre_complete", "L'offre OFF-1003 est complète à ces dates", 409)

    @application.get("/panne")
    def panne():
        raise RuntimeError("détail technique secret")

    client = TestClient(application, raise_server_exceptions=False)
    assert client.get("/offre").json() == {"detail": "L'offre OFF-1003 est complète à ces dates", "code": "offre_complete"}
    panne = client.get("/panne")
    assert panne.status_code == 500 and "secret" not in panne.text            # → aucune trace technique envoyée
