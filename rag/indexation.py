"""Indexation des fragments dans ChromaDB (base vectorielle persistante)."""
from pathlib import Path                                                      # → chemins de fichiers
import chromadb                                                               # → base vectorielle
from rag import config                                                        # → lu à chaque appel : les tests peuvent le remplacer
from rag.chargement import charger                                            # → texte nettoyé, page par page
from rag.decoupage import decouper                                            # → fragments + métadonnées

_embeddings: dict = {}                                                        # → modèle chargé une seule fois par nom
_clients: dict = {}                                                           # → un client Chroma par dossier


def obtenir_embeddings():
    """Modèle d'embeddings local (sentence-transformers), ou modèle factice si EMBEDDING_MODEL=fake."""
    nom = config.EMBEDDING_MODEL
    if nom not in _embeddings:
        if nom == "fake":
            from langchain_core.embeddings import DeterministicFakeEmbedding  # → vecteurs reproductibles, sans téléchargement
            _embeddings[nom] = DeterministicFakeEmbedding(size=384)
        else:
            from langchain_huggingface import HuggingFaceEmbeddings           # → modèle téléchargé au premier appel
            _embeddings[nom] = HuggingFaceEmbeddings(model_name=nom, encode_kwargs={"normalize_embeddings": True})
    return _embeddings[nom]


def obtenir_collection():
    """Collection Chroma du corpus ; la distance cosinus donne des scores entre 0 et 1."""
    dossier = str(config.CHROMA_DIR)
    if dossier not in _clients:
        _clients[dossier] = chromadb.PersistentClient(path=dossier)          # → les données restent sur disque après redémarrage
    return _clients[dossier].get_or_create_collection(config.COLLECTION, metadata={"hnsw:space": "cosine"})


def indexer_fichier(chemin: str | Path, doc: dict) -> int:
    """(Ré)indexe un document : supprime ses anciens fragments puis ajoute les nouveaux. Renvoie leur nombre."""
    fragments = decouper(charger(chemin), doc)                                # → chargement, nettoyage, découpage
    collection = obtenir_collection()
    supprimer_document(doc["document_id"])                                    # → évite les doublons lors d'une réindexation
    if not fragments:
        return 0
    vecteurs = obtenir_embeddings().embed_documents([f.texte_vectorise for f in fragments])  # → un vecteur par fragment
    collection.upsert(
        ids=[f.id for f in fragments],                                        # → passage_id stable
        documents=[f.texte for f in fragments],                               # → texte complet renvoyé à la recherche
        embeddings=vecteurs,
        metadatas=[f.metadonnees for f in fragments],
    )
    return len(fragments)


def supprimer_document(document_id: str) -> None:
    """Retire tous les fragments d'un document de l'index."""
    obtenir_collection().delete(where={"document_id": document_id})


def changer_statut(document_id: str, actif: bool) -> int:
    """Active ou désactive un document sans le réindexer (ex. version marquée obsolète). Renvoie le nombre de fragments."""
    collection = obtenir_collection()
    existants = collection.get(where={"document_id": document_id}, include=["metadatas"])
    if not existants["ids"]:
        return 0
    collection.update(ids=existants["ids"], metadatas=[{**m, "actif": actif} for m in existants["metadatas"]])
    return len(existants["ids"])


def vider_index() -> None:
    """Supprime toute la collection (utilisé avant une réindexation complète)."""
    obtenir_collection()                                                      # → crée le client et la collection si besoin
    _clients[str(config.CHROMA_DIR)].delete_collection(config.COLLECTION)
