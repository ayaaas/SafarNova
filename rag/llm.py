"""Appel du modèle de langage avec sortie structurée et nouvelles tentatives.

Le mode gratuit des fournisseurs renvoie parfois une erreur 429 (limite de débit) : on attend
quelques secondes et on réessaie, pour qu'un refus passager ne fasse pas échouer une démo.
Les tests remplacent `generer_structure` par une fonction factice (aucun appel réseau).
"""
import time                                                                   # → attente entre deux tentatives
from shared.llm import get_llm                                                # → modèle commun défini dans .env

ATTENTES = (5, 15, 30, 60)                                                    # → secondes d'attente avant les tentatives 2 à 5 (mode gratuit)


def est_limite_de_debit(erreur: Exception) -> bool:
    """True pour une erreur 429, quel que soit le fournisseur (Mistral, Groq, Gemini)."""
    return "429" in str(erreur) or "ratelimit" in type(erreur).__name__.lower()


def generer_structure(messages: list, schema):
    """Envoie les messages et renvoie un objet du type `schema` (modèle Pydantic) rempli par le modèle."""
    modele = get_llm().with_structured_output(schema)                         # → le modèle doit remplir le schéma (Tool Calling)
    for tentative in range(len(ATTENTES) + 1):
        try:
            resultat = modele.invoke(messages)
            if resultat is None:                                              # → le modèle n'a pas rempli le schéma
                raise ValueError("Le modèle n'a pas renvoyé de sortie structurée.")
            return resultat
        except Exception as erreur:
            derniere = tentative == len(ATTENTES)                             # → plus de tentative possible
            autre_erreur = not est_limite_de_debit(erreur) and tentative >= 1 # → une seule nouvelle tentative hors 429
            if derniere or autre_erreur:
                raise
            time.sleep(ATTENTES[tentative])                                   # → laisse passer la limite de débit
