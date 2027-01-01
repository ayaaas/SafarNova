"""Tests de l'inscription d'un voyageur (base temporaire, client de test_auth.py)."""
from datetime import date

import pytest
from sqlalchemy import select

from backend.main import app
from backend.routers.inscription import age
from db.database import get_db
from db.models_auth import Utilisateur
from db.models_profil import InfosPersonnelles
from db.models_voyage import Voyageur
from tests.test_auth import client, connecter  # noqa: F401 → fixture partagée

SALMA = {"nom": " Salma Idrissi ", "email": "Salma@exemple.ma", "telephone": "+212 6 12 34 56 78",
         "genre": "femme", "date_naissance": "1999-05-20", "mot_de_passe": "Secret123"}


def inscrire(client, **changements):  # noqa: F811
    return client.post("/api/auth/inscription", json={**SALMA, **changements})


def test_inscription_connecte_et_enregistre_le_profil(client):  # noqa: F811
    reponse = inscrire(client)
    assert reponse.status_code == 201, reponse.text
    corps = reponse.json()
    assert corps["utilisateur"]["nom"] == "Salma Idrissi" and corps["utilisateur"]["email"] == "salma@exemple.ma"
    entetes = {"Authorization": f"Bearer {corps['access_token']}"}
    assert client.get("/api/auth/moi", headers=entetes).json()["role"] == "voyageur"
    assert client.get("/api/voyages", headers=entetes).json() == []
    assert connecter(client, "salma@exemple.ma", "Secret123")
    db = next(app.dependency_overrides[get_db]())
    compte = db.scalar(select(Utilisateur).where(Utilisateur.email == "salma@exemple.ma"))
    assert compte.mot_de_passe_hash != "Secret123"
    assert db.scalar(select(Voyageur).where(Voyageur.utilisateur_id == compte.id)).telephone == SALMA["telephone"]
    infos = db.get(InfosPersonnelles, compte.id)
    assert infos.genre == "femme" and infos.date_naissance == date(1999, 5, 20)


def test_email_deja_utilise(client):  # noqa: F811
    reponse = inscrire(client, email="ANAS@safarnova.test")
    assert reponse.status_code == 409 and reponse.json()["code"] == "conflit"


def test_impossible_de_choisir_son_role(client):  # noqa: F811
    assert inscrire(client, role="admin").json()["utilisateur"]["role"] == "voyageur"


@pytest.mark.parametrize("champ, valeur", [
    ("nom", " a "), ("email", "salma"), ("telephone", "1234"), ("telephone", "06 appelle-moi"), ("genre", "autre"),
    ("date_naissance", "hier"), ("mot_de_passe", "court"), ("mot_de_passe", "é" * 40)])
def test_champs_invalides(client, champ, valeur):  # noqa: F811
    reponse = inscrire(client, **{champ: valeur})
    assert reponse.status_code == 422 and reponse.json()["erreurs"][0]["champ"] == champ


def test_age_minimum(client):  # noqa: F811
    assert age(date(2000, 3, 2), date(2018, 3, 1)) == 17 and age(date(2000, 3, 2), date(2018, 3, 2)) == 18
    assert "18 ans" in inscrire(client, date_naissance=f"{date.today().year - 10}-01-01").json()["detail"]
    assert inscrire(client, date_naissance="2999-01-01").status_code == 400
