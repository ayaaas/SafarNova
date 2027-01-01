"""Gestion des comptes, réservée à l'administrateur."""
from datetime import datetime                                                 # → date de création affichée
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.orm import Session
from backend.core.deps import exiger_role                                     # → contrôle du rôle admin
from backend.core.securite import hacher_mot_de_passe
from db.database import get_db
from db.models_auth import Utilisateur
from shared.schemas import Role, UtilisateurCourant

router = APIRouter(prefix="/admin/utilisateurs", tags=["Administration des comptes"])
admin = exiger_role("admin")                                                  # → 403 pour les autres rôles


class CompteSortie(BaseModel):
    id: int
    email: str
    nom: str
    role: Role
    actif: bool
    cree_le: datetime


class NouveauCompte(BaseModel):
    email: str = Field(pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$")                 # → forme minimale d'une adresse email
    nom: str = Field(min_length=2, max_length=120)
    role: Role
    mot_de_passe: str = Field(min_length=8)


class ModificationCompte(BaseModel):                                          # → seuls les champs envoyés sont modifiés
    nom: Optional[str] = Field(default=None, min_length=2, max_length=120)
    role: Optional[Role] = None
    actif: Optional[bool] = None
    mot_de_passe: Optional[str] = Field(default=None, min_length=8)


def vers_sortie(compte: Utilisateur) -> CompteSortie:
    return CompteSortie(id=compte.id, email=compte.email, nom=compte.nom, role=compte.role,
                        actif=compte.actif, cree_le=compte.cree_le)


@router.get("", response_model=list[CompteSortie])
def lister(role: Optional[Role] = None, db: Session = Depends(get_db), _: UtilisateurCourant = Depends(admin)):
    """Tous les comptes, éventuellement filtrés par rôle."""
    requete = select(Utilisateur).order_by(Utilisateur.id)
    if role:
        requete = requete.where(Utilisateur.role == role)
    return [vers_sortie(c) for c in db.scalars(requete)]


@router.post("", response_model=CompteSortie, status_code=201)
def creer(donnees: NouveauCompte, db: Session = Depends(get_db), _: UtilisateurCourant = Depends(admin)):
    """Crée un compte ; l'email doit être unique (409 sinon)."""
    email = donnees.email.strip().lower()
    if db.scalar(select(Utilisateur).where(func.lower(Utilisateur.email) == email)):
        raise HTTPException(status_code=409, detail=f"Un compte existe déjà avec l'email {email}")
    compte = Utilisateur(email=email, nom=donnees.nom.strip(), role=donnees.role, actif=True,
                         mot_de_passe_hash=hacher_mot_de_passe(donnees.mot_de_passe))
    db.add(compte)
    db.commit()
    return vers_sortie(compte)


@router.patch("/{compte_id}", response_model=CompteSortie)
def modifier(compte_id: int, donnees: ModificationCompte, db: Session = Depends(get_db),
             moi: UtilisateurCourant = Depends(admin)):
    """Change le nom, le rôle, le statut actif ou le mot de passe d'un compte."""
    compte = db.get(Utilisateur, compte_id)
    if compte is None:
        raise HTTPException(status_code=404, detail=f"Compte {compte_id} introuvable")
    if compte.id == moi.id and (donnees.actif is False or (donnees.role and donnees.role != "admin")):
        raise HTTPException(status_code=400, detail="Vous ne pouvez pas désactiver votre propre compte ni retirer votre rôle d'administrateur")
    if donnees.nom is not None:
        compte.nom = donnees.nom.strip()
    if donnees.role is not None:
        compte.role = donnees.role
    if donnees.actif is not None:
        compte.actif = donnees.actif                                          # → un compte désactivé ne peut plus se connecter
    if donnees.mot_de_passe is not None:
        compte.mot_de_passe_hash = hacher_mot_de_passe(donnees.mot_de_passe)
    db.commit()
    return vers_sortie(compte)
