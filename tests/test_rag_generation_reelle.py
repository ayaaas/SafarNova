"""Tests avec le vrai modèle de langage (clé du .env) et le vrai modèle d'embeddings.

Lents et soumis aux limites de débit : ignorés par défaut. Pour les lancer sous PowerShell :
    $env:RAG_TESTS_LENTS = "1"; python -m pytest tests/test_rag_generation_reelle.py -v
"""
import json                                                                   # → lecture du catalogue
import os                                                                     # → variable d'activation
import pytest                                                                 # → fixtures et saut conditionnel
from rag import config, indexation, itineraire, reponses                      # → modules testés
from shared.schemas import DemandeItineraire

pytestmark = pytest.mark.skipif(os.getenv("RAG_TESTS_LENTS") != "1", reason="tests lents : RAG_TESTS_LENTS=1")


@pytest.fixture(scope="module")
def index(tmp_path_factory):
    ancien_dossier = config.CHROMA_DIR
    config.CHROMA_DIR = tmp_path_factory.mktemp("chroma_reel")
    for doc in json.loads(config.CATALOGUE.read_text(encoding="utf-8")):
        indexation.indexer_fichier(config.CORPUS_DIR / doc["fichier"], doc)
    yield
    config.CHROMA_DIR = ancien_dossier


def test_question_sans_reponse_dans_le_corpus(index):
    r = reponses.repondre_question("Quel temps fera-t-il à Lisbonne dans trois mois ?")
    assert not r.information_trouvee and r.sources == [] and "météo" in r.reponse


def test_artisanat_fes_source(index):
    r = reponses.repondre_question("Que visiter à Fès en deux jours quand on aime l'artisanat ?")
    assert r.information_trouvee and any(s.document_id == "guide-fes" for s in r.sources)


def test_conditions_annulation_hebergement(index):
    r = reponses.expliquer_conditions("Quelles sont les conditions d'annulation d'un hébergement ?")
    assert r.information_trouvee and "20" in r.reponse
    assert {s.document_id for s in r.sources} <= {"conditions-reservation-v2", "faq-agence"}


def test_itineraire_lisbonne_entierement_source_puis_modifie(index):
    demande = DemandeItineraire(destination="lisbonne", nb_jours=3, centres_interet=["architecture", "restaurants"],
                                composition_groupe="2 adultes")
    resultat = itineraire.generer_itineraire(demande)
    etapes = [e for j in resultat.jours for e in j.etapes]
    assert len(resultat.jours) == 3                                           # → jours oubliés complétés si besoin
    assert all(e.passage_id.startswith("guide-lisbonne-") and e.source.page for e in etapes)
    modifie = itineraire.modifier_itineraire(resultat, "Ajoute une journée plus calme")
    assert len(modifie.jours) == len(resultat.jours) + 1
