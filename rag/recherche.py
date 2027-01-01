"""Recherche sémantique filtrée. Les documents inactifs (versions obsolètes) sont toujours exclus."""
from rag.config import DESTINATIONS, NIVEAUX_PMR                              # → valeurs autorisées pour les filtres
from rag.indexation import obtenir_collection, obtenir_embeddings             # → même collection et même modèle qu'à l'indexation
from shared.schemas import Passage, Source                                    # → types du contrat (shared/schemas.py)


def construire_filtre(filtres: dict) -> dict:
    """Traduit les filtres de l'appelant en clause « where » de Chroma."""
    conditions = [{"actif": True}]                                            # → jamais de version obsolète
    if filtres.get("destination"):
        conditions.append({f"dest_{filtres['destination']}": True})           # → section de la destination ou « toutes »
    for cle in ("type_doc", "type_section", "document_id"):
        valeur = filtres.get(cle)
        if isinstance(valeur, list):
            conditions.append({cle: {"$in": valeur}})                         # → plusieurs valeurs acceptées
        elif valeur:
            conditions.append({cle: valeur})
    if filtres.get("pmr_min"):
        conditions.append({"pmr_score": {"$gte": NIVEAUX_PMR[filtres["pmr_min"]]}})  # → « partielle » garde aussi « bonne »
    return conditions[0] if len(conditions) == 1 else {"$and": conditions}


def rechercher(question: str, filtres: dict | None = None, k: int = 5) -> list[Passage]:
    """Renvoie les k passages les plus proches de la question, du plus pertinent au moins pertinent.

    Filtres possibles : destination, type_doc, type_section, document_id (valeur ou liste),
    pmr_min (« partielle » ou « bonne ») et theme (mot à trouver dans les thèmes du fragment).
    """
    filtres = filtres or {}
    if filtres.get("destination") and filtres["destination"] not in DESTINATIONS:
        return []                                                             # → destination absente du catalogue : aucune source
    collection = obtenir_collection()
    if collection.count() == 0:
        return []                                                             # → index vide : rien à chercher
    theme = (filtres.get("theme") or "").lower()
    resultats = collection.query(
        query_embeddings=[obtenir_embeddings().embed_query(question)],        # → la question devient un vecteur
        n_results=k * 4 if theme else k,                                      # → marge si l'on filtre ensuite par thème
        where=construire_filtre(filtres),
        include=["documents", "metadatas", "distances"],
    )
    passages = []
    for identifiant, texte, meta, distance in zip(resultats["ids"][0], resultats["documents"][0],
                                                  resultats["metadatas"][0], resultats["distances"][0]):
        if theme and theme not in meta.get("theme", "").lower():
            continue                                                          # → filtre thématique appliqué après coup
        passages.append(vers_passage(identifiant, texte, meta, round(1 - distance, 4)))  # → distance → similarité
    return passages[:k]


def vers_passage(identifiant: str, texte: str, meta: dict, score: float) -> Passage:
    """Fragment de Chroma → Passage du contrat (shared/schemas.py)."""
    return Passage(
        id=identifiant,
        texte=texte,
        source=Source(document_id=meta["document_id"], titre=meta["titre_document"],
                      page=meta["page"] if meta["page"] > 0 else None,        # → -1 dans Chroma = pas de page
                      section=meta["section"]),
        destination=meta["destination"],
        theme=meta["theme"],
        score=score,
    )


def obtenir_passages(ids: list[str]) -> list[Passage]:
    """Relit des passages par leur identifiant, dans l'ordre demandé (passages inactifs exclus)."""
    uniques = list(dict.fromkeys(ids))                                        # → retire les doublons, garde l'ordre
    if not uniques:
        return []
    trouves = obtenir_collection().get(ids=uniques, where={"actif": True}, include=["documents", "metadatas"])
    par_id = {i: vers_passage(i, t, m, 1.0) for i, t, m in zip(trouves["ids"], trouves["documents"], trouves["metadatas"])}
    return [par_id[i] for i in uniques if i in par_id]                        # → un passage obsolète disparaît simplement
