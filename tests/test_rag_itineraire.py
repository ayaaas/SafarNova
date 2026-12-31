"""Tests des itinéraires avec un index temporaire (embeddings factices) et un modèle factice.

Le modèle factice renvoie volontairement des numéros inventés, répétés ou en trop :
le validateur doit les retirer et ne garder que des étapes sourcées.
Lancer : python -m pytest tests/test_rag_itineraire.py
"""
import json                                                                   # → lecture du catalogue
import pytest                                                                 # → fixtures
from rag import config, indexation, itineraire, llm                           # → modules testés
from rag.contexte import niveau_pmr                                           # → niveau d'accessibilité d'un passage
from rag.prompts import EtapeModele, JourModele, PlanModele                   # → sortie attendue du modèle
from rag.recherche import obtenir_passages                                    # → relit le passage d'une étape
from shared.schemas import DemandeItineraire


@pytest.fixture(scope="module")
def index(tmp_path_factory):
    ancien_dossier, ancien_modele = config.CHROMA_DIR, config.EMBEDDING_MODEL
    config.CHROMA_DIR, config.EMBEDDING_MODEL = tmp_path_factory.mktemp("chroma"), "fake"
    for doc in json.loads(config.CATALOGUE.read_text(encoding="utf-8")):
        indexation.indexer_fichier(config.CORPUS_DIR / doc["fichier"], doc)
    yield
    config.CHROMA_DIR, config.EMBEDDING_MODEL = ancien_dossier, ancien_modele


def plan(*jours):
    """plan([1, 2], [3]) → PlanModele de deux jours."""
    return PlanModele(jours=[JourModele(jour=n, etapes=[EtapeModele(numero=x, activite="Visite") for x in numeros])
                             for n, numeros in enumerate(jours, start=1)])


def modele_factice(monkeypatch, resultat):
    appels = []
    def faux(messages, schema):
        appels.append("\n".join(m.content for m in messages))
        return resultat
    monkeypatch.setattr(llm, "generer_structure", faux)
    return appels


LISBONNE = DemandeItineraire(destination="lisbonne", nb_jours=2, centres_interet=["architecture", "restaurants"],
                             rythme="modere", composition_groupe="2 adultes")


def test_etapes_toutes_sourcees_et_numeros_invalides_retires(index, monkeypatch):
    candidats = itineraire.candidats(LISBONNE)
    modele_factice(monkeypatch, plan([1, 1, 99], [2, 3, 4, 5]))              # → doublon, numéro inventé, 4 étapes > 3
    resultat = itineraire.generer_itineraire(LISBONNE)
    ids = {p.id for p in candidats}
    etapes = [e for j in resultat.jours for e in j.etapes]
    assert [len(j.etapes) for j in resultat.jours] == [1, 3]                  # → 2 retirées le 1er jour, 1 le 2e
    assert all(e.passage_id in ids and e.source.document_id == "guide-lisbonne" for e in etapes)
    assert any("3 étape(s)" in a for a in resultat.avertissements)


def test_duree_et_prix_viennent_du_guide(index, monkeypatch):
    candidats = itineraire.candidats(LISBONNE)
    modele_factice(monkeypatch, plan([1]))
    etape = itineraire.generer_itineraire(LISBONNE).jours[0].etapes[0]
    assert etape.passage_id == candidats[0].id and etape.duree in candidats[0].texte
    assert etape.cout_estime_mad is None or f"{etape.cout_estime_mad:.0f} MAD" in candidats[0].texte


def test_mobilite_reduite_sans_lieu_difficile(index, monkeypatch):
    demande = LISBONNE.model_copy(update={"mobilite_reduite": True, "rythme": "soutenu"})
    candidats = itineraire.candidats(demande)
    assert candidats and all(niveau_pmr(p) in ("bonne", "partielle") for p in candidats)
    modele_factice(monkeypatch, plan(list(range(1, 5)), list(range(5, 9))))
    resultat = itineraire.generer_itineraire(demande)
    assert all(e.passage_id in {p.id for p in candidats} for j in resultat.jours for e in j.etapes)


def test_jours_en_trop_retires(index, monkeypatch):
    modele_factice(monkeypatch, plan([1], [2], [3]))
    assert len(itineraire.generer_itineraire(LISBONNE).jours) == 2            # → nb_jours demandé : 2


def test_jours_oublies_par_le_modele_completes(index, monkeypatch):
    demande = LISBONNE.model_copy(update={"nb_jours": 3})
    candidats = {p.id for p in itineraire.candidats(demande)}
    modele_factice(monkeypatch, plan([1, 2, 3]))                              # → le modèle ne remplit que le jour 1
    resultat = itineraire.generer_itineraire(demande)
    ids = [e.passage_id for j in resultat.jours for e in j.etapes]
    assert len(resultat.jours) == 3 and all(len(j.etapes) <= 3 for j in resultat.jours)
    assert set(ids) <= candidats and len(ids) == len(set(ids))               # → lieux récupérés, jamais répétés
    assert any("complétés automatiquement" in a for a in resultat.avertissements)


def test_destination_inconnue_sans_appel_au_modele(index, monkeypatch):
    appels = modele_factice(monkeypatch, plan([1]))
    resultat = itineraire.generer_itineraire(DemandeItineraire(destination="paris", nb_jours=2))
    assert resultat.jours == [] and resultat.avertissements and appels == []


def test_modification_ajoute_une_journee(index, monkeypatch):
    modele_factice(monkeypatch, plan([1, 2], [3]))
    depart = itineraire.generer_itineraire(LISBONNE)
    appels = modele_factice(monkeypatch, plan([1, 2], [3], [4, 5]))          # → garde l'existant et ajoute un jour
    resultat = itineraire.modifier_itineraire(depart, "Ajoute une journée plus calme")
    assert len(resultat.jours) == 3 and "Jour 1 :" in appels[0]                # → le plan actuel est montré au modèle
    assert [e.passage_id for e in resultat.jours[0].etapes] == [e.passage_id for e in depart.jours[0].etapes]


def test_modification_mobilite_retire_les_lieux_difficiles(index, monkeypatch):
    depart = itineraire.construire_itineraire(plan([1, 2, 3]), itineraire.candidats(LISBONNE), "lisbonne", 4)
    modele_factice(monkeypatch, plan([1, 2, 3, 4]))
    resultat = itineraire.modifier_itineraire(depart, "Allège le programme : mon père marche difficilement")
    etapes = [e for j in resultat.jours for e in j.etapes]
    assert etapes and all(niveau_pmr(obtenir_passages([e.passage_id])[0]) != "difficile" for e in etapes)
