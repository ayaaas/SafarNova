"""Journal de l'agent : une ligne par appel d'outil, et un résumé court du résultat."""
from sqlalchemy.orm import Session

from db.models_agent import JournalAgent


def mad(montant: float) -> str:
    return f"{montant:,.0f} MAD".replace(",", " ")


def enregistrer(db: Session, utilisateur_id: int, conversation_id: int, outil: str, parametres: dict,
                resume: str, statut: str) -> None:
    """statut : succes | erreur | en_attente (écriture proposée) | refuse (écriture refusée par le voyageur)."""
    db.add(JournalAgent(utilisateur_id=utilisateur_id, conversation_id=conversation_id, outil=outil,
                        parametres=parametres, resume_resultat=resume, statut=statut))
    db.commit()                                                 # → immédiat : la base n'est jamais verrouillée pendant un appel MCP


def resumer(outil: str, resultat: dict) -> str:
    """Affiché au voyageur et à l'admin, et relu par l'agent aux messages suivants (il y retrouve les références)."""
    if not resultat.get("ok"):
        erreur = resultat.get("erreur", {})
        return f"{erreur.get('code', 'ERREUR')} : {erreur.get('message', '')}"
    if outil == "rechercher_offres":
        offres = resultat["offres"]
        details = [f"{o['reference']} {o['titre']} à {mad(o['tarif_mad'])}/{o['unite']}"
                   + ("" if o["disponible"] else " (complet)") for o in offres[:6]]
        return f"{len(offres)} offre(s) trouvée(s)" + (" : " + " ; ".join(details) if details else "")
    if outil == "consulter_voyages":
        if "reservations" in resultat:
            lignes = [f"{r['reference']} {r['titre']} ({r['statut']})" for r in resultat["reservations"][:8]]
            return f"{len(resultat['reservations'])} réservation(s)" + (" : " + " ; ".join(lignes) if lignes else "")
        if "voyages" in resultat:
            lignes = [f"n° {v['id']} {v['titre']} ({v['date_debut']} au {v['date_fin']})" for v in resultat["voyages"][:8]]
            return f"{len(resultat['voyages'])} voyage(s)" + (" : " + " ; ".join(lignes) if lignes else "")
        return "Préférences lues"
    if outil == "calculer_budget_voyage":
        ecart = resultat["ecart_mad"]
        suite = "" if ecart is None else f", {'reste' if ecart >= 0 else 'dépassement de'} {mad(abs(ecart))}"
        return f"Total {mad(resultat['total_mad'])}{suite}"
    if outil == "calculer_frais_annulation":
        return f"Frais de {mad(resultat['frais_annulation_mad'])} pour {resultat['reference']}"
    if "programme" in resultat:
        return f"Itinéraire de {len(resultat['programme'])} jour(s) pour {resultat['destination']}"
    if "information_trouvee" in resultat:
        return "Réponse trouvée dans les documents" if resultat["information_trouvee"] else "Absent des documents"
    return "Terminé"
