"""Client du serveur MCP : découverte des outils et appels, avec l'identité de la session dans un en-tête."""
import asyncio
import json
import logging
import os
from datetime import timedelta

import httpx
from langchain_core.tools import BaseTool
from langchain_mcp_adapters.client import MultiServerMCPClient

journal = logging.getLogger("safarnova.agent")


class ServeurMCPIndisponible(Exception):
    """envoye=False : la connexion a échoué, donc rien n'a pu être exécuté."""

    def __init__(self, envoye: bool):
        super().__init__("Serveur MCP indisponible")
        self.envoye = envoye


def _client_http(headers=None, timeout=None, auth=None) -> httpx.AsyncClient:
    return httpx.AsyncClient(headers=headers, timeout=timeout, auth=auth, trust_env=False)   # → serveur local : pas de proxy


def _connexion_refusee(erreur: BaseException) -> bool:
    if isinstance(erreur, BaseExceptionGroup):
        return any(_connexion_refusee(e) for e in erreur.exceptions)
    return isinstance(erreur, (httpx.ConnectError, httpx.ConnectTimeout))


def _lancer(coroutine):
    """Les routes sont synchrones (exécutées dans un thread), alors que le client MCP est asynchrone."""
    try:
        return asyncio.run(coroutine)
    except Exception as erreur:
        refusee = _connexion_refusee(erreur)
        if not refusee:
            journal.exception("Échec d'un échange avec le serveur MCP")
        raise ServeurMCPIndisponible(envoye=not refusee) from erreur


def decouvrir_outils(utilisateur_id: int) -> dict[str, BaseTool]:
    """Outils publiés par le serveur, au format LangChain. L'identité n'est pas dans leurs paramètres."""
    client = MultiServerMCPClient({"safarnova": {
        "transport": "streamable_http",
        "url": os.getenv("MCP_URL") or "http://127.0.0.1:8001/mcp",
        "headers": {"X-Utilisateur-Id": str(utilisateur_id)},
        "timeout": timedelta(seconds=10),
        "httpx_client_factory": _client_http,
    }})
    return {outil.name: outil for outil in _lancer(client.get_tools())}


def appeler_outil(outil: BaseTool, parametres: dict) -> dict:
    """Renvoie toujours {"ok": true, ...} ou {"ok": false, "erreur": {...}}."""
    contenu = _lancer(outil.ainvoke({c: v for c, v in parametres.items() if v is not None}))
    if isinstance(contenu, list):
        contenu = "".join(bloc.get("text", "") if isinstance(bloc, dict) else str(bloc) for bloc in contenu)
    try:
        resultat = json.loads(contenu)
    except ValueError:
        resultat = None
    if not isinstance(resultat, dict):                          # → paramètre manquant ou de mauvais type, refusé par MCP
        return {"ok": False, "erreur": {"code": "PARAMETRE_INVALIDE", "message": str(contenu)[:300]}}
    return resultat
