"""Découpage des documents en fragments : une section du corpus = un fragment.

Une section commence par une ligne « Lieu : », « Quartier : », « Circuit : », « Section : »,
« Article N : » ou « Question : ». Tout ce qui précède la première section forme le fragment
d'introduction. Ainsi, la description, la durée et les conseils d'un lieu restent ensemble,
et chaque clause des conditions forme un fragment distinct.
"""
import re                                                                     # → expressions régulières
import unicodedata                                                            # → retire les accents pour fabriquer les identifiants
from dataclasses import dataclass                                             # → petite classe de données
from rag.chargement import Page                                               # → pages nettoyées produites par chargement.py
from rag.config import DESTINATIONS, NIVEAUX_PMR                              # → destinations du contrat, niveaux d'accessibilité

TITRE_SECTION = re.compile(r"^(Lieu|Quartier|Circuit|Section|Article \d+|Question) : (.+)$")  # → début de section
CHAMP = re.compile(r"^- ([^:]{1,40}?) : (.*)$")                               # → ligne de métadonnée « - Clé : valeur »
PARAGRAPHE = re.compile(r"^(Description|Conseils pratiques) : ")              # → début de paragraphe dans un guide
CLES = {                                                                      # → libellé du champ → clé de métadonnée
    "destination": "destination", "quartier": "quartier", "thème": "theme",
    "durée de visite": "duree", "accessibilité pmr": "accessibilite_pmr", "public": "public",
    "saison idéale": "saison", "prix indicatif": "prix_indicatif",
}
CHAMPS_NON_VECTORISES = {"destination", "duree", "saison", "prix_indicatif"}  # → peu utiles au sens : gardés hors de l'embedding


@dataclass
class Fragment:
    id: str                                                                   # → passage_id stable : <document_id>-<titre-sans-accents>
    texte: str                                                                # → texte complet, montré au modèle et cité
    texte_vectorise: str                                                      # → texte condensé, transformé en embedding
    metadonnees: dict                                                         # → valeurs simples (str, int, float, bool) pour Chroma


def slug(texte: str) -> str:
    """« Torre de Belém » → « torre-de-belem »."""
    sans_accents = unicodedata.normalize("NFKD", texte).encode("ascii", "ignore").decode()  # → é → e, ç → c
    return re.sub(r"[^a-z0-9]+", "-", sans_accents.lower()).strip("-")       # → tout le reste devient un tiret


def extraire_prix(valeur: str) -> float:
    """« 190 MAD (cloître…) » → 190.0 ; -1 si aucun prix n'est indiqué."""
    trouve = re.search(r"(\d[\d ]*)\s*MAD", valeur)                           # → nombre suivi de « MAD »
    return float(trouve.group(1).replace(" ", "")) if trouve else -1.0


def decouper(pages: list[Page], doc: dict) -> list[Fragment]:
    """Transforme les pages d'un document en fragments, avec les métadonnées de `doc` (entrée du catalogue)."""
    premiere_page = pages[0].numero if pages else None
    sections = [{"type": "introduction", "titre": doc["titre"], "libelle": doc["titre"],  # → tout ce qui précède la 1re section
                 "page": premiere_page, "lignes": [], "champs": {}}]
    for page in pages:
        for ligne in page.lignes:
            courante = sections[-1]
            titre = TITRE_SECTION.match(ligne)
            if titre:                                                         # → une nouvelle section commence
                sections.append({"type": titre.group(1).split()[0].lower(),  # → « Article 7 » → « article »
                                 "titre": titre.group(2), "libelle": ligne,
                                 "page": page.numero, "lignes": [ligne], "champs": {}})
                continue
            champ = CHAMP.match(ligne)
            if champ:                                                         # → ligne de métadonnée
                cle = CLES.get(champ.group(1).strip().lower())
                courante["lignes"].append(ligne)
                courante["dernier_champ"] = cle                               # → pour rattacher une suite de ligne (PDF)
                if cle:
                    courante["champs"][cle] = champ.group(2).strip()
                continue
            if page.continuation and courante["lignes"] and not PARAGRAPHE.match(ligne):
                courante["lignes"][-1] += " " + ligne                         # → ligne coupée par la mise en page du PDF
                cle = courante.get("dernier_champ")
                if cle and courante["lignes"][-1].startswith("- "):           # → la suite appartient au dernier champ
                    courante["champs"][cle] = CHAMP.match(courante["lignes"][-1]).group(2).strip()
                continue
            courante["lignes"].append(ligne)                                  # → nouveau paragraphe
            courante["dernier_champ"] = None

    fragments, ids_vus = [], set()
    for section in sections:
        if not section["lignes"]:
            continue                                                          # → introduction vide : rien à indexer
        base = f"{doc['document_id']}-{slug(section['titre']) if section['type'] != 'introduction' else 'introduction'}"
        identifiant, n = base, 2
        while identifiant in ids_vus:                                         # → deux sections au même titre : suffixe -2, -3…
            identifiant, n = f"{base}-{n}", n + 1
        ids_vus.add(identifiant)
        fragments.append(construire_fragment(identifiant, section, doc))
    return fragments


def construire_fragment(identifiant: str, section: dict, doc: dict) -> Fragment:
    champs = section["champs"]
    destination = champs.get("destination") or doc.get("destination") or "toutes"  # → champ de la section, sinon du document
    destinations = [d.strip() for d in destination.split(",")]
    texte_pmr = champs.get("accessibilite_pmr", "")
    niveau = texte_pmr.split()[0].lower() if texte_pmr else ""                # → 1er mot : bonne / partielle / difficile
    metadonnees = {
        "document_id": doc["document_id"],
        "titre_document": doc["titre"],
        "type_doc": doc.get("type_doc", ""),
        "version": int(doc.get("version", 1)),
        "date_maj": str(doc.get("date_maj", "")),
        "actif": bool(doc.get("actif", True)),                                # → False = version obsolète, exclue à la recherche
        "type_section": section["type"],                                      # → lieu, quartier, circuit, section, article, question…
        "section": section["libelle"],                                        # → « Lieu : Torre de Belém » (affiché comme source)
        "page": section["page"] if section["page"] is not None else -1,       # → Chroma refuse None : -1 = pas de page
        "destination": destination,
        "theme": champs.get("theme", doc.get("theme", "")),
        "quartier": champs.get("quartier", ""),
        "duree": champs.get("duree", ""),
        "public": champs.get("public", ""),
        "saison": champs.get("saison", ""),
        "accessibilite_pmr": niveau,
        "pmr_score": NIVEAUX_PMR.get(niveau, -1),                             # → 2 bonne, 1 partielle, 0 difficile, -1 non précisé
        "prix_indicatif_mad": extraire_prix(champs.get("prix_indicatif", "")),
    }
    for d in DESTINATIONS:                                                    # → un booléen par destination : filtre simple dans Chroma
        metadonnees[f"dest_{d}"] = "toutes" in destinations or d in destinations
    lignes_vectorisees = [l for l in section["lignes"]                        # → retire durée, saison, prix… de l'embedding
                          if not (CHAMP.match(l) and CLES.get(CHAMP.match(l).group(1).strip().lower()) in CHAMPS_NON_VECTORISES)]
    return Fragment(
        id=identifiant,
        texte="\n".join(section["lignes"]),
        texte_vectorise="\n".join([doc["titre"], *lignes_vectorisees]),      # → le titre du document aide (« Guide de Fès »)
        metadonnees=metadonnees,
    )
