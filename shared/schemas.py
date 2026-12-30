from typing import Literal, Optional          # → types pour les champs facultatifs ou à valeurs fixes
from pydantic import BaseModel, Field          # → modèles de données validés

Role = Literal["voyageur", "conseiller", "admin"]  # → les trois rôles de l'application


class UtilisateurCourant(BaseModel):           # → utilisateur connecté, fourni par backend/core/deps.py
    id: int
    email: str
    nom: str
    role: Role


class Source(BaseModel):                       # → référence d'un document cité
    document_id: str
    titre: str
    page: Optional[int] = None
    section: Optional[str] = None


class Passage(BaseModel):                      # → fragment renvoyé par la recherche sémantique
    id: str
    texte: str
    source: Source
    destination: Optional[str] = None
    theme: Optional[str] = None
    score: float


class ReponseSourcee(BaseModel):               # → réponse RAG avec ses sources
    reponse: str
    sources: list[Source] = []
    information_trouvee: bool                  # → False si absent du corpus (aucune invention)


class DemandeItineraire(BaseModel):            # → ce que l'agent envoie pour générer un programme
    destination: str
    nb_jours: int = Field(ge=1, le=14)
    centres_interet: list[str] = []
    rythme: Literal["calme", "modere", "soutenu"] = "modere"
    mobilite_reduite: bool = False
    composition_groupe: Optional[str] = None   # → ex. "2 adultes", "famille avec grand-parent"


class Etape(BaseModel):                        # → une visite du programme
    ordre: int
    lieu: str
    activite: str
    duree: str
    cout_estime_mad: Optional[float] = None    # → prix indicatif du guide (pas un tarif réservable)
    passage_id: str                            # → fragment du guide d'où vient l'étape (obligatoire)
    source: Source


class JourItineraire(BaseModel):
    jour: int
    etapes: list[Etape]


class Itineraire(BaseModel):                   # → réponse structurée exigée pour tout itinéraire
    destination: str
    jours: list[JourItineraire]
    avertissements: list[str] = []


class ErreurOutil(BaseModel):                  # → erreur exploitable renvoyée par un outil MCP
    code: str
    message: str
