"""Tests de l'API des documents : import, statut obsolète et réindexation, avec un index temporaire.

Embeddings factices, base SQLite et dossiers temporaires : ni rag/chroma_db ni safarnova.db ne sont modifiés.
Lancer : python -m pytest tests/test_documents.py
"""
import bcrypt
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from backend.main import app
from db import models_auth, models_documents                                  # noqa: F401 → enregistre les tables
from db.database import Base, get_db
from db.seed_auth import creer_comptes
from rag import config, indexer, recherche

GENSALT = bcrypt.gensalt
GUIDE = """# Guide de Tanger — nouveautés

## Lieu : Café Hafa
- Destination : tanger
- Quartier : Marshan
- Thème : café, panorama
- Accessibilité PMR : partielle
- Prix indicatif : 15 MAD

Description : terrasses en gradins face au détroit de Gibraltar, ouvertes depuis 1921.

## Lieu : Grottes d'Hercule
- Destination : tanger
- Quartier : Cap Spartel
- Thème : nature, panorama
- Accessibilité PMR : difficile
- Prix indicatif : 30 MAD

Description : grotte marine dont l'ouverture rappelle la carte de l'Afrique.
""".encode("utf-8")


@pytest.fixture
def client(tmp_path, monkeypatch):
    """API admin sur une base, un index Chroma et un dossier d'imports temporaires."""
    monkeypatch.setattr(bcrypt, "gensalt", lambda: GENSALT(rounds=4))
    moteur = create_engine(f"sqlite:///{(tmp_path / 'test.db').as_posix()}", connect_args={"check_same_thread": False})
    Sessions = sessionmaker(bind=moteur, autoflush=False)
    Base.metadata.create_all(moteur)
    with Sessions() as session:
        creer_comptes(session)

    def session_de_test():
        with Sessions() as session:
            yield session

    app.dependency_overrides[get_db] = session_de_test
    monkeypatch.setattr(indexer, "SessionLocal", Sessions)                    # → la réindexation complète utilise aussi la base temporaire
    monkeypatch.setattr(config, "CHROMA_DIR", tmp_path / "chroma")
    monkeypatch.setattr(config, "IMPORTS_DIR", tmp_path / "imports")
    monkeypatch.setattr(config, "EMBEDDING_MODEL", "fake")
    monkeypatch.setenv("AUTH_MODE", "jwt")
    monkeypatch.setenv("JWT_SECRET", "secret-de-test-assez-long-pour-hs256-0123456789")
    client = TestClient(app)
    jeton = client.post("/api/auth/login", json={"email": "admin@safarnova.test", "mot_de_passe": "Demo1234!"}).json()
    client.headers["Authorization"] = f"Bearer {jeton['access_token']}"       # → toutes les requêtes en tant qu'admin
    yield client
    app.dependency_overrides.clear()


def importer(client, nom="tanger-nouveautes.md", contenu=GUIDE, **champs):
    formulaire = {"titre": "Guide de Tanger — nouveautés", "type_doc": "guide_destination",
                  "destination": "tanger", "theme": "panorama", **champs}
    return client.post("/api/documents", data=formulaire, files={"fichier": (nom, contenu, "text/markdown")})


def test_import_indexe_tout_de_suite_et_devient_cherchable(client):
    reponse = importer(client)
    assert reponse.status_code == 201, reponse.text
    document = reponse.json()
    assert document["document_id"] == "guide-de-tanger-nouveautes" and document["nb_fragments"] >= 2
    assert document["fichier"].endswith("guide-de-tanger-nouveautes.md")      # → nom sûr, jamais celui du client
    assert [d["document_id"] for d in client.get("/api/documents").json()] == ["guide-de-tanger-nouveautes"]
    passages = recherche.rechercher("Café Hafa", {"destination": "tanger"}, k=10)
    assert "guide-de-tanger-nouveautes-cafe-hafa" in {p.id for p in passages}


def test_document_obsolete_exclu_puis_reactive(client):
    importer(client)
    ids = lambda: {p.source.document_id for p in recherche.rechercher("panorama", {"destination": "tanger"}, k=20)}
    assert client.patch("/api/documents/guide-de-tanger-nouveautes", json={"actif": False}).json()["actif"] is False
    assert "guide-de-tanger-nouveautes" not in ids()                          # → version obsolète jamais renvoyée
    client.patch("/api/documents/guide-de-tanger-nouveautes", json={"actif": True})
    assert "guide-de-tanger-nouveautes" in ids()


def test_nouvelle_version_rend_l_ancienne_obsolete(client):
    importer(client)
    reponse = importer(client, titre="Guide de Tanger — nouveautés v2", version="2",
                       remplace="guide-de-tanger-nouveautes")
    assert reponse.status_code == 201
    statuts = {d["document_id"]: d["actif"] for d in client.get("/api/documents").json()}
    assert statuts == {"guide-de-tanger-nouveautes": False, "guide-de-tanger-nouveautes-v2": True}
    sources = {p.source.document_id for p in recherche.rechercher("Café Hafa", {"destination": "tanger"}, k=20)}
    assert sources == {"guide-de-tanger-nouveautes-v2"}


def test_imports_refuses_avec_un_message_clair(client):
    assert importer(client, nom="virus.exe").status_code == 400
    assert importer(client, destination="paris").status_code == 400
    assert importer(client, contenu=b"").status_code == 400
    assert importer(client).status_code == 201
    doublon = importer(client)
    assert doublon.status_code == 409 and doublon.json()["code"] == "conflit"
    assert importer(client, titre="Autre", remplace="inconnu").status_code == 404


def test_reservé_a_l_admin(client):
    jeton = client.post("/api/auth/login", json={"email": "anas@safarnova.test", "mot_de_passe": "Demo1234!"}).json()
    entetes = {"Authorization": f"Bearer {jeton['access_token']}"}
    assert client.get("/api/documents", headers=entetes).status_code == 403
    assert client.post("/api/documents/reindexer", headers=entetes).status_code == 403


def test_reindexation_complete_garde_les_imports(client):
    importer(client)
    resultat = client.post("/api/documents/reindexer").json()
    assert resultat["nb_documents"] == 17 and resultat["nb_fragments"] > 190  # → 16 du catalogue + 1 import
    documents = {d["document_id"]: d for d in client.get("/api/documents").json()}
    assert documents["guide-de-tanger-nouveautes"]["nb_fragments"] >= 2
    assert documents["conditions-reservation-v1"]["actif"] is False           # → statut du catalogue conservé
