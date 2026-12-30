import os                                                     # → lit DATABASE_URL
from pathlib import Path                                      # → construit un chemin absolu
from dotenv import load_dotenv                                # → charge le .env
from sqlalchemy import create_engine                          # → connexion à la base
from sqlalchemy.orm import DeclarativeBase, sessionmaker      # → classe de base des tables + sessions

load_dotenv()
RACINE = Path(__file__).resolve().parents[1]                  # → dossier racine du dépôt
DATABASE_URL = os.getenv("DATABASE_URL") or f"sqlite:///{(RACINE / 'safarnova.db').as_posix()}"
# → même fichier pour le backend et le serveur MCP, quel que soit le dossier de lancement

engine = create_engine(
    DATABASE_URL,
    connect_args={"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {},
)                                                             # → SQLite accepte plusieurs threads (FastAPI)
SessionLocal = sessionmaker(bind=engine, autoflush=False)     # → fabrique de sessions


class Base(DeclarativeBase):                                  # → toutes les tables héritent de Base
    pass


def get_db():                                                 # → dépendance FastAPI : une session par requête
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
