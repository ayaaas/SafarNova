"""Documents du corpus RAG : liste, import, statut obsolète et réindexation (réservé à l'administrateur)."""
import re                                                                     # → contrôle du format de date
from datetime import date, datetime
from pathlib import Path
from typing import Literal, Optional
from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile  # → formulaire multipart (fichier + métadonnées)
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session
from backend.core.deps import exiger_role
from db.database import get_db
from db.models_documents import Document
from rag import config, indexation, indexer                                   # → indexation à la demande et réindexation complète
from rag.chargement import FORMATS                                            # → .pdf, .docx, .md, .txt
from rag.decoupage import slug                                                # → identifiant lisible à partir du titre
from shared.schemas import UtilisateurCourant

router = APIRouter(prefix="/documents", tags=["Documents du corpus"])
admin = exiger_role("admin")
TypeDoc = Literal["guide_destination", "guide_thematique", "conditions", "pratique"]
TAILLE_MAX = 20 * 1024 * 1024                                                 # → 20 Mo par fichier
DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")                                     # → AAAA-MM-JJ


class DocumentSortie(BaseModel):
    id: int
    document_id: str
    titre: str
    fichier: str
    format: str
    type_doc: str
    destination: str
    theme: str
    version: int
    date_maj: str
    actif: bool
    nb_fragments: int
    importe_le: datetime


class ModificationDocument(BaseModel):                                        # → seuls les champs envoyés sont modifiés
    actif: Optional[bool] = None                                              # → False = version obsolète, exclue de la recherche
    version: Optional[int] = Field(default=None, ge=1)
    titre: Optional[str] = Field(default=None, min_length=2)
    theme: Optional[str] = None
    date_maj: Optional[str] = Field(default=None, pattern=DATE.pattern)


class Reindexation(BaseModel):
    nb_documents: int
    nb_fragments: int


def vers_sortie(document: Document) -> DocumentSortie:
    return DocumentSortie.model_validate(document, from_attributes=True)


def chemin_du_fichier(document: Document) -> Path:
    return config.CORPUS_DIR / document.fichier                               # → fichier relatif à corpus/ (ou chemin absolu)


def chercher(db: Session, document_id: str) -> Document:
    document = db.scalar(select(Document).where(Document.document_id == document_id))
    if document is None:
        raise HTTPException(status_code=404, detail=f"Document {document_id} introuvable")
    return document


@router.get("", response_model=list[DocumentSortie])
def lister(db: Session = Depends(get_db), _: UtilisateurCourant = Depends(admin)):
    """Tous les documents connus (actifs et obsolètes), avec leur nombre de fragments indexés."""
    return [vers_sortie(d) for d in db.scalars(select(Document).order_by(Document.id))]


@router.post("", response_model=DocumentSortie, status_code=201)
def importer(
    fichier: UploadFile = File(...),
    titre: str = Form(..., min_length=2),
    type_doc: TypeDoc = Form(...),
    destination: str = Form("toutes"),
    theme: str = Form(""),
    version: int = Form(1, ge=1),
    date_maj: str = Form(""),
    document_id: Optional[str] = Form(None),
    remplace: Optional[str] = Form(None),                                     # → document_id de l'ancienne version à rendre obsolète
    db: Session = Depends(get_db),
    _: UtilisateurCourant = Depends(admin),
):
    """Enregistre le fichier dans corpus/imports/, l'indexe tout de suite et l'ajoute à la table documents."""
    extension = Path(fichier.filename or "").suffix.lower()
    if extension not in FORMATS:
        raise HTTPException(status_code=400, detail=f"Format non pris en charge : {extension or 'inconnu'} (PDF, DOCX, MD ou TXT)")
    if destination != "toutes" and destination not in config.DESTINATIONS:
        raise HTTPException(status_code=400, detail=f"Destination inconnue : {destination}")
    date_maj = date_maj or date.today().isoformat()
    if not DATE.match(date_maj):
        raise HTTPException(status_code=400, detail="La date de mise à jour doit être au format AAAA-MM-JJ")
    identifiant = slug(document_id or titre)                                  # → « Guide de Rabat » → guide-de-rabat
    if not identifiant:
        raise HTTPException(status_code=400, detail="Identifiant de document vide")
    if db.scalar(select(Document).where(Document.document_id == identifiant)):
        raise HTTPException(status_code=409, detail=f"Le document {identifiant} existe déjà : donnez un autre identifiant pour une nouvelle version")
    ancien = chercher(db, remplace) if remplace else None                     # → 404 avant d'écrire quoi que ce soit

    contenu = fichier.file.read()
    if not contenu:
        raise HTTPException(status_code=400, detail="Le fichier est vide")
    if len(contenu) > TAILLE_MAX:
        raise HTTPException(status_code=413, detail="Fichier trop volumineux (20 Mo au maximum)")
    config.IMPORTS_DIR.mkdir(parents=True, exist_ok=True)
    chemin = config.IMPORTS_DIR / f"{identifiant}{extension}"                 # → nom sûr : jamais le nom envoyé par le client
    chemin.write_bytes(contenu)

    metadonnees = {"document_id": identifiant, "titre": titre.strip(), "type_doc": type_doc,
                   "destination": destination, "theme": theme.strip(), "version": version,
                   "date_maj": date_maj, "actif": True}
    try:
        nb_fragments = indexation.indexer_fichier(chemin, metadonnees)
    except Exception:
        chemin.unlink(missing_ok=True)
        raise HTTPException(status_code=422, detail="Impossible de lire ce fichier : vérifiez qu'il n'est pas protégé ou endommagé")
    if nb_fragments == 0:
        chemin.unlink(missing_ok=True)
        raise HTTPException(status_code=422, detail="Aucun texte exploitable dans ce fichier (PDF scanné ?)")

    fichier_relatif = chemin.relative_to(config.CORPUS_DIR).as_posix() if chemin.is_relative_to(config.CORPUS_DIR) else chemin.as_posix()
    document = Document(document_id=identifiant, titre=metadonnees["titre"], fichier=fichier_relatif,
                        format=extension.lstrip("."), type_doc=type_doc, destination=destination,
                        theme=metadonnees["theme"], version=version, date_maj=date_maj, actif=True,
                        nb_fragments=nb_fragments)
    db.add(document)
    if ancien is not None:                                                    # → l'ancienne version sort de la recherche
        ancien.actif = False
        indexation.changer_statut(ancien.document_id, False)
    db.commit()
    return vers_sortie(document)


@router.patch("/{document_id}", response_model=DocumentSortie)
def modifier(document_id: str, donnees: ModificationDocument, db: Session = Depends(get_db),
             _: UtilisateurCourant = Depends(admin)):
    """Marque un document obsolète (actif=false) ou le réactive ; un changement de titre, de version, de thème
    ou de date réindexe le fichier pour mettre à jour les sources citées."""
    document = chercher(db, document_id)
    if donnees.actif is not None and donnees.actif != document.actif:
        document.actif = donnees.actif
        indexation.changer_statut(document.document_id, document.actif)       # → effet immédiat sur la recherche
    champs = {c: v for c, v in donnees.model_dump(exclude={"actif"}).items() if v is not None}
    if champs:
        for cle, valeur in champs.items():
            setattr(document, cle, valeur)
        if chemin_du_fichier(document).exists():
            document.nb_fragments = indexation.indexer_fichier(chemin_du_fichier(document), indexer.metadonnees(document))
    db.commit()
    return vers_sortie(document)


@router.post("/reindexer", response_model=Reindexation)
def reindexer(db: Session = Depends(get_db), _: UtilisateurCourant = Depends(admin)):
    """Vide l'index puis réindexe tous les documents (catalogue + imports). Peut prendre une minute."""
    total = indexer.reindexer_tout()
    db.expire_all()                                                           # → relit les nb_fragments mis à jour par la réindexation
    return Reindexation(nb_documents=len(db.scalars(select(Document)).all()), nb_fragments=total)
