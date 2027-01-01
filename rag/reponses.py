"""Réponses sourcées : question générale, suggestion de destinations, explication des conditions.

Le modèle cite des numéros de passages ; seules les sources qui correspondent à un passage réellement
récupéré sont gardées. Sans source valide, la réponse devient « information absente » : rien n'est inventé.
"""
from rag import llm                                                           # → appel du modèle (remplaçable dans les tests)
from rag.contexte import (detecter_destinations, formater_contexte, formater_valeurs, parle_de_meteo,
                          MOTS_METEO)                                         # → préparation du contexte
from rag.prompts import PROMPT_CONDITIONS, PROMPT_QUESTION, PROMPT_SUGGESTION_DESTINATION, ReponseModele
from rag.recherche import rechercher                                          # → recherche filtrée (versions inactives exclues)
from shared.schemas import Passage, ReponseSourcee                            # → types du contrat

MESSAGE_ABSENT = "Je n'ai pas trouvé cette information dans les documents de l'agence Safarnova, je préfère donc ne pas répondre au hasard."


def reponse_absente(question: str, piste: str = "") -> ReponseSourcee:
    """Réponse standard quand le corpus ne contient pas l'information."""
    piste = piste.strip() or ("un service météorologique" if parle_de_meteo(question) else "")
    texte = MESSAGE_ABSENT + (f" Pour cette question, consultez plutôt {piste.rstrip('.')}." if piste else "")
    return ReponseSourcee(reponse=texte, sources=[], information_trouvee=False)


def repondre_avec(prompt, variables: dict, question: str, passages: list[Passage]) -> ReponseSourcee:
    """Envoie les passages numérotés au modèle et ne garde que les sources qu'il cite et qui existent."""
    if not passages:
        return reponse_absente(question)                                      # → rien trouvé : aucun appel au modèle
    messages = prompt.format_messages(contexte=formater_contexte(passages), **variables)
    sortie = llm.generer_structure(messages, ReponseModele)
    sources = []
    for numero in sortie.sources:
        if 1 <= numero <= len(passages) and passages[numero - 1].source not in sources:
            sources.append(passages[numero - 1].source)                       # → numéro valide → vraie source
    if sortie.information_trouvee and sources and sortie.reponse.strip():
        return ReponseSourcee(reponse=sortie.reponse.strip(), sources=sources, information_trouvee=True)
    return reponse_absente(question, sortie.piste)                            # → pas de source valide = pas de réponse


def repondre_question(question: str, profil: dict | None = None) -> ReponseSourcee:
    destinations = detecter_destinations(question)
    filtres = {"destination": destinations[0]} if len(destinations) == 1 else {}  # → limite la recherche à la ville citée
    passages = rechercher(question, filtres, k=6)
    if parle_de_meteo(question) and not any(MOTS_METEO.search(p.texte) for p in passages):
        return reponse_absente(question)                                      # → garde-fou : le corpus ne contient aucune prévision
    return repondre_avec(PROMPT_QUESTION, {"question": question, "profil": formater_valeurs(profil)},
                         question, passages)


def suggerer_destinations(envie: str, preferences: dict | None = None) -> ReponseSourcee:
    preferences = preferences or {}
    interets = preferences.get("centres_interet", [])
    passages = rechercher(f"{envie} {' '.join(interets)}",
                          {"type_doc": ["guide_destination", "guide_thematique"]}, k=8)
    variables = {
        "envie": envie,
        "budget": f"{preferences['budget_mad']} MAD" if preferences.get("budget_mad") else "non précisé",
        "duree": f"{preferences['duree_jours']} jours" if preferences.get("duree_jours") else "non précisée",
        "rythme": preferences.get("rythme", "non précisé"),
        "mobilite": "oui" if preferences.get("mobilite_reduite") else "non",
        "groupe": preferences.get("composition_groupe", "non précisé"),
        "interets": ", ".join(interets) or "non précisés",
    }
    return repondre_avec(PROMPT_SUGGESTION_DESTINATION, variables, envie, passages)


def expliquer_conditions(question: str) -> ReponseSourcee:
    passages = rechercher(question, {"type_doc": ["conditions", "pratique"]}, k=5)  # → conditions de vente et FAQ
    return repondre_avec(PROMPT_CONDITIONS, {"question": question}, question, passages)
