from datetime import datetime                                       # → date d'import du document
from sqlalchemy import Boolean, DateTime, Integer, String           # → types de colonnes
from sqlalchemy.orm import Mapped, mapped_column                    # → déclaration typée des colonnes
from db.database import Base                                        # → classe de base commune


class Document(Base):
    """Un document du corpus RAG (guide, conditions, fiche pratique), indexé ou importé."""
    __tablename__ = "documents"
    id: Mapped[int] = mapped_column(primary_key=True)                        # → identifiant technique
    document_id: Mapped[str] = mapped_column(String(120), unique=True)       # → identifiant métier (ex. guide-lisbonne)
    titre: Mapped[str] = mapped_column(String(200))                          # → titre affiché comme source
    fichier: Mapped[str] = mapped_column(String(300))                        # → chemin relatif à corpus/
    format: Mapped[str] = mapped_column(String(10))                          # → pdf | docx | md | txt
    type_doc: Mapped[str] = mapped_column(String(40))                        # → guide_destination | guide_thematique | conditions | pratique
    destination: Mapped[str] = mapped_column(String(120), default="toutes")  # → identifiant de destination ou « toutes »
    theme: Mapped[str] = mapped_column(String(300), default="")              # → thèmes principaux, séparés par des virgules
    version: Mapped[int] = mapped_column(Integer, default=1)                 # → numéro de version du document
    date_maj: Mapped[str] = mapped_column(String(10), default="")            # → date de mise à jour (AAAA-MM-JJ)
    actif: Mapped[bool] = mapped_column(Boolean, default=True)               # → False = obsolète, exclu de la recherche
    nb_fragments: Mapped[int] = mapped_column(Integer, default=0)            # → nombre de fragments dans l'index
    importe_le: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)  # → date d'ajout dans la base
