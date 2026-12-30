"""Paramètres du module RAG, lus depuis le fichier .env.

Les autres modules lisent ces valeurs au moment de l'appel (config.CHROMA_DIR, config.EMBEDDING_MODEL),
ce qui permet aux tests de les remplacer par un dossier temporaire et un modèle factice.
"""
import os                                                                     # → lit les variables d'environnement
from pathlib import Path                                                      # → chemins indépendants du système
from dotenv import load_dotenv                                                # → charge le fichier .env

load_dotenv()                                                                 # → rend les variables du .env disponibles

RACINE = Path(__file__).resolve().parents[1]                                  # → dossier racine du dépôt
CORPUS_DIR = RACINE / "corpus"                                                # → dossier des documents
CATALOGUE = CORPUS_DIR / "catalogue.json"                                     # → métadonnées des documents du corpus
IMPORTS_DIR = CORPUS_DIR / "imports"                                          # → documents importés depuis l'interface (ignorés par Git)
CHROMA_DIR = RACINE / os.getenv("CHROMA_DIR", "rag/chroma_db")                # → base vectorielle persistante
COLLECTION = os.getenv("CHROMA_COLLECTION", "safarnova")                      # → nom de la collection Chroma
EMBEDDING_MODEL = os.getenv(                                                  # → modèle d'embeddings local, ou « fake » pour les tests
    "EMBEDDING_MODEL", "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
)

DESTINATIONS = ["lisbonne", "marrakech", "fes", "agadir", "tanger", "chefchaouen"]  # → identifiants du contrat (plan, section 3.2)
NIVEAUX_PMR = {"difficile": 0, "partielle": 1, "bonne": 2}                    # → niveau d'accessibilité → score filtrable
