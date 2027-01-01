"""Vérifie l'installation et dit quoi corriger : python -m backend.verifier (depuis la racine du dépôt).

Ne modifie rien et n'affiche jamais une clé.
"""
import os
import time

from sqlalchemy import func, inspect, select

from backend.agent import client_mcp
from db import database, models_auth, models_voyage
from shared import llm

problemes = 0


def dire(ok: bool, texte: str, solution: str = "") -> bool:
    global problemes
    problemes += not ok
    print(f"{'OK      ' if ok else 'PROBLÈME'}  {texte}" + (f"\n            → {solution}" if solution and not ok else ""))
    return ok


def verifier_base() -> None:
    def compter(modele) -> int:
        if not inspect(database.engine).has_table(modele.__tablename__):
            return 0
        with database.SessionLocal() as db:
            return db.scalar(select(func.count()).select_from(modele))
    dire(compter(models_auth.Utilisateur) > 0, f"Base : {compter(models_auth.Utilisateur)} compte(s)", "python -m db.seed_auth")
    dire(compter(models_voyage.Offre) > 0, f"Base : {compter(models_voyage.Offre)} offre(s)", "python -m db.seed_voyage")


def verifier_mcp() -> None:
    try:
        outils = client_mcp.decouvrir_outils(1)
        dire(True, f"Serveur MCP : {len(outils)} outils")
    except client_mcp.ServeurMCPIndisponible:
        dire(False, "Serveur MCP : ne répond pas", "dans un autre terminal : python -m mcp_server.server")


def verifier_modele() -> None:
    nom = f"{os.getenv('LLM_PROVIDER', '')} / {os.getenv('LLM_MODEL', '')}"
    try:
        modele = llm.get_llm()
        debut = time.time()
        reponse = str(modele.invoke("Réponds seulement : bonjour").text).strip()
    except llm.ModeleMalConfigure as erreur:
        dire(False, f"Modèle {nom}", str(erreur))
    except Exception as erreur:
        from backend.agent.agent import _explication
        limite = "429" in str(erreur) or "ratelimit" in type(erreur).__name__.lower()
        dire(False, f"Modèle {nom} ({type(erreur).__name__})", _explication(erreur, limite))
    else:
        dire(bool(reponse), f"Modèle {nom} : a répondu en {time.time() - debut:.1f} s", "réponse vide : essayez un autre LLM_MODEL")


def verifier_guides() -> None:
    if os.getenv("USE_RAG_STUB", "true").strip().lower() != "false":
        dire(False, "Guides : réponses fictives, l'assistant ne connaît que Lisbonne",
             "mettez USE_RAG_STUB=false dans .env, puis : python -m rag.indexer")
        return
    try:
        import chromadb
        from rag import config
        index = chromadb.PersistentClient(path=str(config.CHROMA_DIR)) if config.CHROMA_DIR.exists() else None
        passages = index.get_collection(config.COLLECTION).count() if index else 0
    except Exception:
        passages = 0
    dire(passages > 0, f"Guides : {passages} passages indexés", "python -m rag.indexer")


if __name__ == "__main__":
    print(f"Base utilisée : {database.DATABASE_URL.split('@')[-1]}\n")
    dire((database.RACINE / ".env").exists(), "Fichier .env", "cp .env.example .env, puis ajoutez votre clé")
    verifier_base()
    verifier_mcp()
    verifier_modele()
    verifier_guides()
    dire(os.getenv("JWT_SECRET", "a-changer") != "a-changer", "Secret de connexion (JWT_SECRET)", "remplacez « a-changer » par une longue valeur au hasard")
    print("\nTout est prêt." if not problemes else f"\n{problemes} point(s) à corriger. Après un changement dans .env, relancez l'API.")
