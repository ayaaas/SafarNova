"""Interface du module RAG appelée par l'agent et par l'API (contrat : plan, section 3.3).

Ce fichier contient pour l'instant la partie recherche et indexation. Les fonctions qui utilisent
le modèle de langage (repondre_question, suggerer_destinations, expliquer_conditions,
generer_itineraire, modifier_itineraire) sont ajoutées dans le bloc suivant.
"""
from pathlib import Path                                                      # → chemin du fichier à indexer
from rag import indexation, indexer, recherche                                # → modules internes du RAG
from shared.schemas import Passage                                            # → type de retour du contrat


def rechercher_documents(question: str, filtres: dict | None = None, k: int = 5) -> list[Passage]:
    """Passages les plus pertinents, versions obsolètes exclues. Voir recherche.rechercher pour les filtres."""
    return recherche.rechercher(question, filtres, k)


def indexer_document(chemin: str, metadonnees: dict) -> int:
    """Indexe (ou réindexe) un seul document ; `metadonnees` suit le format d'une entrée du catalogue."""
    return indexation.indexer_fichier(Path(chemin), metadonnees)


def reindexer_tout() -> int:
    """Reconstruit tout l'index à partir du catalogue et de la table des documents."""
    return indexer.reindexer_tout()
