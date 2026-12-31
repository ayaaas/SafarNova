"""Convertit un guide Markdown au format fixe Safarnova en PDF.

Usage (depuis la racine du dépôt) :
    python corpus/outils/md_vers_pdf.py corpus/sources/guide-lisbonne.md corpus/destinations/guide-lisbonne.pdf

Règles de mise en page, pensées pour l'extraction de texte du RAG :
- chaque section « ## Lieu : … » ou « ## Quartier : … » tient sur une seule page ;
- les titres de section s'affichent sans « ## » (« Lieu : Torre de Belém ») ;
- les lignes de champs gardent leur tiret (« - Quartier : Belém »), ce qui les distingue des titres ;
- le pied de page « <titre> · page N » est à retirer lors du nettoyage.
"""
import sys                                                                    # → lit les arguments de la ligne de commande
from pathlib import Path                                                      # → manipule les chemins de fichiers
from xml.sax.saxutils import escape                                           # → protège &, < et > (balises reportlab)
from reportlab.lib.pagesizes import A4                                        # → format de page A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet          # → styles de texte
from reportlab.lib.units import cm                                            # → unité de mesure en centimètres
from reportlab.platypus import KeepTogether, Paragraph, SimpleDocTemplate, Spacer  # → blocs de mise en page


def decouper_en_blocs(texte: str) -> list[list[str]]:
    """Renvoie l'en-tête du document puis une liste de lignes par section « ## »."""
    blocs, courant = [], []                                                   # → blocs terminés, bloc en cours
    for ligne in texte.splitlines():
        if ligne.startswith("## ") and courant:                               # → une nouvelle section commence
            blocs.append(courant)                                             # → on range la section précédente
            courant = []
        courant.append(ligne)
    if courant:
        blocs.append(courant)                                                 # → dernière section
    return blocs


def convertir(source: str, cible: str) -> None:
    styles = getSampleStyleSheet()                                            # → styles par défaut de reportlab
    style_titre = ParagraphStyle("titre", parent=styles["Title"], fontName="Helvetica-Bold")
    style_section = ParagraphStyle("section", parent=styles["Heading2"], fontName="Helvetica-Bold",
                                   spaceBefore=6, spaceAfter=4)
    style_corps = ParagraphStyle("corps", parent=styles["BodyText"], fontName="Helvetica",
                                 fontSize=10, leading=13, spaceAfter=3)
    style_champ = ParagraphStyle("champ", parent=style_corps, spaceAfter=0)  # → lignes « - Clé : valeur »

    texte = Path(source).read_text(encoding="utf-8")                          # → lit le guide Markdown
    titre_doc = next((l[2:].strip() for l in texte.splitlines() if l.startswith("# ")), Path(source).stem)

    elements = []                                                             # → contenu du PDF, dans l'ordre
    for bloc in decouper_en_blocs(texte):
        contenu = []
        for ligne in bloc:
            ligne = ligne.strip()
            if not ligne:
                continue                                                      # → ignore les lignes vides
            if ligne.startswith("# "):
                contenu.append(Paragraph(escape(ligne[2:]), style_titre))     # → titre du document
            elif ligne.startswith("## "):
                contenu.append(Paragraph(escape(ligne[3:]), style_section))   # → « Lieu : … » ou « Quartier : … »
            elif ligne.startswith("- "):
                contenu.append(Paragraph(escape(ligne), style_champ))         # → champ, tiret conservé
            else:
                contenu.append(Paragraph(escape(ligne), style_corps))         # → description, conseils, texte libre
        elements.append(KeepTogether(contenu))                                # → la section ne sera pas coupée
        elements.append(Spacer(1, 0.4 * cm))                                  # → espace entre deux sections

    def pied_de_page(canvas, doc):                                            # → numéro de page en bas
        canvas.setFont("Helvetica", 8)
        canvas.drawCentredString(A4[0] / 2, 1.2 * cm, f"{titre_doc} · page {doc.page}")

    Path(cible).parent.mkdir(parents=True, exist_ok=True)                     # → crée le dossier cible si besoin
    pdf = SimpleDocTemplate(cible, pagesize=A4, title=titre_doc, author="Safarnova",
                            leftMargin=2 * cm, rightMargin=2 * cm, topMargin=2 * cm, bottomMargin=2 * cm)
    pdf.build(elements, onFirstPage=pied_de_page, onLaterPages=pied_de_page)  # → écrit le PDF
    print(f"PDF créé : {cible}")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit("Usage : python corpus/outils/md_vers_pdf.py <guide.md> <guide.pdf>")
    convertir(sys.argv[1], sys.argv[2])
