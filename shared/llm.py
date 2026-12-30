import os                                          # → lit les variables d'environnement
from dotenv import load_dotenv                     # → charge le fichier .env
from langchain.chat_models import init_chat_model  # → crée un modèle quel que soit le fournisseur

load_dotenv()                                      # → rend les variables du .env disponibles


def get_llm(temperature: float = 0.0):
    """Modèle commun aux chaînes RAG (A) et à l'agent (B)."""
    return init_chat_model(                        # → instancie le modèle choisi dans .env
        model=os.environ["LLM_MODEL"],             # → nom du modèle
        model_provider=os.environ["LLM_PROVIDER"], # → groq / mistralai / google_genai
        temperature=temperature,                   # → 0 = réponses stables (utile pour la démo)
    )
