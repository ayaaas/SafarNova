"""Tests du serveur MCP avec un vrai client MCP en HTTP, sur une base en mémoire."""
import asyncio
import json
import socket
import threading
import time
from datetime import date, timedelta

import httpx
import pytest
import uvicorn
from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

import db.models_agent  # noqa: F401  → enregistre les tables
import db.models_auth  # noqa: F401
from db.database import Base
from db.seed_voyage import remplir
from mcp_server import server

ANAS, HIND = 1, 2


def dans(jours: int) -> str:
    return (date.today() + timedelta(days=jours)).isoformat()


@pytest.fixture(scope="module")
def url():
    """Démarre le serveur une seule fois, sur un port libre."""
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
    serveur = uvicorn.Server(uvicorn.Config(server.mcp.streamable_http_app(), host="127.0.0.1", port=port,
                                            log_level="warning"))
    fil = threading.Thread(target=serveur.run, daemon=True)
    fil.start()
    limite = time.time() + 15
    while not serveur.started:
        assert fil.is_alive() and time.time() < limite, "Le serveur MCP ne démarre pas"
        time.sleep(0.05)
    yield f"http://127.0.0.1:{port}/mcp"
    serveur.should_exit = True
    fil.join(timeout=5)


@pytest.fixture(autouse=True)
def base(monkeypatch):
    moteur = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(moteur)
    fabrique = sessionmaker(bind=moteur, autoflush=False)
    with fabrique() as session:
        remplir(session)
    monkeypatch.setattr(server, "SessionLocal", fabrique)


def avec_client(url, utilisateur, action):
    async def lancer():
        entetes = {"X-Utilisateur-Id": str(utilisateur)} if utilisateur else {}
        async with httpx.AsyncClient(headers=entetes, trust_env=False) as http:       # → ignore un éventuel proxy
            async with streamable_http_client(url, http_client=http) as (lecture, ecriture, _):
                async with ClientSession(lecture, ecriture) as session:
                    await session.initialize()
                    return await action(session)
    return asyncio.run(lancer())


def appeler(url, utilisateur, outil, **parametres):
    resultat = avec_client(url, utilisateur, lambda s: s.call_tool(outil, parametres))
    assert not resultat.isError, resultat.content
    return json.loads(resultat.content[0].text)                          # → le texte JSON que lit le modèle


def code(reponse):
    assert reponse["ok"] is False and reponse["erreur"]["message"]
    return reponse["erreur"]["code"]


def test_trois_outils_sans_identite_dans_les_parametres(url):
    outils = {o.name: o.inputSchema["properties"] for o in avec_client(url, ANAS, lambda s: s.list_tools()).tools}
    assert set(outils) == {"rechercher_offres", "consulter_voyages", "gerer_reservation"}
    assert not any("utilisateur" in nom or nom == "ctx" for champs in outils.values() for nom in champs)
    assert outils["gerer_reservation"]["operation"]["enum"] == ["creer", "modifier", "annuler"]


def test_recherche(url):
    reponse = appeler(url, ANAS, "rechercher_offres", type_offre="hebergement", destination="lisbonne",
                      date_debut=dans(44), date_fin=dans(47), nb_voyageurs=2, prix_max=1000)
    assert reponse["ok"] and [o["reference"] for o in reponse["offres"]] == ["OFF-1001", "OFF-1003"]


@pytest.mark.parametrize("modification, attendu", [
    ({"destination": "paris"}, "DESTINATION_INCONNUE"),
    ({"type_offre": "croisiere"}, "PARAMETRE_INVALIDE"),
    ({"date_fin": dans(40)}, "DATES_INVALIDES"),
    ({"date_debut": "demain"}, "DATES_INVALIDES"),
    ({"date_debut": ""}, "PARAMETRE_INVALIDE"),
])
def test_recherche_invalide(url, modification, attendu):
    demande = {"type_offre": "hebergement", "destination": "lisbonne", "date_debut": dans(44),
               "date_fin": dans(47), "nb_voyageurs": 2, **modification}
    assert code(appeler(url, ANAS, "rechercher_offres", **demande)) == attendu


def test_consultation_limitee_au_voyageur(url):
    reservations = appeler(url, HIND, "consulter_voyages", rubrique="reservations")["reservations"]
    assert [r["reference"] for r in reservations] == ["RSV-3012"]
    assert code(appeler(url, ANAS, "consulter_voyages", rubrique="reservations", voyage_id=2)) == "ACCES_REFUSE"
    assert code(appeler(url, ANAS, "consulter_voyages", rubrique="itineraires", voyage_id=2)) == "ACCES_REFUSE"
    assert appeler(url, ANAS, "consulter_voyages", rubrique="preferences")["preferences"]["rythme"] == "modere"


def test_consultation_par_periode(url):
    reponse = appeler(url, ANAS, "consulter_voyages", rubrique="itineraires", date_debut=dans(40), date_fin=dans(50))
    assert [v["id"] for v in reponse["voyages"]] == [1]


def test_identite_obligatoire(url):
    assert code(appeler(url, None, "consulter_voyages", rubrique="reservations")) == "ACCES_REFUSE"
    assert code(appeler(url, 11, "consulter_voyages", rubrique="reservations")) == "ACCES_REFUSE"      # → conseiller


def test_reservation_creee_puis_annulee(url):
    creee = appeler(url, ANAS, "gerer_reservation", operation="creer", reference_offre="OFF-1003",
                    date_debut=dans(44), date_fin=dans(47), nb_voyageurs=2)
    assert creee == {"ok": True, "reference_reservation": "RSV-3021", "statut": "confirmee",
                     "montant_mad": 2700, "frais_annulation_mad": 0}
    annulee = appeler(url, ANAS, "gerer_reservation", operation="annuler", reference_reservation="RSV-3021")
    assert annulee["statut"] == "annulee"


def test_scenario_2_annulation_tardive(url):
    annuler = {"operation": "annuler", "reference_reservation": "RSV-3012"}
    assert code(appeler(url, ANAS, "gerer_reservation", **annuler)) == "ACCES_REFUSE"
    assert appeler(url, HIND, "gerer_reservation", **annuler)["frais_annulation_mad"] == 540
    assert code(appeler(url, HIND, "gerer_reservation", **annuler)) == "RESERVATION_DEJA_ANNULEE"


@pytest.mark.parametrize("demande, attendu", [
    ({"operation": "creer", "reference_offre": "OFF-1003"}, "PARAMETRE_INVALIDE"),
    ({"operation": "creer", "reference_offre": "OFF-1007", "date_debut": dans(45), "date_fin": dans(45),
      "nb_voyageurs": 2}, "OFFRE_COMPLETE"),
    ({"operation": "modifier", "reference_reservation": "RSV-3017"}, "PARAMETRE_INVALIDE"),
    ({"operation": "annuler", "reference_reservation": "RSV-9999"}, "RESERVATION_INTROUVABLE"),
    ({"operation": "supprimer"}, "PARAMETRE_INVALIDE"),
])
def test_reservation_invalide(url, demande, attendu):
    assert code(appeler(url, ANAS, "gerer_reservation", **demande)) == attendu


def test_panne_sans_detail_technique(url, monkeypatch):
    def panne(*_):
        raise RuntimeError("secret technique")
    monkeypatch.setattr(server.voyages, "lire_preferences", panne)
    reponse = appeler(url, ANAS, "consulter_voyages", rubrique="preferences")
    assert code(reponse) == "ERREUR_INTERNE" and "secret" not in str(reponse)
