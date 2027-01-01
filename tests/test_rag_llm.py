"""Tests des nouvelles tentatives après une erreur 429 (modèle factice, sans réseau). Lancer : python -m pytest tests/test_rag_llm.py"""
import pytest                                                                 # → vérification des exceptions
from rag import llm                                                           # → module testé


class ModeleFactice:
    """Imite get_llm() : échoue d'abord avec les erreurs données, puis renvoie « résultat »."""
    def __init__(self, erreurs):
        self.erreurs, self.appels = list(erreurs), 0

    def with_structured_output(self, schema):
        return self

    def invoke(self, messages):
        self.appels += 1
        if self.erreurs:
            raise self.erreurs.pop(0)
        return "résultat"


@pytest.fixture(autouse=True)
def sans_attente(monkeypatch):
    monkeypatch.setattr(llm.time, "sleep", lambda s: None)                    # → les tests n'attendent pas vraiment


def test_reessaie_apres_une_limite_de_debit(monkeypatch):
    modele = ModeleFactice([RuntimeError("Error response 429: Rate limit exceeded")] * 2)
    monkeypatch.setattr(llm, "get_llm", lambda: modele)
    assert llm.generer_structure([], object) == "résultat" and modele.appels == 3


def test_abandonne_apres_cinq_tentatives(monkeypatch):
    modele = ModeleFactice([RuntimeError("429")] * 6)
    monkeypatch.setattr(llm, "get_llm", lambda: modele)
    with pytest.raises(RuntimeError):
        llm.generer_structure([], object)
    assert modele.appels == 5                                                 # → 1 essai + 4 nouvelles tentatives


def test_autre_erreur_une_seule_nouvelle_tentative(monkeypatch):
    modele = ModeleFactice([ValueError("schéma invalide")] * 3)
    monkeypatch.setattr(llm, "get_llm", lambda: modele)
    with pytest.raises(ValueError):
        llm.generer_structure([], object)
    assert modele.appels == 2
