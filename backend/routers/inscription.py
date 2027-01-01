"""Inscription d'un nouveau voyageur. Les comptes conseiller et admin restent créés par l'administrateur."""
import re
from datetime import date
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field, field_validator
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from backend.core.securite import creer_jeton, hacher_mot_de_passe
from backend.routers.auth import Connexion
from db.database import get_db
from db.models_auth import Utilisateur
from db.models_profil import InfosPersonnelles
from db.models_voyage import Voyageur
from shared.schemas import UtilisateurCourant

router = APIRouter(prefix="/auth", tags=["Authentification"])
AGE_MINIMUM = 18
DERNIER_ID_DEMO = 13                                           # → db/seed_auth.py réécrit les comptes 1 à 13


def age(naissance: date, jour: date) -> int:
    """Âge révolu : un an de moins tant que l'anniversaire n'est pas passé."""
    return jour.year - naissance.year - ((jour.month, jour.day) < (naissance.month, naissance.day))


class Inscription(BaseModel):
    """Pas de champ « role » : une inscription crée toujours un voyageur."""
    nom: str = Field(min_length=2, max_length=120)
    email: str = Field(max_length=120, pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
    telephone: str = Field(max_length=30)
    genre: Literal["femme", "homme", "non_precise"]
    date_naissance: date
    mot_de_passe: str = Field(min_length=8)

    @field_validator("nom", "email", "telephone", mode="before")
    @classmethod
    def sans_espaces(cls, valeur):
        return valeur.strip() if isinstance(valeur, str) else valeur

    @field_validator("telephone")
    @classmethod
    def telephone_valide(cls, valeur: str) -> str:
        if not re.fullmatch(r"\+?[\d .()-]+", valeur) or not 8 <= len(re.sub(r"\D", "", valeur)) <= 15:
            raise ValueError("numéro de téléphone invalide")
        return valeur

    @field_validator("mot_de_passe")
    @classmethod
    def taille_bcrypt(cls, valeur: str) -> str:
        if len(valeur.encode("utf-8")) > 72:  # → limite de bcrypt
            raise ValueError("mot de passe trop long")
        return valeur


@router.post("/inscription", response_model=Connexion, status_code=201)
def inscrire(donnees: Inscription, db: Session = Depends(get_db)):
    """Crée le compte et le profil voyageur, puis connecte directement (même réponse que /auth/login)."""
    if donnees.date_naissance > date.today() or age(donnees.date_naissance, date.today()) > 120:
        raise HTTPException(status_code=400, detail="Date de naissance invalide")
    if age(donnees.date_naissance, date.today()) < AGE_MINIMUM:
        raise HTTPException(status_code=400, detail=f"Il faut avoir au moins {AGE_MINIMUM} ans pour créer un compte")
    email = donnees.email.lower()
    deja_pris = HTTPException(status_code=409, detail="Un compte existe déjà avec cet email")
    if db.scalar(select(Utilisateur.id).where(func.lower(Utilisateur.email) == email)):
        raise deja_pris
    dernier = db.scalar(select(func.max(Utilisateur.id))) or 0
    compte = Utilisateur(id=max(dernier, DERNIER_ID_DEMO) + 1, email=email, nom=donnees.nom, role="voyageur", actif=True,
                         mot_de_passe_hash=hacher_mot_de_passe(donnees.mot_de_passe))
    db.add(compte)
    try:
        db.flush()  # → donne l'id du compte ; tout est enregistré ensemble au commit
        db.add(Voyageur(utilisateur_id=compte.id, nom=donnees.nom, telephone=donnees.telephone))
        db.add(InfosPersonnelles(utilisateur_id=compte.id, genre=donnees.genre, date_naissance=donnees.date_naissance))
        db.commit()
    except IntegrityError:  # → deux inscriptions avec le même email au même moment
        db.rollback()
        if db.scalar(select(Utilisateur.id).where(Utilisateur.email == email)):
            raise deja_pris
        raise HTTPException(status_code=409, detail="Une autre inscription était en cours, réessayez")
    utilisateur = UtilisateurCourant(id=compte.id, email=compte.email, nom=compte.nom, role=compte.role)
    return Connexion(access_token=creer_jeton(compte.id, compte.role), utilisateur=utilisateur)
