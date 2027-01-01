"""Calculs de budget et de frais d'annulation."""
from datetime import date
from itertools import product
from typing import Optional

from sqlalchemy.orm import Session

from db.models_voyage import Offre
from metier import ErreurMetier
from metier.disponibilites import rechercher_offres, verifier_nb_voyageurs


def montant_offre(type_offre: str, tarif_mad: float, date_debut: date, date_fin: date, nb_voyageurs: int) -> float:
    """Hébergement = tarif × nuits (chambre du groupe) ; transport et activité = tarif × voyageurs."""
    quantite = (date_fin - date_debut).days if type_offre == "hebergement" else nb_voyageurs
    return round(tarif_mad * quantite, 2)


def calculer_frais_annulation(montant_mad: float, date_debut: date, aujourd_hui: Optional[date] = None) -> dict:
    """Plus de 7 jours avant : 0 % ; de 7 jours au jour du début : 20 % ; après le début : 100 %."""
    jours_restants = (date_debut - (aujourd_hui or date.today())).days
    taux = 0 if jours_restants > 7 else 20 if jours_restants >= 0 else 100
    frais = round(montant_mad * taux / 100, 2)
    return {"jours_avant_debut": jours_restants, "taux_pourcent": taux,
            "frais_annulation_mad": frais, "montant_rembourse_mad": round(montant_mad - frais, 2)}


def calculer_budget_voyage(db: Session, references: list[str], date_debut: date, date_fin: date,
                           nb_voyageurs: int, budget_mad: Optional[float] = None) -> dict:
    """Total, coût par personne et écart (budget − total) pour une sélection d'offres."""
    verifier_nb_voyageurs(nb_voyageurs)
    if date_fin < date_debut:
        raise ErreurMetier("DATES_INVALIDES", "La date de fin est avant la date de début.")
    lignes = []
    for reference in references:
        offre = db.get(Offre, reference)
        if offre is None:
            raise ErreurMetier("PARAMETRE_INVALIDE", f"Offre inconnue : {reference}.")
        lignes.append({
            "reference": offre.reference, "type_offre": offre.type_offre, "titre": offre.titre,
            "montant_mad": montant_offre(offre.type_offre, offre.tarif_mad, date_debut, date_fin, nb_voyageurs),
        })
    total = round(sum(ligne["montant_mad"] for ligne in lignes), 2)
    ecart = None if budget_mad is None else round(budget_mad - total, 2)
    return {"lignes": lignes, "total_mad": total, "cout_par_personne_mad": round(total / nb_voyageurs, 2),
            "budget_mad": budget_mad, "ecart_mad": ecart,
            "dans_le_budget": None if ecart is None else ecart >= 0}


def proposer_ajustements(db: Session, references: list[str], date_debut: date, date_fin: date,
                         nb_voyageurs: int, budget_mad: float, aujourd_hui: Optional[date] = None) -> dict:
    """Remplacements moins chers et disponibles, puis la combinaison la moins chère."""
    actuel = calculer_budget_voyage(db, references, date_debut, date_fin, nb_voyageurs, budget_mad)
    remplacements, choix_par_ligne = [], []
    for ligne in actuel["lignes"]:
        offre = db.get(Offre, ligne["reference"])
        choix = [(ligne["montant_mad"], offre.reference)]
        for autre in rechercher_offres(db, offre.type_offre, offre.destination_id, date_debut, date_fin,
                                       nb_voyageurs, aujourd_hui=aujourd_hui):
            montant = montant_offre(offre.type_offre, autre["tarif_mad"], date_debut, date_fin, nb_voyageurs)
            if autre["disponible"] and montant < ligne["montant_mad"] and autre["reference"] not in references:
                economie = round(ligne["montant_mad"] - montant, 2)
                choix.append((montant, autre["reference"]))
                remplacements.append({
                    "remplacer": offre.reference, "par": autre["reference"], "titre": autre["titre"],
                    "economie_mad": economie,
                    "nouveau_total_mad": round(actuel["total_mad"] - economie, 2),
                    "dans_le_budget": actuel["total_mad"] - economie <= budget_mad,
                })
        choix_par_ligne.append(choix)

    # → deux activités ne doivent pas être remplacées par la même offre
    valides = [c for c in product(*choix_par_ligne) if len({ref for _, ref in c}) == len(c)]
    moins_chere = min(valides, key=lambda c: sum(montant for montant, _ in c), default=())
    total_minimal = round(sum(montant for montant, _ in moins_chere), 2)
    return {
        "actuel": actuel,
        "remplacements": sorted(remplacements, key=lambda r: -r["economie_mad"]),
        "combinaison_moins_chere": {"references": [ref for _, ref in moins_chere], "total_mad": total_minimal},
        "budget_atteignable": total_minimal <= budget_mad,
        "ecart_minimal_mad": max(0, round(total_minimal - budget_mad, 2)),   # → ce qu'il manque dans le meilleur cas
    }
