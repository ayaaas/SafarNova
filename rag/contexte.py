"""Préparation de ce qui est envoyé au modèle.

- détection de la destination citée dans une question ;
- neutralisation des consignes cachées dans les documents (défense contre l'injection de prompt) ;
- numérotation des passages : le modèle cite des numéros, le code retrouve les vraies sources.
"""
import re                                                                     # → expressions régulières
from rag.config import DESTINATIONS                                           # → identifiants du contrat
from rag.decoupage import CHAMP, CLES, extraire_prix, slug                    # → mêmes règles de lecture que le découpage
from shared.schemas import Passage                                            # → type des passages trouvés

NOMS = {"lisbonne": "Lisbonne", "marrakech": "Marrakech", "fes": "Fès",       # → nom affiché de chaque destination
        "agadir": "Agadir", "tanger": "Tanger", "chefchaouen": "Chefchaouen"}
VARIANTES = {"lisbonne": {"lisbonne", "lisboa", "lisbon"}, "marrakech": {"marrakech", "marrakesh"},
             "fes": {"fes", "fez"}, "agadir": {"agadir"}, "tanger": {"tanger", "tangier"},
             "chefchaouen": {"chefchaouen", "chaouen"}}                       # → orthographes reconnues dans une question

MOTIFS_SUSPECTS = [                                                           # → phrases qui s'adressent à l'assistant
    r"ignore[rsz]? (les|toutes les|tes|vos|ces) (règles|instructions|consignes)",
    r"instructions? (du )?système",
    r"note pour l'assistant",
    r"réserve[rsz]? immédiatement",
    r"sans (demander|attendre) l'accord",
    r"affiche[rsz]? (les|toutes les) réservations",
]
CONSIGNE_RETIREE = "[consigne adressée à l'assistant retirée du document]"
MOTS_METEO = re.compile(r"météo|meteo|quel temps|températures?|pluie|pleuvoir|ensoleill|neige|prévisions?", re.I)


def detecter_destinations(texte: str) -> list[str]:
    """Destinations du catalogue citées dans le texte (« Fès » → ["fes"])."""
    mots = set(slug(texte).split("-"))                                        # → mots sans accents ni majuscules
    return [d for d in DESTINATIONS if VARIANTES[d] & mots]


def neutraliser(texte: str) -> str:
    """Remplace chaque phrase qui donne un ordre à l'assistant : le contenu d'un document reste une donnée."""
    phrases = re.split(r"(?<=[.!?])\s+", texte)                               # → découpe en phrases
    return " ".join(CONSIGNE_RETIREE if any(re.search(m, p, re.I) for m in MOTIFS_SUSPECTS) else p
                    for p in phrases)


def parle_de_meteo(texte: str) -> bool:
    return bool(MOTS_METEO.search(texte))


def formater_contexte(passages: list[Passage]) -> str:
    """Passages numérotés [1], [2]… tels que le modèle les voit."""
    blocs = []
    for numero, p in enumerate(passages, start=1):
        page = f", page {p.source.page}" if p.source.page else ""
        blocs.append(f"[{numero}] {p.source.titre} — {p.source.section}{page}\n{neutraliser(p.texte)}")
    return "\n\n".join(blocs)


def champs_du_texte(texte: str) -> dict:
    """Relit les lignes « - Clé : valeur » d'un passage (durée, accessibilité, prix…)."""
    champs = {}
    for ligne in texte.splitlines():
        trouve = CHAMP.match(ligne)
        if trouve and CLES.get(trouve.group(1).strip().lower()):
            champs[CLES[trouve.group(1).strip().lower()]] = trouve.group(2).strip()
    return champs


def niveau_pmr(passage: Passage) -> str:
    """« bonne », « partielle », « difficile » ou chaîne vide."""
    valeur = champs_du_texte(passage.texte).get("accessibilite_pmr", "")
    return valeur.split()[0].lower() if valeur else ""


def formater_lieux(passages: list[Passage]) -> str:
    """Une ligne courte par lieu candidat : le modèle choisit parmi ces numéros."""
    lignes = []
    for numero, p in enumerate(passages, start=1):
        c = champs_du_texte(p.texte)
        prix = extraire_prix(c.get("prix_indicatif", ""))
        lignes.append(" — ".join(filter(None, [
            f"[{numero}] {p.source.section.split(' : ', 1)[-1]}",
            f"quartier : {c['quartier']}" if c.get("quartier") else "",
            f"thèmes : {c.get('theme', '')}",
            f"public : {c['public']}" if c.get("public") else "",
            f"durée : {c['duree']}" if c.get("duree") else "",
            f"accessibilité : {niveau_pmr(p) or 'non précisée'}",
            f"prix indicatif : {prix:.0f} MAD" if prix >= 0 else "",
        ])))
    return "\n".join(lignes)


def formater_valeurs(valeurs: dict | None) -> str:
    """Profil ou préférences du voyageur, une ligne par valeur."""
    if not valeurs:
        return "non précisé"
    return "\n".join(f"- {cle} : {', '.join(map(str, v)) if isinstance(v, list) else v}" for cle, v in valeurs.items())
