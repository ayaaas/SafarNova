"""Connexion et profil de l'utilisateur connecté."""
from fastapi import APIRouter, Depends, HTTPException                         # → routeur, dépendances, erreurs
from pydantic import BaseModel                                                # → corps de la requête de connexion
from sqlalchemy import func, select                                           # → recherche de l'email sans tenir compte de la casse
from sqlalchemy.orm import Session
from backend.core.deps import get_current_user                                # → utilisateur tiré du jeton
from backend.core.securite import creer_jeton, verifier_mot_de_passe          # → JWT et bcrypt
from db.database import get_db
from db.models_auth import Utilisateur
from shared.schemas import UtilisateurCourant

router = APIRouter(prefix="/auth", tags=["Authentification"])                # → monté sur /api/auth par main.py


class Identifiants(BaseModel):
    email: str
    mot_de_passe: str


class Connexion(BaseModel):                                                   # → réponse du contrat : {access_token, utilisateur}
    access_token: str
    token_type: str = "bearer"
    utilisateur: UtilisateurCourant


@router.post("/login", response_model=Connexion)
def login(identifiants: Identifiants, db: Session = Depends(get_db)):
    """Vérifie l'email et le mot de passe, puis renvoie un jeton JWT et le profil."""
    email = identifiants.email.strip().lower()
    compte = db.scalar(select(Utilisateur).where(func.lower(Utilisateur.email) == email))
    if compte is None or not verifier_mot_de_passe(identifiants.mot_de_passe, compte.mot_de_passe_hash):
        raise HTTPException(status_code=401, detail="Email ou mot de passe incorrect")  # → même message dans les deux cas
    if not compte.actif:
        raise HTTPException(status_code=403, detail="Ce compte est désactivé, contactez l'administrateur")
    utilisateur = UtilisateurCourant(id=compte.id, email=compte.email, nom=compte.nom, role=compte.role)
    return Connexion(access_token=creer_jeton(compte.id, compte.role), utilisateur=utilisateur)


@router.get("/moi", response_model=UtilisateurCourant)
def moi(utilisateur: UtilisateurCourant = Depends(get_current_user)):
    """Profil de l'utilisateur de la session (sert au frontend après un rechargement de page)."""
    return utilisateur
