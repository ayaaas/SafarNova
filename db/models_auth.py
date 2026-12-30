from datetime import datetime                                  # → date de création du compte
from sqlalchemy import Boolean, DateTime, String               # → types de colonnes
from sqlalchemy.orm import Mapped, mapped_column               # → déclaration typée des colonnes
from db.database import Base                                   # → classe de base commune


class Utilisateur(Base):
    __tablename__ = "utilisateurs"
    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(String(120), unique=True)
    nom: Mapped[str] = mapped_column(String(120))
    mot_de_passe_hash: Mapped[str] = mapped_column(String(255))
    role: Mapped[str] = mapped_column(String(20))              # → voyageur | conseiller | admin
    actif: Mapped[bool] = mapped_column(Boolean, default=True)
    cree_le: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
