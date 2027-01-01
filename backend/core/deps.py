import os                                                                     # → lit AUTH_MODE
import jwt                                                                    # → erreurs de jeton (invalide, expiré)
from fastapi import Depends, Header, HTTPException                            # → dépendances, en-têtes, erreurs HTTP
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer         # → en-tête « Authorization: Bearer <jeton> »
from sqlalchemy.orm import Session                                            # → type de la session
from backend.core.securite import lire_jeton                                  # → vérification du JWT
from db.database import get_db                                                # → une session par requête
from db.models_auth import Utilisateur                                        # → table des comptes
from shared.schemas import UtilisateurCourant

bearer = HTTPBearer(auto_error=False)                                         # → ajoute le bouton « Authorize » dans Swagger


def utilisateur_du_jeton(jeton: str, db: Session) -> UtilisateurCourant:
    """Identité tirée du JWT puis relue en base : un compte désactivé est refusé même avec un jeton valide."""
    try:
        compte = db.get(Utilisateur, lire_jeton(jeton))
    except (jwt.InvalidTokenError, KeyError, ValueError):
        raise HTTPException(status_code=401, detail="Session invalide ou expirée, reconnectez-vous",
                            headers={"WWW-Authenticate": "Bearer"})
    if compte is None or not compte.actif:
        raise HTTPException(status_code=401, detail="Compte introuvable ou désactivé",
                            headers={"WWW-Authenticate": "Bearer"})
    return UtilisateurCourant(id=compte.id, email=compte.email, nom=compte.nom, role=compte.role)


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer),
    x_dev_user_id: int = Header(default=1),
    db: Session = Depends(get_db),
) -> UtilisateurCourant:
    """Utilisateur connecté.

    AUTH_MODE=jwt : le jeton est obligatoire (401 sinon) ; l'identité vient uniquement de la session.
    AUTH_MODE=dev : un jeton valide est utilisé s'il est envoyé ; sinon l'en-tête X-Dev-User-Id (1 par défaut).
    """
    if credentials is not None:
        return utilisateur_du_jeton(credentials.credentials, db)
    if os.getenv("AUTH_MODE", "dev") == "jwt":
        raise HTTPException(status_code=401, detail="Connexion requise", headers={"WWW-Authenticate": "Bearer"})
    role = "voyageur" if x_dev_user_id <= 10 else "conseiller" if x_dev_user_id <= 12 else "admin"
    return UtilisateurCourant(                                                # → BOUCHON de développement (inchangé)
        id=x_dev_user_id,
        email=f"dev{x_dev_user_id}@safarnova.test",
        nom=f"Dev {x_dev_user_id}",
        role=role,
    )


def exiger_role(*roles: str):                                  # → usage : Depends(exiger_role("admin"))
    def verifier(utilisateur: UtilisateurCourant = Depends(get_current_user)) -> UtilisateurCourant:
        if utilisateur.role not in roles:
            raise HTTPException(status_code=403, detail="Accès refusé pour ce rôle")
        return utilisateur
    return verifier
