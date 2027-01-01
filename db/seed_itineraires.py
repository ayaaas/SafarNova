"""Itinéraires de démonstration (partie A) : python -m db.seed_itineraires

À lancer après db.seed_voyage, qui efface les itinéraires. Donne un programme jour par jour à quelques voyages,
pour que le tableau de bord et les dossiers ne soient pas vides au début de la démo.

Les étapes ne sont pas écrites à la main. Le script choisit des lieux des guides par leur passage_id, puis passe
par le même validateur que l'assistant (rag.itineraire.construire_itineraire) et le même enregistrement que l'API
(metier.voyages.enregistrer_itineraire) : lieu, durée, prix indicatif et source viennent donc du guide, et les
préférences du voyageur sont respectées (étapes par jour selon le rythme, pas de lieu « difficile » en cas de
mobilité réduite). Aucun appel au modèle : seul l'index Chroma est lu (python -m rag.indexer s'il n'existe pas).

Le « Week-end à Marrakech » d'Anas reste vide exprès : on le remplit en direct avec l'assistant pendant la démo.
"""
from sqlalchemy import select                                                 # → requête SQLAlchemy 2

from db.database import SessionLocal                                          # → session sur la base du projet
from db.models_voyage import Preference, Voyage                               # → voyage à remplir, préférences de son voyageur
from metier.voyages import enregistrer_itineraire                             # → même enregistrement que PUT /api/voyages/{id}/itineraire
from rag.itineraire import AVERTISSEMENT_PMR, AVERTISSEMENT_PRIX, MAX_ETAPES, construire_itineraire
from rag.prompts import EtapeModele, JourModele, PlanModele                   # → même forme que le plan renvoyé par le modèle
from rag.recherche import obtenir_passages                                    # → relit les passages par identifiant
from shared.schemas import Itineraire

# id du voyage (db.seed_voyage) → destination → un jour par ligne : (passage du guide, activité)
PROGRAMMES: dict[int, dict[str, list[list[tuple[str, str]]]]] = {
    1: {  # Anas, « Lisbonne — 4 jours » : architecture et gastronomie, rythme modéré (3 étapes par jour au plus)
        "lisbonne": [
            [("guide-lisbonne-torre-de-belem", "Visite de la tour"),
             ("guide-lisbonne-mosteiro-dos-jeronimos", "Cloître et église"),
             ("guide-lisbonne-pasteis-de-belem", "Pause pâtisserie")],
            [("guide-lisbonne-tramway-28", "Trajet en tram jusqu'à l'Alfama"),
             ("guide-lisbonne-castelo-de-sao-jorge", "Remparts et vue"),
             ("guide-lisbonne-se-de-lisboa", "Visite de la cathédrale")],
            [("guide-lisbonne-museu-nacional-do-azulejo", "Visite du musée"),
             ("guide-lisbonne-time-out-market", "Déjeuner"),
             ("guide-lisbonne-miradouro-de-sao-pedro-de-alcantara", "Coucher de soleil")],
            [("guide-lisbonne-maat-musee-d-art-d-architecture-et-de-technologie", "Visite du musée"),
             ("guide-lisbonne-lx-factory", "Balade et boutiques")],
        ],
    },
    2: {  # Hind, « Agadir — 3 nuits » : plage et détente, rythme calme (2 étapes par jour au plus)
        "agadir": [
            [("guide-agadir-plage-d-agadir", "Matinée à la plage"),
             ("guide-agadir-marina-d-agadir", "Promenade sur les quais")],
            [("guide-agadir-kasbah-d-agadir-oufella", "Montée à la kasbah"),
             ("guide-agadir-port-de-peche-et-grillades-de-poisson", "Déjeuner de poisson grillé")],
            [("guide-agadir-souk-el-had", "Balade au souk"),
             ("guide-agadir-crocoparc", "Visite du parc")],
            [("guide-agadir-vallee-du-paradis", "Excursion dans l'arrière-pays")],
        ],
    },
    3: {  # Famille Bennani, « Fès et Chefchaouen en famille » : rythme calme, mobilité réduite (pas de lieu « difficile »)
        "fes": [
            [("guide-fes-bab-boujloud", "Entrée dans la médina"),
             ("guide-fes-medersa-bou-inania", "Visite de la medersa")],
            [("guide-fes-musee-batha", "Visite du musée"),
             ("guide-fes-jardin-jnan-sbil", "Promenade au jardin")],
            [("guide-fes-dar-el-makhzen-les-portes-du-palais-royal", "Les portes du palais"),
             ("guide-fes-potiers-et-zelligeurs-d-ain-nokbi", "Visite d'un atelier")],
        ],
        "chefchaouen": [
            [("guide-chefchaouen-bab-el-ain", "Entrée dans la médina bleue"),
             ("guide-chefchaouen-place-outa-el-hammam", "Découverte de la place")],
            [("guide-chefchaouen-kasbah-et-musee-ethnographique", "Visite de la kasbah"),
             ("guide-chefchaouen-ras-el-ma", "Balade à la source")],
        ],
    },
    9: {  # Omar, « Tanger et le détroit » : histoire et musées, rythme modéré, mobilité réduite
        "tanger": [
            [("guide-tanger-grand-socco-et-petit-socco", "Balade dans la médina"),
             ("guide-tanger-musee-de-la-legation-americaine", "Visite du musée")],
            [("guide-tanger-musee-de-la-kasbah", "Visite du musée"),
             ("guide-tanger-cap-spartel-et-grottes-d-hercule", "Excursion sur la côte")],
            [("guide-tanger-gare-de-tanger-ville-et-train-al-boraq", "Départ en train Al Boraq")],
        ],
    },
}


def programme(destination: str, jours: list[list[tuple[str, str]]], preference: Preference | None) -> Itineraire:
    """Plan choisi ici → itinéraire validé, exactement comme un plan proposé par le modèle."""
    ids = [passage_id for jour in jours for passage_id, _ in jour]
    lieux = obtenir_passages(ids)                                             # → passages actifs de l'index, dans cet ordre
    manquants = sorted(set(ids) - {p.id for p in lieux})
    if manquants:
        raise SystemExit(f"Passages absents de l'index : {', '.join(manquants)}.\n"
                         "Indexez d'abord le corpus : python -m rag.indexer")
    numero = {p.id: i for i, p in enumerate(lieux, start=1)}                  # → le plan cite les lieux par numéro
    plan = PlanModele(jours=[
        JourModele(jour=n, etapes=[EtapeModele(numero=numero[pid], activite=activite) for pid, activite in jour])
        for n, jour in enumerate(jours, start=1)])
    rythme = preference.rythme if preference else "modere"
    pmr = bool(preference and preference.mobilite_reduite)
    itineraire = construire_itineraire(plan, lieux, destination, MAX_ETAPES[rythme], nb_jours=len(jours),
                                       exclure_difficile=pmr,
                                       avertissements=[AVERTISSEMENT_PRIX] + ([AVERTISSEMENT_PMR] if pmr else []))
    gardees = sum(len(j.etapes) for j in itineraire.jours)
    if gardees != len(ids):                                                   # → le validateur a retiré une étape : programme à corriger
        raise SystemExit(f"{destination} : {len(ids) - gardees} étape(s) refusée(s) par le validateur "
                         "(rythme ou accessibilité du voyageur).")
    return itineraire


def remplir(db) -> dict[str, int]:
    resultat = {}
    for voyage_id, villes in PROGRAMMES.items():
        voyage = db.get(Voyage, voyage_id)
        if voyage is None:
            raise SystemExit(f"Voyage {voyage_id} introuvable : lancez d'abord python -m db.seed_voyage")
        preference = db.scalar(select(Preference).where(Preference.voyageur_id == voyage.voyageur_id))
        for destination, jours in villes.items():
            enregistrer_itineraire(db, voyage, programme(destination, jours, preference))
            resultat[f"{voyage.titre} · {destination}"] = len(jours)
    return resultat


if __name__ == "__main__":
    with SessionLocal() as session:
        for titre, nb_jours in remplir(session).items():
            print(f"{titre} : {nb_jours} jour(s)")
