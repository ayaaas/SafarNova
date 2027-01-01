"""Réindexation complète du corpus : python -m rag.indexer (depuis la racine du dépôt).

1. Les documents de corpus/catalogue.json sont enregistrés dans la table « documents » s'ils n'y sont pas.
   Pour un document déjà présent, le statut actif/inactif choisi par l'administrateur est conservé.
2. L'index Chroma est vidé, puis chaque document de la table est réindexé (actifs et inactifs :
   les inactifs restent dans l'index mais sont exclus par la recherche).
"""
import json                                                                   # → lecture du catalogue
from sqlalchemy import select                                                 # → requêtes SQLAlchemy 2
from db.database import SessionLocal                                          # → session sur safarnova.db
from db.init_db import creer_tables                                           # → crée la table documents si besoin
from db.models_documents import Document                                      # → table des documents
from rag import config, indexation                                            # → chemins et fonctions d'indexation


def lire_catalogue() -> list[dict]:
    return json.loads(config.CATALOGUE.read_text(encoding="utf-8"))           # → liste des documents du corpus


def metadonnees(document: Document) -> dict:
    """Ligne de la table → métadonnées attendues par indexation.indexer_fichier."""
    return {"document_id": document.document_id, "titre": document.titre, "type_doc": document.type_doc,
            "destination": document.destination, "theme": document.theme, "version": document.version,
            "date_maj": document.date_maj, "actif": document.actif}


def synchroniser_catalogue(session) -> None:
    """Ajoute les documents du catalogue absents de la table ; met à jour leur description sans toucher au statut."""
    for entree in lire_catalogue():
        document = session.scalar(select(Document).where(Document.document_id == entree["document_id"]))
        champs = {cle: entree[cle] for cle in ("titre", "fichier", "format", "type_doc", "destination",
                                                "theme", "version", "date_maj")}
        if document is None:
            session.add(Document(document_id=entree["document_id"], actif=entree.get("actif", True), **champs))
        else:
            for cle, valeur in champs.items():                                # → l'actif choisi par l'admin reste inchangé
                setattr(document, cle, valeur)
    session.flush()                                                           # → rend les nouvelles lignes visibles


def reindexer_tout() -> int:
    """Vide l'index puis réindexe tous les documents connus. Renvoie le nombre total de fragments."""
    creer_tables()
    total = 0
    with SessionLocal() as session:
        synchroniser_catalogue(session)
        indexation.vider_index()
        for document in session.scalars(select(Document).order_by(Document.id)):
            chemin = config.CORPUS_DIR / document.fichier
            if not chemin.exists():
                print(f"  ! fichier introuvable, ignoré : {document.fichier}")
                document.nb_fragments = 0
                continue
            document.nb_fragments = indexation.indexer_fichier(chemin, metadonnees(document))
            total += document.nb_fragments
            statut = "actif" if document.actif else "inactif"
            print(f"  {document.document_id:28} {document.nb_fragments:3} fragments  ({statut})")
        session.commit()                                                      # → enregistre nb_fragments dans la base
    return total


if __name__ == "__main__":
    print("Réindexation du corpus…")
    print(f"Terminé : {reindexer_tout()} fragments indexés dans {config.CHROMA_DIR}")
