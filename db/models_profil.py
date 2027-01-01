"""Informations personnelles données à l'inscription (table séparée : aucune table existante n'est modifiée)."""
from datetime import date

from sqlalchemy import Date, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column

from db.database import Base


class InfosPersonnelles(Base):
    """Complète un compte ; le téléphone et la ville de départ sont dans la table voyageurs."""
    __tablename__ = "infos_personnelles"
    utilisateur_id: Mapped[int] = mapped_column(ForeignKey("utilisateurs.id"), primary_key=True)
    genre: Mapped[str] = mapped_column(String(20))  # → femme | homme | non_precise
    date_naissance: Mapped[date] = mapped_column(Date)  # → l'âge se calcule : il resterait faux s'il était stocké
