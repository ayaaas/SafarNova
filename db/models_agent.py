"""Tables de l'agent : conversations, actions à confirmer et journal (partie B)."""
from datetime import datetime
from typing import Optional

from sqlalchemy import JSON, DateTime, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from db.database import Base


class Conversation(Base):
    __tablename__ = "conversations"
    id: Mapped[int] = mapped_column(primary_key=True)
    utilisateur_id: Mapped[int] = mapped_column(ForeignKey("utilisateurs.id"), index=True)
    titre: Mapped[str] = mapped_column(String(160), default="Nouvelle conversation")
    cree_le: Mapped[datetime] = mapped_column(DateTime, default=datetime.now)

    messages: Mapped[list["Message"]] = relationship(
        back_populates="conversation", cascade="all, delete-orphan", order_by="Message.id")


class Message(Base):
    __tablename__ = "messages"
    id: Mapped[int] = mapped_column(primary_key=True)
    conversation_id: Mapped[int] = mapped_column(ForeignKey("conversations.id"), index=True)
    role: Mapped[str] = mapped_column(String(20))                          # → utilisateur | assistant
    contenu: Mapped[str] = mapped_column(Text)
    sources: Mapped[list] = mapped_column(JSON, default=list)
    outils_appeles: Mapped[list] = mapped_column(JSON, default=list)
    itineraire: Mapped[Optional[dict]] = mapped_column(JSON)
    cree_le: Mapped[datetime] = mapped_column(DateTime, default=datetime.now)

    conversation: Mapped["Conversation"] = relationship(back_populates="messages")


class ActionEnAttente(Base):
    """Écriture demandée par le modèle, exécutée seulement si le voyageur confirme."""
    __tablename__ = "actions_en_attente"
    id: Mapped[int] = mapped_column(primary_key=True)                      # → affiché "act-17" dans l'API
    conversation_id: Mapped[int] = mapped_column(ForeignKey("conversations.id"), index=True)
    outil: Mapped[str] = mapped_column(String(60))
    parametres: Mapped[dict] = mapped_column(JSON, default=dict)
    resume: Mapped[str] = mapped_column(Text)
    statut: Mapped[str] = mapped_column(String(20), default="en_attente")  # → en_attente | confirmee | refusee
    cree_le: Mapped[datetime] = mapped_column(DateTime, default=datetime.now)
    traitee_le: Mapped[Optional[datetime]] = mapped_column(DateTime)


class JournalAgent(Base):
    """Trace de chaque appel d'outil, lue par l'écran admin."""
    __tablename__ = "journal_agent"
    id: Mapped[int] = mapped_column(primary_key=True)
    horodatage: Mapped[datetime] = mapped_column(DateTime, default=datetime.now)
    utilisateur_id: Mapped[int] = mapped_column(ForeignKey("utilisateurs.id"))
    conversation_id: Mapped[Optional[int]] = mapped_column(ForeignKey("conversations.id"))
    outil: Mapped[str] = mapped_column(String(60))
    parametres: Mapped[dict] = mapped_column(JSON, default=dict)
    resume_resultat: Mapped[str] = mapped_column(Text, default="")
    statut: Mapped[str] = mapped_column(String(20))                        # → succes | erreur
