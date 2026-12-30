from fastapi import Depends, Header, HTTPException            # → dépendances, en-têtes, erreurs HTTP
from shared.schemas import UtilisateurCourant


def get_current_user(x_dev_user_id: int = Header(default=1)) -> UtilisateurCourant:
    """BOUCHON (AUTH_MODE=dev) : l'utilisateur vient de l'en-tête X-Dev-User-Id."""
    role = "voyageur" if x_dev_user_id <= 10 else "conseiller" if x_dev_user_id <= 12 else "admin"
    return UtilisateurCourant(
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
