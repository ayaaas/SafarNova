"""Interface du module RAG appelée par l'agent et par l'API (contrat : plan, section 3.3)."""
from pathlib import Path                                                      # → chemin du fichier à indexer
from rag import indexation, indexer, recherche, reponses                      # → modules internes du RAG
from rag import itineraire as itineraires                                     # → alias : « itineraire » reste le nom du paramètre du contrat
from shared.schemas import DemandeItineraire, Itineraire, Passage, ReponseSourcee  # → types du contrat


def rechercher_documents(question: str, filtres: dict | None = None, k: int = 5) -> list[Passage]:
    """Passages les plus pertinents, versions obsolètes exclues. Voir recherche.rechercher pour les filtres."""
    return recherche.rechercher(question, filtres, k)


def repondre_question(question: str, profil: dict | None = None) -> ReponseSourcee:
    """Réponse sourcée ; information_trouvee=False si le corpus ne contient pas l'information."""
    return reponses.repondre_question(question, profil)


def suggerer_destinations(envie: str, preferences: dict | None = None) -> ReponseSourcee:
    """Une à trois destinations du corpus adaptées à l'envie (préférences : budget_mad, duree_jours, rythme,
    mobilite_reduite, composition_groupe, centres_interet)."""
    return reponses.suggerer_destinations(envie, preferences)


def expliquer_conditions(question: str) -> ReponseSourcee:
    """Explication sourcée des conditions de réservation, d'annulation, de bagages ou d'assurance."""
    return reponses.expliquer_conditions(question)


def generer_itineraire(demande: DemandeItineraire) -> Itineraire:
    """Itinéraire jour par jour ; chaque étape porte un passage_id réellement récupéré."""
    return itineraires.generer_itineraire(demande)


def modifier_itineraire(itineraire: Itineraire, consigne: str) -> Itineraire:
    """Modifie l'itinéraire en tenant compte de la consigne (« Ajoute une journée plus calme »…)."""
    return itineraires.modifier_itineraire(itineraire, consigne)


def indexer_document(chemin: str, metadonnees: dict) -> int:
    """Indexe (ou réindexe) un seul document ; `metadonnees` suit le format d'une entrée du catalogue."""
    return indexation.indexer_fichier(Path(chemin), metadonnees)


def reindexer_tout() -> int:
    """Reconstruit tout l'index à partir du catalogue et de la table des documents."""
    return indexer.reindexer_tout()
