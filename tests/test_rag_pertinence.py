"""Tests de pertinence avec le vrai modèle d'embeddings (téléchargé au premier lancement).

Ils sont lents, donc ignorés par défaut. Pour les lancer sous PowerShell :
    $env:RAG_TESTS_LENTS = "1"; python -m pytest tests/test_rag_pertinence.py -v
"""
import json                                                                   # → lecture du catalogue
import os                                                                     # → variable d'activation des tests lents
import pytest                                                                 # → fixtures et saut conditionnel
from rag import config, indexation, recherche                                 # → modules testés

pytestmark = pytest.mark.skipif(os.getenv("RAG_TESTS_LENTS") != "1", reason="tests lents : RAG_TESTS_LENTS=1")


@pytest.fixture(scope="module")
def index(tmp_path_factory):
    ancien_dossier = config.CHROMA_DIR
    config.CHROMA_DIR = tmp_path_factory.mktemp("chroma_reel")                # → index temporaire, vrai modèle du .env
    for doc in json.loads(config.CATALOGUE.read_text(encoding="utf-8")):
        indexation.indexer_fichier(config.CORPUS_DIR / doc["fichier"], doc)
    yield
    config.CHROMA_DIR = ancien_dossier


def test_artisanat_a_fes_renvoie_le_guide_de_fes(index):
    passages = recherche.rechercher("Que visiter à Fès en deux jours quand on aime l'artisanat ?", k=3)
    assert passages[0].source.document_id == "guide-fes"                     # → pas le guide d'une autre ville


def test_conditions_annulation_hebergement(index):
    passages = recherche.rechercher("Quelles sont les conditions d'annulation d'un hébergement ?", k=5)
    ids = [p.id for p in passages]
    assert "conditions-reservation-v2-annulation-d-un-hebergement" in ids
    assert all(p.source.document_id != "conditions-reservation-v1" for p in passages)


def test_quartiers_lisbonne_mobilite_reduite(index):
    passages = recherche.rechercher("Quels quartiers de Lisbonne conviennent à une personne à mobilité réduite ?", k=5)
    assert any(p.id in {"guide-accessibilite-lisbonne-quartiers-adaptes", "guide-lisbonne-baixa",
                        "guide-lisbonne-belem", "guide-lisbonne-parque-das-nacoes"} for p in passages)
