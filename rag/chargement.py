"""Chargement des documents (PDF, DOCX, MD, TXT) et nettoyage du texte."""
import re                                                                     # → expressions régulières
from dataclasses import dataclass                                             # → petite classe de données
from pathlib import Path                                                      # → manipulation des chemins
import docx2txt                                                               # → extrait le texte d'un fichier Word
from pypdf import PdfReader                                                   # → extrait le texte d'un PDF, page par page

FORMATS = {".pdf", ".docx", ".md", ".txt"}                                    # → formats acceptés par le pipeline
PIED_DE_PAGE = re.compile(r"^.+ · page \d*$")                                 # → « Guide de Lisbonne · page 4 »
MARQUEUR_TITRE = re.compile(r"^#+\s*")                                        # → « # » et « ## » des titres Markdown


@dataclass
class Page:
    numero: int | None                                                        # → numéro de page (PDF) ; None pour les autres formats
    lignes: list[str]                                                         # → lignes nettoyées, dans l'ordre
    continuation: bool                                                        # → True si une ligne peut être la suite de la précédente (PDF)


def charger(chemin: str | Path) -> list[Page]:
    """Renvoie le texte nettoyé d'un document, page par page."""
    chemin = Path(chemin)
    extension = chemin.suffix.lower()                                         # → « .pdf », « .docx »…
    if extension == ".pdf":
        lecteur = PdfReader(str(chemin))                                      # → ouvre le PDF
        return [Page(numero, nettoyer(page.extract_text() or ""), True)       # → une Page par page du PDF
                for numero, page in enumerate(lecteur.pages, start=1)]
    if extension == ".docx":
        return [Page(None, nettoyer(docx2txt.process(str(chemin))), False)]   # → un DOCX n'a pas de pages fixes
    if extension in (".md", ".txt"):
        return [Page(None, nettoyer(chemin.read_text(encoding="utf-8")), False)]  # → texte brut
    raise ValueError(f"Format non pris en charge : {extension}")             # → refuse les autres formats


def nettoyer(texte: str) -> list[str]:
    """Supprime les pieds de page, les marqueurs Markdown et les espaces superflus."""
    lignes = []
    for brute in texte.replace("\u00a0", " ").splitlines():                   # → remplace les espaces insécables
        ligne = re.sub(r"\s+", " ", brute).strip()                            # → un seul espace entre les mots
        if not ligne or PIED_DE_PAGE.match(ligne):                            # → ignore les lignes vides et les pieds de page
            continue
        lignes.append(MARQUEUR_TITRE.sub("", ligne))                          # → « ## Lieu : X » devient « Lieu : X »
    return lignes
