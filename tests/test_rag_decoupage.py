"""Tests du chargement et du découpage (sans base vectorielle ni modèle). Lancer : python -m pytest tests/test_rag_decoupage.py"""
import json                                                                   # → lecture du catalogue
from rag.chargement import charger                                            # → texte nettoyé par page
from rag.config import CATALOGUE, CORPUS_DIR                                  # → emplacement du corpus
from rag.decoupage import decouper                                            # → fonction testée

CATALOGUE_DOCS = {d["document_id"]: d for d in json.loads(CATALOGUE.read_text(encoding="utf-8"))}


def fragments_de(document_id):
    doc = CATALOGUE_DOCS[document_id]
    return {f.id: f for f in decouper(charger(CORPUS_DIR / doc["fichier"]), doc)}


def test_guide_pdf_decoupe_par_lieu_avec_page():
    fragments = fragments_de("guide-lisbonne")
    assert len(fragments) == 29                                               # → introduction + 6 quartiers + 22 lieux
    belem = fragments["guide-lisbonne-torre-de-belem"]                        # → passage_id stable et prévisible
    assert belem.metadonnees["page"] == 4                                     # → page réelle du PDF
    assert belem.metadonnees["type_section"] == "lieu"
    assert belem.metadonnees["quartier"] == "Belém"
    assert belem.metadonnees["accessibilite_pmr"] == "difficile"
    assert belem.metadonnees["prix_indicatif_mad"] == 90.0
    assert belem.metadonnees["dest_lisbonne"] and not belem.metadonnees["dest_fes"]


def test_description_duree_et_conseils_restent_ensemble():
    texte = fragments_de("guide-lisbonne")["guide-lisbonne-torre-de-belem"].texte
    assert "Durée de visite : 1 h" in texte and "Description :" in texte and "Conseils pratiques :" in texte


def test_ligne_coupee_du_pdf_recollee_a_son_champ():
    meta = fragments_de("guide-lisbonne")["guide-lisbonne-torre-de-belem"].metadonnees
    texte = fragments_de("guide-lisbonne")["guide-lisbonne-torre-de-belem"].texte
    assert "- Accessibilité PMR : difficile (escalier en colimaçon étroit, aucun ascenseur à l'intérieur ; abords et jardins accessibles)" in texte
    assert meta["accessibilite_pmr"] == "difficile"


def test_pied_de_page_retire():
    assert all("· page" not in f.texte for f in fragments_de("guide-lisbonne").values())


def test_conditions_decoupees_par_article():
    fragments = fragments_de("conditions-reservation-v2")
    article = fragments["conditions-reservation-v2-annulation-par-le-voyageur"]
    assert "20 %" in article.texte and "540 MAD" in article.texte
    assert article.metadonnees["page"] == -1                                  # → un fichier Markdown n'a pas de page
    assert all(article.metadonnees[f"dest_{d}"] for d in ("lisbonne", "fes", "agadir"))  # → « toutes » les destinations


def test_docx_decoupe_par_section():
    fragments = fragments_de("guide-accessibilite")
    lisbonne = fragments["guide-accessibilite-lisbonne-quartiers-adaptes"]
    assert lisbonne.metadonnees["dest_lisbonne"] and not lisbonne.metadonnees["dest_marrakech"]
    assert "Parque das Nações" in lisbonne.texte


def test_version_obsolete_marquee_inactive():
    article = next(iter(fragments_de("conditions-reservation-v1").values()))
    assert article.metadonnees["actif"] is False


def test_identifiants_uniques_sur_tout_le_corpus():
    ids = [i for doc_id in CATALOGUE_DOCS for i in fragments_de(doc_id)]
    assert len(ids) == len(set(ids))


def test_texte_vectorise_sans_prix_ni_duree():
    fragment = fragments_de("guide-fes")["guide-fes-tanneries-chouara"]
    assert fragment.texte_vectorise.startswith("Guide de Fès")               # → le titre du document aide la recherche
    assert "Prix indicatif" not in fragment.texte_vectorise and "Prix indicatif" in fragment.texte
