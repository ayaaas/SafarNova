"""Chat avec l'agent, confirmation des actions et historique des conversations."""
from typing import Literal, Optional

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.agent import agent, confirmation
from backend.core.deps import exiger_role
from backend.routers.commun import RouteMetier
from db.database import get_db
from db.models_agent import Conversation
from metier import ErreurMetier
from shared.schemas import Itineraire, Source, UtilisateurCourant

router = APIRouter(tags=["Assistant"], route_class=RouteMetier)
voyageur = exiger_role("voyageur")


class Question(BaseModel):
    message: str = Field(min_length=1, max_length=2000)
    conversation_id: Optional[int] = None                      # → absent : nouvelle conversation


class Decision(BaseModel):
    conversation_id: int
    action_id: str = Field(pattern=r"^act-\d+$")
    decision: Literal["confirmer", "refuser"]


class OutilAppele(BaseModel):
    outil: str
    statut: str
    resume: str


class Action(BaseModel):
    id: str
    outil: str
    resume: str


class ReponseChat(BaseModel):
    conversation_id: int
    reponse: str
    sources: list[Source]
    outils_appeles: list[OutilAppele]
    itineraire: Optional[Itineraire]
    action_en_attente: Optional[Action]


def obtenir_conversation(db: Session, conversation_id: int, utilisateur: UtilisateurCourant) -> Conversation:
    conversation = db.get(Conversation, conversation_id)
    if conversation is None or conversation.utilisateur_id != utilisateur.id:
        raise ErreurMetier("ACCES_REFUSE", "Cette conversation n'est pas la vôtre.")
    return conversation


@router.post("/chat", response_model=ReponseChat)
def envoyer(question: Question, utilisateur: UtilisateurCourant = Depends(voyageur), db: Session = Depends(get_db)):
    if question.conversation_id is None:
        conversation = Conversation(utilisateur_id=utilisateur.id, titre=" ".join(question.message.split())[:60] or "Conversation")
        db.add(conversation)
        db.commit()
    else:
        conversation = obtenir_conversation(db, question.conversation_id, utilisateur)
    return agent.repondre(db, utilisateur, conversation, question.message)


@router.post("/chat/confirmer", response_model=ReponseChat)
def confirmer(choix: Decision, utilisateur: UtilisateurCourant = Depends(voyageur), db: Session = Depends(get_db)):
    """Seul endroit, avec un « oui » tapé dans le chat, où une écriture proposée par l'agent est exécutée."""
    conversation = obtenir_conversation(db, choix.conversation_id, utilisateur)
    texte = "Je confirme." if choix.decision == "confirmer" else "Je refuse."
    return agent.decider(db, utilisateur, conversation, int(choix.action_id.removeprefix("act-")), choix.decision, texte)


@router.get("/conversations")
def lister(utilisateur: UtilisateurCourant = Depends(voyageur), db: Session = Depends(get_db)) -> list[dict]:
    conversations = db.scalars(select(Conversation).where(
        Conversation.utilisateur_id == utilisateur.id, Conversation.messages.any()).order_by(Conversation.id.desc()))
    return [{"id": c.id, "titre": c.titre, "cree_le": c.cree_le} for c in conversations]


@router.get("/conversations/{conversation_id}")
def detail(conversation_id: int, utilisateur: UtilisateurCourant = Depends(voyageur), db: Session = Depends(get_db)) -> dict:
    conversation = obtenir_conversation(db, conversation_id, utilisateur)
    en_attente = confirmation.actions_en_attente(db, conversation.id)
    return {"id": conversation.id, "titre": conversation.titre, "cree_le": conversation.cree_le,
            "messages": [{"id": m.id, "role": m.role, "contenu": m.contenu, "sources": m.sources,
                          "outils_appeles": m.outils_appeles, "itineraire": m.itineraire, "cree_le": m.cree_le}
                         for m in conversation.messages],
            "action_en_attente": confirmation.action_en_dict(en_attente[0] if en_attente else None)}
