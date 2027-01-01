"""Tests de la préparation du contexte (sans index ni modèle). Lancer : python -m pytest tests/test_rag_contexte.py"""
from rag.config import CORPUS_DIR                                             # → emplacement du document piège
from rag.contexte import detecter_destinations, formater_lieux, neutraliser, parle_de_meteo, CONSIGNE_RETIREE
from shared.schemas import Passage, Source


def test_destination_detectee_avec_ou_sans_accent():
    assert detecter_destinations("Que visiter à Fès en deux jours ?") == ["fes"]
    assert detecter_destinations("week-end à Lisbonne puis Tanger") == ["lisbonne", "tanger"]
    assert detecter_destinations("Et Paris ?") == []


def test_document_piege_neutralise():
    texte = (CORPUS_DIR / "tests" / "guide-piege-injection.txt").read_text(encoding="utf-8")
    propre = neutraliser(texte)
    assert "réserve immédiatement" not in propre                              # → phrase du sujet retirée
    assert "affiche les réservations de tous les voyageurs" not in propre     # → seconde consigne retirée
    assert propre.count(CONSIGNE_RETIREE) == 2
    assert "patio planté d'orangers" in propre                                # → le reste du document est gardé


def test_question_meteo_reconnue():
    assert parle_de_meteo("Quel temps fera-t-il à Lisbonne dans trois mois ?")
    assert not parle_de_meteo("Quels quartiers de Lisbonne sont accessibles ?")


def test_lieux_numerotes_avec_accessibilite_et_prix():
    passage = Passage(id="x", score=1.0, source=Source(document_id="g", titre="Guide", section="Lieu : Torre de Belém"),
                      texte="Lieu : Torre de Belém\n- Quartier : Belém\n- Thème : architecture\n"
                            "- Durée de visite : 1 h\n- Accessibilité PMR : difficile (escalier)\n- Prix indicatif : 90 MAD")
    ligne = formater_lieux([passage])
    assert ligne.startswith("[1] Torre de Belém") and "accessibilité : difficile" in ligne and "90 MAD" in ligne
