import os                                          # → lit les variables d'environnement
from dotenv import load_dotenv                     # → charge le fichier .env
from langchain.chat_models import init_chat_model  # → crée un modèle quel que soit le fournisseur

load_dotenv()                                      # → rend les variables du .env disponibles


CLES = {"groq": "GROQ_API_KEY", "mistralai": "MISTRAL_API_KEY", "google_genai": "GOOGLE_API_KEY"}
EXEMPLES = {"groq": "openai/gpt-oss-20b", "mistralai": "ministral-14b-latest", "google_genai": "gemini-flash-latest"}


class ModeleMalConfigure(Exception):
    """Réglage manquant dans .env ; le message dit quoi corriger, sans jamais contenir la clé."""


def verifier_reglages() -> None:
    fournisseur, modele = os.getenv("LLM_PROVIDER", "").strip(), os.getenv("LLM_MODEL", "").strip()
    if fournisseur not in CLES:
        raise ModeleMalConfigure(f"LLM_PROVIDER doit valoir {', '.join(CLES)} dans .env.")
    if not modele:
        raise ModeleMalConfigure("LLM_MODEL est vide dans .env.")
    if not os.getenv(CLES[fournisseur], "").strip():
        autre = next((f for f, cle in CLES.items() if os.getenv(cle, "").strip()), None)
        conseil = (f" Votre clé est dans {CLES[autre]} : mettez LLM_PROVIDER={autre} et LLM_MODEL={EXEMPLES[autre]}."
                   if autre else " Ajoutez votre clé, puis relancez l'API.")
        raise ModeleMalConfigure(f"LLM_PROVIDER={fournisseur}, mais {CLES[fournisseur]} est vide dans .env.{conseil}")


def get_llm(temperature: float = 0.0):
    """Modèle commun aux chaînes RAG (A) et à l'agent (B)."""
    verifier_reglages()
    return init_chat_model(                        # → instancie le modèle choisi dans .env
        model=os.environ["LLM_MODEL"],             # → nom du modèle
        model_provider=os.environ["LLM_PROVIDER"], # → groq / mistralai / google_genai
        temperature=temperature,                   # → 0 = réponses stables (utile pour la démo)
        timeout=60,                                # → secondes : sans réponse, une erreur claire plutôt qu'une attente sans fin
    )
