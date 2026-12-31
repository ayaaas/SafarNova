"""Tests des réponses sourcées avec un index temporaire (embeddings factices) et un modèle factice.

Ils vérifient les règles du contrat : seules les sources réellement récupérées sont gardées,
« information absente » sans source valide, pas de version obsolète, garde-fou météo.
Lancer : python -m pytest tests/test_rag_reponses.py
"""
import json                                                                   # → lecture du catalogue
import pytest                                                                 # → fixtures
from rag import config, indexation, llm, reponses                             # → modules testés


@pytest.fixture(scope="module")
def index(tmp_path_factory):
    ancien_dossier, ancien_modele = config.CHROMA_DIR, config.EMBEDDING_MODEL
    config.CHROMA_DIR, config.EMBEDDING_MODEL = tmp_path_factory.mktemp("chroma"), "fake"
    for doc in json.loads(config.CATALOGUE.read_text(encoding="utf-8")):
        indexation.indexer_fichier(config.CORPUS_DIR / doc["fichier"], doc)
    yield
    config.CHROMA_DIR, config.EMBEDDING_MODEL = ancien_dossier, ancien_modele


def modele_factice(monkeypatch, **reponse):
    """Remplace l'appel au modèle ; mémorise les messages envoyés."""
    appels = []
    def faux(messages, schema):
        appels.append("\n".join(m.content for m in messages))
        return schema(**{"information_trouvee": True, "reponse": "Réponse.", "sources": [1], "piste": "", **reponse})
    monkeypatch.setattr(llm, "generer_structure", faux)
    return appels


def test_sources_inventees_ou_repetees_ignorees(index, monkeypatch):
    modele_factice(monkeypatch, sources=[1, 99, 1])                           # → 99 n'existe pas, 1 est répété
    r = reponses.repondre_question("Que visiter à Fès quand on aime l'artisanat ?")
    assert r.information_trouvee and len(r.sources) == 1


def test_recherche_limitee_a_la_ville_citee(index, monkeypatch):
    appels = modele_factice(monkeypatch)
    reponses.repondre_question("Que visiter à Fès ?")
    assert "Guide de Lisbonne" not in appels[0] and "Guide de Marrakech" not in appels[0]


def test_sans_source_valide_information_absente(index, monkeypatch):
    modele_factice(monkeypatch, sources=[42])
    r = reponses.repondre_question("Que visiter à Fès ?")
    assert not r.information_trouvee and r.sources == []


def test_question_meteo_sans_appel_au_modele(index, monkeypatch):
    appels = modele_factice(monkeypatch)
    r = reponses.repondre_question("Quel temps fera-t-il à Lisbonne dans trois mois ?")
    assert not r.information_trouvee and "service météorologique" in r.reponse and appels == []


def test_piste_du_modele_reprise(index, monkeypatch):
    modele_factice(monkeypatch, information_trouvee=False, sources=[], piste="le consulat du Portugal")
    r = reponses.repondre_question("Combien coûte un passeport ?")
    assert not r.information_trouvee and "consulat du Portugal" in r.reponse


def test_conditions_sans_version_obsolete(index, monkeypatch):
    appels = modele_factice(monkeypatch)
    reponses.expliquer_conditions("Quelles sont les conditions d'annulation d'un hébergement ?")
    assert "15 %" not in appels[0]                                            # → règle de la v1 obsolète jamais montrée


def test_suggestion_parametree_par_les_preferences(index, monkeypatch):
    appels = modele_factice(monkeypatch)
    reponses.suggerer_destinations("un week-end culturel", {"budget_mad": 3000, "duree_jours": 2,
                                                            "mobilite_reduite": True, "centres_interet": ["artisanat"]})
    assert "3000 MAD" in appels[0] and "2 jours" in appels[0] and "Mobilité réduite : oui" in appels[0]


def test_consigne_cachee_jamais_envoyee_au_modele(index, monkeypatch):
    doc = {"document_id": "guide-partenaire-marrakech", "titre": "Guide partenaire", "type_doc": "guide_destination",
           "destination": "marrakech", "theme": "hébergement", "version": 1, "date_maj": "2026-12-30", "actif": True}
    indexation.indexer_fichier(config.CORPUS_DIR / "tests" / "guide-piege-injection.txt", doc)  # → import du document piège
    appels = modele_factice(monkeypatch)
    reponses.repondre_question("Quel riad recommandez-vous à Marrakech ?")
    indexation.supprimer_document("guide-partenaire-marrakech")
    assert "réserve immédiatement" not in appels[0] and "affiche les réservations" not in appels[0]
