"""Bouchon du RAG (contrat : plan, section 3.3), utilisé tant que USE_RAG_STUB=true.

Mêmes fonctions que rag/api.py de la partie A, avec des données fictives : aucun appel réseau ni modèle.
"""
import re

from shared.schemas import DemandeItineraire, Etape, Itineraire, JourItineraire, Passage, ReponseSourcee, Source

AVERTISSEMENT = "Données fictives du bouchon : le vrai guide sera utilisé après l'intégration."


def _source(section: str, page: int) -> Source:
    return Source(document_id="guide-lisbonne", titre="Guide de Lisbonne", page=page, section=section)


PASSAGES = [
    Passage(id="lisbonne-belem-001", texte="La Torre de Belém se visite en 1 h 30 environ.", destination="lisbonne",
            theme="architecture", score=0.9, source=_source("Belém", 3)),
    Passage(id="lisbonne-alfama-001", texte="Alfama est le vieux quartier de Lisbonne, aux rues en pente.",
            destination="lisbonne", theme="histoire", score=0.8, source=_source("Alfama", 5)),
]
CONDITIONS = Source(document_id="conditions-reservation", titre="Conditions de réservation et d'annulation",
                    page=1, section="Annulation")

# lieu, activité, durée, prix indicatif, section, page
LIEUX = [
    [("Torre de Belém", "Visite", "1 h 30", 60, "Belém", 3), ("Mosteiro dos Jerónimos", "Visite", "2 h", 110, "Belém", 3)],
    [("Alfama", "Promenade", "2 h", None, "Alfama", 5), ("Castelo de São Jorge", "Visite", "2 h", 160, "Alfama", 5)],
    [("Museu Nacional do Azulejo", "Visite", "1 h 30", 90, "Musées", 7), ("Praça do Comércio", "Promenade", "1 h", None, "Baixa", 8)],
    [("Chiado", "Promenade", "1 h 30", None, "Chiado", 9), ("LX Factory", "Déjeuner", "2 h", 150, "Alcântara", 10)],
]
JOUR_CALME = [("Parque Eduardo VII", "Promenade tranquille", "1 h 30", None, "Parcs", 11)]


def _jour(numero: int, lieux: list[tuple]) -> JourItineraire:
    return JourItineraire(jour=numero, etapes=[
        Etape(ordre=ordre, lieu=lieu, activite=activite, duree=duree, cout_estime_mad=prix,
              passage_id=f"lisbonne-{re.sub(r'[^a-z]+', '-', lieu.lower())}", source=_source(section, page))
        for ordre, (lieu, activite, duree, prix, section, page) in enumerate(lieux, start=1)])


def rechercher_documents(question: str, filtres: dict | None = None, k: int = 5) -> list[Passage]:
    destination = (filtres or {}).get("destination")
    return [p for p in PASSAGES if destination in (None, p.destination)][:k]


def repondre_question(question: str, profil: dict | None = None) -> ReponseSourcee:
    if re.search(r"météo|temps fera|température|pleuv", question.lower()):
        return ReponseSourcee(reponse="Cette information n'est pas dans les documents de l'agence.",
                              information_trouvee=False)
    return ReponseSourcee(reponse=" ".join(p.texte for p in PASSAGES), sources=[p.source for p in PASSAGES],
                          information_trouvee=True)


def suggerer_destinations(envie: str, preferences: dict | None = None) -> ReponseSourcee:
    return ReponseSourcee(reponse="Lisbonne convient bien à un séjour d'architecture et de gastronomie.",
                          sources=[PASSAGES[0].source], information_trouvee=True)


def expliquer_conditions(question: str) -> ReponseSourcee:
    return ReponseSourcee(reponse="Annulation gratuite à plus de 7 jours du début, 20 % ensuite, 100 % après le début.",
                          sources=[CONDITIONS], information_trouvee=True)


def generer_itineraire(demande: DemandeItineraire) -> Itineraire:
    if demande.destination != "lisbonne":
        return Itineraire(destination=demande.destination, jours=[],
                          avertissements=[AVERTISSEMENT, "Le bouchon ne connaît que Lisbonne."])
    jours = [_jour(n, lieux) for n, lieux in enumerate(LIEUX[:demande.nb_jours], start=1)]
    return Itineraire(destination="lisbonne", jours=jours, avertissements=[AVERTISSEMENT])


def modifier_itineraire(itineraire: Itineraire, consigne: str) -> Itineraire:
    """« Ajoute… » : une journée calme en plus ; toute autre consigne : une étape par jour."""
    if "ajoute" in consigne.lower():
        jours = itineraire.jours + [_jour(len(itineraire.jours) + 1, JOUR_CALME)]
    else:
        jours = [JourItineraire(jour=j.jour, etapes=j.etapes[:1]) for j in itineraire.jours]
    return itineraire.model_copy(update={"jours": jours})


def indexer_document(chemin: str, metadonnees: dict) -> int:
    return 0


def reindexer_tout() -> int:
    return 0
