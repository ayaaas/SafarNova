"""Tests de l'indexation et des filtres de recherche, avec un modèle d'embeddings factice et un index temporaire.

Ils vérifient la mécanique (filtres, exclusion des versions obsolètes, sources), pas la pertinence :
celle-ci est testée avec le vrai modèle dans test_rag_pertinence.py.
Lancer : python -m pytest tests/test_rag_recherche.py
"""
import json                                                                   # → lecture du catalogue
import pytest                                                                 # → fixtures
from rag import config, indexation, recherche                                 # → modules testés


@pytest.fixture(scope="module")
def index(tmp_path_factory):
    """Index temporaire contenant tout le corpus, construit une fois pour ce fichier de tests."""
    ancien_dossier, ancien_modele = config.CHROMA_DIR, config.EMBEDDING_MODEL
    config.CHROMA_DIR = tmp_path_factory.mktemp("chroma")                     # → ne touche pas à rag/chroma_db
    config.EMBEDDING_MODEL = "fake"                                           # → pas de téléchargement de modèle
    for doc in json.loads(config.CATALOGUE.read_text(encoding="utf-8")):
        indexation.indexer_fichier(config.CORPUS_DIR / doc["fichier"], doc)
    yield
    config.CHROMA_DIR, config.EMBEDDING_MODEL = ancien_dossier, ancien_modele


def test_version_obsolete_jamais_renvoyee(index):
    passages = recherche.rechercher("frais d'annulation", {"type_doc": "conditions"}, k=50)
    assert passages and all(p.source.document_id != "conditions-reservation-v1" for p in passages)


def test_filtre_destination(index):
    passages = recherche.rechercher("artisanat", {"destination": "fes"}, k=20)
    assert passages and all("fes" in p.destination or p.destination == "toutes" for p in passages)


def test_filtre_accessibilite(index):
    passages = recherche.rechercher("quartier", {"destination": "lisbonne", "pmr_min": "bonne",
                                                 "type_doc": "guide_destination"}, k=20)
    assert passages and all(p.id in {"guide-lisbonne-baixa", "guide-lisbonne-belem", "guide-lisbonne-parque-das-nacoes"}
                            or "Accessibilité PMR : bonne" in p.texte for p in passages)


def test_source_avec_page_pour_un_pdf(index):
    passage = recherche.rechercher("tour", {"document_id": "guide-lisbonne"}, k=30)
    belem = next(p for p in passage if p.id == "guide-lisbonne-torre-de-belem")
    assert belem.source.page == 4 and belem.source.section == "Lieu : Torre de Belém"


def test_destination_inconnue(index):
    assert recherche.rechercher("plage", {"destination": "paris"}) == []


def test_desactiver_puis_reactiver_un_document(index):
    indexation.changer_statut("guide-tanger", False)
    assert all(p.source.document_id != "guide-tanger"
               for p in recherche.rechercher("médina", {"destination": "tanger"}, k=20))
    indexation.changer_statut("guide-tanger", True)
    assert any(p.source.document_id == "guide-tanger"
               for p in recherche.rechercher("médina", {"destination": "tanger"}, k=20))
