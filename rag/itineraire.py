"""Itinéraires sourcés, en deux étapes.

1. Récupération : les lieux candidats sont cherchés dans les guides (destination, centres d'intérêt,
   accessibilité si besoin).
2. Ordonnancement : le modèle répartit ces lieux par jour en ne citant que leurs numéros.
Un validateur reconstruit ensuite chaque étape à partir du vrai passage : lieu, durée, prix indicatif,
passage_id et source viennent du guide, jamais du modèle. Les numéros inconnus ou répétés sont supprimés.
Si le modèle oublie des jours, ils sont complétés avec les autres lieux récupérés, regroupés par quartier.
"""
from rag import llm                                                           # → appel du modèle (remplaçable dans les tests)
from rag.config import DESTINATIONS                                           # → destinations du catalogue
from rag.contexte import NOMS, champs_du_texte, formater_lieux, niveau_pmr    # → préparation des lieux candidats
from rag.decoupage import extraire_prix                                       # → « 90 MAD » → 90.0
from rag.prompts import PROMPT_ITINERAIRE, PROMPT_MODIFICATION_ITINERAIRE, PlanModele
from rag.recherche import obtenir_passages, rechercher                        # → recherche filtrée et lecture par identifiant
from shared.schemas import DemandeItineraire, Etape, Itineraire, JourItineraire, Passage

MAX_ETAPES = {"calme": 2, "modere": 3, "soutenu": 4}                          # → étapes par jour selon le rythme
RYTHMES = {"calme": "calme", "modere": "modéré", "soutenu": "soutenu"}         # → libellé affiché dans le prompt
MAX_ETAPES_MODIFICATION = 4
MOTS_MOBILITE = ("mobilité", "fauteuil", "pmr", "marche difficilement", "marche mal", "accessible")
AVERTISSEMENT_PRIX = ("Les coûts estimés sont les prix indicatifs des guides, pas des tarifs réservables : "
                      "les offres et les disponibilités sont celles de l'agence.")
AVERTISSEMENT_PMR = "L'accessibilité est indiquée à titre indicatif : vérifiez-la auprès de chaque site."


def candidats(demande: DemandeItineraire) -> list[Passage]:
    """Lieux de la destination les plus proches des centres d'intérêt (sans lieu « difficile » si mobilité réduite)."""
    filtres = {"destination": demande.destination, "type_section": "lieu"}
    if demande.mobilite_reduite:
        filtres["pmr_min"] = "partielle"                                     # → exclut les lieux notés « difficile »
    k = min(30, demande.nb_jours * MAX_ETAPES[demande.rythme] + 6)            # → un peu plus que nécessaire, pour choisir
    nom = NOMS[demande.destination]
    requetes = [f"{' '.join(demande.centres_interet)} à {nom}" if demande.centres_interet else f"incontournables de {nom}",
                f"visites incontournables de {nom}"]                          # → intérêts du voyageur, puis lieux phares
    trouves, vus = [], set()
    for requete in requetes:
        for passage in rechercher(requete, filtres, k):
            if passage.id not in vus:
                vus.add(passage.id)
                trouves.append(passage)
    return trouves[:30]


def vers_etape(passage: Passage, activite: str, ordre: int) -> Etape:
    """Étape reconstruite à partir du vrai passage : lieu, durée, prix et source viennent du guide."""
    champs = champs_du_texte(passage.texte)                                   # → lignes « - Clé : valeur » du guide
    prix = extraire_prix(champs.get("prix_indicatif", ""))
    return Etape(
        ordre=ordre,
        lieu=passage.source.section.split(" : ", 1)[-1],                      # → « Lieu : Torre de Belém » → « Torre de Belém »
        activite=activite.strip() or "Visite",
        duree=champs.get("duree") or "non précisée",
        cout_estime_mad=prix if prix >= 0 else None,
        passage_id=passage.id,                                                # → existe forcément : vient de la liste récupérée
        source=passage.source,
    )


def activite_par_defaut(passage: Passage) -> str:
    theme = champs_du_texte(passage.texte).get("theme", "")
    return "Repas" if "restaurant" in theme or "gastronomie" in theme else "Visite"


def completer_jours(jours: list[JourItineraire], lieux: list[Passage], nb_jours: int, max_etapes: int,
                    deja_utilises: set[str], exclure_difficile: bool) -> int:
    """Ajoute les jours que le modèle a oubliés, avec les lieux récupérés restants regroupés par quartier.
    Renvoie le nombre de jours ajoutés."""
    restants = [p for p in lieux if p.id not in deja_utilises
                and not (exclure_difficile and niveau_pmr(p) == "difficile")]
    par_quartier: dict[str, list[Passage]] = {}
    for passage in restants:                                                  # → garde l'ordre de pertinence de la recherche
        par_quartier.setdefault(champs_du_texte(passage.texte).get("quartier", ""), []).append(passage)
    file = [p for groupe in par_quartier.values() for p in groupe]            # → lieux voisins à la suite
    ajoutes = 0
    while len(jours) < nb_jours and file:
        lot, file = file[:max_etapes], file[max_etapes:]
        jours.append(JourItineraire(jour=len(jours) + 1, etapes=[
            vers_etape(p, activite_par_defaut(p), ordre) for ordre, p in enumerate(lot, start=1)]))
        ajoutes += 1
    return ajoutes


def construire_itineraire(plan: PlanModele, lieux: list[Passage], destination: str, max_etapes: int,
                          nb_jours: int | None = None, exclure_difficile: bool = False,
                          avertissements: list[str] | None = None) -> Itineraire:
    """Validateur : ne garde que des étapes rattachées à un passage récupéré, puis renumérote."""
    jours, deja_utilises, retirees = [], set(), 0
    for jour in sorted(plan.jours, key=lambda j: j.jour):
        etapes = []
        for choix in jour.etapes:
            valide = 1 <= choix.numero <= len(lieux) and lieux[choix.numero - 1].id not in deja_utilises
            if valide and exclure_difficile and niveau_pmr(lieux[choix.numero - 1]) == "difficile":
                valide = False                                                # → lieu inaccessible pour ce voyageur
            if not valide or len(etapes) >= max_etapes:
                retirees += 1                                                 # → numéro inventé, répété ou journée trop chargée
                continue
            passage = lieux[choix.numero - 1]
            deja_utilises.add(passage.id)
            etapes.append(vers_etape(passage, choix.activite, len(etapes) + 1))
        if etapes:
            jours.append(JourItineraire(jour=len(jours) + 1, etapes=etapes))  # → jours renumérotés 1, 2, 3…
    limite = nb_jours or 14                                                   # → DemandeItineraire limite à 14 jours
    retirees += sum(len(j.etapes) for j in jours[limite:])
    jours = jours[:limite]
    notes = list(avertissements or [])
    if retirees:
        notes.append(f"{retirees} étape(s) sans source valide ou en trop ont été retirées du programme.")
    if nb_jours and len(jours) < nb_jours:
        premier = len(jours) + 1
        ajoutes = completer_jours(jours, lieux, nb_jours, max_etapes,
                                  {e.passage_id for j in jours for e in j.etapes}, exclure_difficile)
        if ajoutes:
            dernier = premier + ajoutes - 1
            plage = f"Le jour {premier} a été complété" if ajoutes == 1 else f"Les jours {premier} à {dernier} ont été complétés"
            notes.append(f"{plage} automatiquement avec les autres lieux du guide trouvés pour cette demande, "
                         "regroupés par quartier.")
    if nb_jours and len(jours) < nb_jours:
        notes.append(f"Le programme ne couvre que {len(jours)} jour(s) sur {nb_jours} : "
                     "les guides ne contiennent pas assez de lieux adaptés.")
    return Itineraire(destination=destination, jours=jours, avertissements=notes)


def generer_itineraire(demande: DemandeItineraire) -> Itineraire:
    if demande.destination not in DESTINATIONS:
        return Itineraire(destination=demande.destination, jours=[],
                          avertissements=["Cette destination n'est pas couverte par les guides de l'agence : "
                                          "aucun itinéraire sourcé n'est possible."])
    lieux = candidats(demande)
    if not lieux:
        return Itineraire(destination=demande.destination, jours=[],
                          avertissements=["Aucun lieu adapté à cette demande n'a été trouvé dans les guides."])
    messages = PROMPT_ITINERAIRE.format_messages(
        nb_jours=demande.nb_jours, destination=NOMS[demande.destination],
        groupe=demande.composition_groupe or "non précisé",
        interets=", ".join(demande.centres_interet) or "découverte générale",
        rythme=RYTHMES[demande.rythme], max_etapes=MAX_ETAPES[demande.rythme],
        mobilite="oui" if demande.mobilite_reduite else "non",
        lieux=formater_lieux(lieux),
    )
    plan = llm.generer_structure(messages, PlanModele)
    base = [AVERTISSEMENT_PRIX] + ([AVERTISSEMENT_PMR] if demande.mobilite_reduite else [])
    return construire_itineraire(plan, lieux, demande.destination, MAX_ETAPES[demande.rythme],
                                 nb_jours=demande.nb_jours, exclure_difficile=demande.mobilite_reduite,
                                 avertissements=base)


def modifier_itineraire(itineraire: Itineraire, consigne: str) -> Itineraire:
    """Modifie l'itinéraire existant (« Ajoute une journée plus calme », « allège pour mon père »)."""
    destination = itineraire.destination
    mobilite = any(mot in consigne.lower() for mot in MOTS_MOBILITE)          # → la consigne évoque une mobilité réduite
    actuels = obtenir_passages([e.passage_id for j in itineraire.jours for e in j.etapes])  # → lieux déjà au programme
    nouveaux = []
    if destination in DESTINATIONS:
        filtres = {"destination": destination, "type_section": "lieu"}
        if mobilite:
            filtres["pmr_min"] = "partielle"
        nouveaux = rechercher(f"{consigne} {NOMS[destination]}", filtres, k=15)
    ids = {p.id for p in actuels}
    lieux = actuels + [p for p in nouveaux if p.id not in ids]                # → lieux actuels d'abord, puis nouveaux
    if not lieux:
        return itineraire.model_copy(update={"avertissements": itineraire.avertissements +
                                             ["Aucun lieu des guides ne permet d'appliquer cette modification."]})
    numeros = {p.id: n for n, p in enumerate(lieux, start=1)}
    plan_actuel = "\n".join(
        f"Jour {j.jour} : " + ", ".join(f"[{numeros[e.passage_id]}] {e.lieu} ({e.activite})"
                                        for e in j.etapes if e.passage_id in numeros)
        for j in itineraire.jours) or "(vide)"
    messages = PROMPT_MODIFICATION_ITINERAIRE.format_messages(
        destination=NOMS.get(destination, destination), plan_actuel=plan_actuel,
        consigne=consigne, lieux=formater_lieux(lieux))
    plan = llm.generer_structure(messages, PlanModele)
    base = [AVERTISSEMENT_PRIX] + ([AVERTISSEMENT_PMR] if mobilite else [])
    return construire_itineraire(plan, lieux, destination, MAX_ETAPES_MODIFICATION,
                                 exclure_difficile=mobilite, avertissements=base)
