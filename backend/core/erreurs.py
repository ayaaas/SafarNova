"""Gestion centralisée des erreurs : toutes les erreurs de l'API ont la même forme JSON.

    {"detail": "message lisible", "code": "code_stable"}            (+ "erreurs" pour une validation)

Le frontend affiche `detail` et peut réagir à `code`. Les règles métier lèvent ErreurMetier :
    raise ErreurMetier("offre_complete", "L'offre OFF-1003 est complète à ces dates", 409)
"""
import logging                                                                # → trace des erreurs inattendues
from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError                         # → corps ou paramètres invalides
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException      # → couvre aussi les 404 de routes inconnues

journal = logging.getLogger("safarnova.erreurs")

CODES = {400: "requete_invalide", 401: "non_authentifie", 403: "acces_refuse", 404: "introuvable",
         405: "methode_non_autorisee", 409: "conflit", 413: "fichier_trop_volumineux",
         422: "donnees_invalides", 500: "erreur_interne"}                     # → code par défaut selon le statut HTTP


class ErreurMetier(Exception):
    """Erreur prévue par une règle métier (date de retour avant le départ, offre complète…)."""

    def __init__(self, code: str, detail: str, status_code: int = 400):
        super().__init__(detail)
        self.code, self.detail, self.status_code = code, detail, status_code


def reponse(status_code: int, detail: str, code: str | None = None, **autres) -> JSONResponse:
    return JSONResponse(status_code=status_code,
                        content={"detail": detail, "code": code or CODES.get(status_code, "erreur"), **autres})


async def erreur_http(_: Request, erreur: StarletteHTTPException) -> JSONResponse:
    detail = erreur.detail if isinstance(erreur.detail, str) else "Erreur"
    if erreur.status_code == 404 and detail == "Not Found":
        detail = "Ressource introuvable"                                      # → route inconnue
    resultat = reponse(erreur.status_code, detail)
    resultat.headers.update(getattr(erreur, "headers", None) or {})           # → garde WWW-Authenticate pour les 401
    return resultat


async def erreur_validation(_: Request, erreur: RequestValidationError) -> JSONResponse:
    erreurs = [{"champ": ".".join(str(p) for p in e["loc"] if p != "body"), "message": e["msg"]}
               for e in erreur.errors()]                                      # → ex. {"champ": "email", "message": "Field required"}
    return reponse(422, "Données invalides : vérifiez les champs du formulaire", erreurs=erreurs)


async def erreur_metier(_: Request, erreur: ErreurMetier) -> JSONResponse:
    return reponse(erreur.status_code, erreur.detail, erreur.code)


async def erreur_inattendue(_: Request, erreur: Exception) -> JSONResponse:
    journal.exception("Erreur inattendue", exc_info=erreur)                  # → détail technique dans la console du serveur seulement
    return reponse(500, "Erreur interne du serveur, réessayez plus tard")    # → aucune trace technique envoyée au client


def installer_gestion_erreurs(app: FastAPI) -> None:
    """Branche les gestionnaires sur l'application (appelé une fois dans backend/main.py)."""
    app.add_exception_handler(StarletteHTTPException, erreur_http)
    app.add_exception_handler(RequestValidationError, erreur_validation)
    app.add_exception_handler(ErreurMetier, erreur_metier)
    app.add_exception_handler(Exception, erreur_inattendue)
