"""Tables du domaine voyage (partie B)."""
from datetime import date, datetime
from typing import Optional

from sqlalchemy import JSON, Boolean, Date, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from db.database import Base


class Voyageur(Base):
    """Profil voyageur, relié à un compte de la table utilisateurs."""
    __tablename__ = "voyageurs"
    id: Mapped[int] = mapped_column(primary_key=True)
    utilisateur_id: Mapped[int] = mapped_column(ForeignKey("utilisateurs.id"), unique=True)
    nom: Mapped[str] = mapped_column(String(120))
    telephone: Mapped[Optional[str]] = mapped_column(String(30))
    ville_depart: Mapped[str] = mapped_column(String(60), default="Casablanca")

    preferences: Mapped[Optional["Preference"]] = relationship(back_populates="voyageur", uselist=False)
    voyages: Mapped[list["Voyage"]] = relationship(back_populates="voyageur")
    reservations: Mapped[list["Reservation"]] = relationship(back_populates="voyageur")


class Preference(Base):
    """Mêmes noms de champs que DemandeItineraire, pour les transmettre directement au RAG."""
    __tablename__ = "preferences"
    id: Mapped[int] = mapped_column(primary_key=True)
    voyageur_id: Mapped[int] = mapped_column(ForeignKey("voyageurs.id"), unique=True)
    centres_interet: Mapped[list] = mapped_column(JSON, default=list)      # → ex. ["architecture", "gastronomie"]
    rythme: Mapped[str] = mapped_column(String(20), default="modere")      # → calme | modere | soutenu
    mobilite_reduite: Mapped[bool] = mapped_column(Boolean, default=False)
    composition_groupe: Mapped[Optional[str]] = mapped_column(String(120))
    budget_max_mad: Mapped[Optional[float]] = mapped_column(Float)

    voyageur: Mapped["Voyageur"] = relationship(back_populates="preferences")


class Destination(Base):
    __tablename__ = "destinations"
    id: Mapped[str] = mapped_column(String(40), primary_key=True)          # → identifiant commun avec le RAG : "lisbonne"
    nom: Mapped[str] = mapped_column(String(80))
    pays: Mapped[str] = mapped_column(String(60))
    description: Mapped[str] = mapped_column(Text, default="")


class Offre(Base):
    __tablename__ = "offres"
    reference: Mapped[str] = mapped_column(String(20), primary_key=True)   # → OFF-1001
    type_offre: Mapped[str] = mapped_column(String(20))                    # → hebergement | transport | activite
    destination_id: Mapped[str] = mapped_column(ForeignKey("destinations.id"))
    titre: Mapped[str] = mapped_column(String(160))
    description: Mapped[str] = mapped_column(Text, default="")
    tarif_mad: Mapped[float] = mapped_column(Float)
    unite: Mapped[str] = mapped_column(String(20))                         # → nuit (hébergement) | personne
    capacite: Mapped[int] = mapped_column(Integer)                         # → chambres (hébergement) ou places
    personnes_max: Mapped[Optional[int]] = mapped_column(Integer)          # → personnes par chambre (hébergement)
    accessible_pmr: Mapped[bool] = mapped_column(Boolean, default=False)
    actif: Mapped[bool] = mapped_column(Boolean, default=True)             # → retirée de la vente si False

    destination: Mapped["Destination"] = relationship()


class Voyage(Base):
    """Dossier de voyage : regroupe un itinéraire, des réservations et un budget."""
    __tablename__ = "voyages"
    id: Mapped[int] = mapped_column(primary_key=True)
    voyageur_id: Mapped[int] = mapped_column(ForeignKey("voyageurs.id"))
    destination_id: Mapped[str] = mapped_column(ForeignKey("destinations.id"))
    titre: Mapped[str] = mapped_column(String(160))
    date_debut: Mapped[date] = mapped_column(Date)
    date_fin: Mapped[date] = mapped_column(Date)
    nb_voyageurs: Mapped[int] = mapped_column(Integer)
    budget_mad: Mapped[Optional[float]] = mapped_column(Float)

    voyageur: Mapped["Voyageur"] = relationship(back_populates="voyages")
    destination: Mapped["Destination"] = relationship()
    itineraires: Mapped[list["ItineraireVoyage"]] = relationship(
        back_populates="voyage", cascade="all, delete-orphan")
    reservations: Mapped[list["Reservation"]] = relationship(back_populates="voyage")


class ItineraireVoyage(Base):
    """Itinéraire enregistré (un par destination, donc deux pour Fès + Chefchaouen)."""
    __tablename__ = "itineraires"
    id: Mapped[int] = mapped_column(primary_key=True)
    voyage_id: Mapped[int] = mapped_column(ForeignKey("voyages.id"))
    destination_id: Mapped[str] = mapped_column(ForeignKey("destinations.id"))
    avertissements: Mapped[list] = mapped_column(JSON, default=list)
    maj_le: Mapped[datetime] = mapped_column(DateTime, default=datetime.now, onupdate=datetime.now)

    voyage: Mapped["Voyage"] = relationship(back_populates="itineraires")
    etapes: Mapped[list["EtapeItineraire"]] = relationship(
        back_populates="itineraire", cascade="all, delete-orphan",
        order_by="(EtapeItineraire.jour, EtapeItineraire.ordre)")


class EtapeItineraire(Base):
    """Reprend les champs de shared.schemas.Etape ; la source est mise à plat."""
    __tablename__ = "etapes"
    id: Mapped[int] = mapped_column(primary_key=True)
    itineraire_id: Mapped[int] = mapped_column(ForeignKey("itineraires.id"))
    jour: Mapped[int] = mapped_column(Integer)
    ordre: Mapped[int] = mapped_column(Integer)
    lieu: Mapped[str] = mapped_column(String(160))
    activite: Mapped[str] = mapped_column(Text)
    duree: Mapped[str] = mapped_column(String(40))
    cout_estime_mad: Mapped[Optional[float]] = mapped_column(Float)
    passage_id: Mapped[str] = mapped_column(String(120))                   # → obligatoire : aucune étape sans source
    source_document_id: Mapped[str] = mapped_column(String(120))
    source_titre: Mapped[str] = mapped_column(String(200))
    source_page: Mapped[Optional[int]] = mapped_column(Integer)
    source_section: Mapped[Optional[str]] = mapped_column(String(200))

    itineraire: Mapped["ItineraireVoyage"] = relationship(back_populates="etapes")


class Reservation(Base):
    __tablename__ = "reservations"
    reference: Mapped[str] = mapped_column(String(20), primary_key=True)   # → RSV-3001
    voyageur_id: Mapped[int] = mapped_column(ForeignKey("voyageurs.id"))
    voyage_id: Mapped[Optional[int]] = mapped_column(ForeignKey("voyages.id"))
    offre_reference: Mapped[str] = mapped_column(ForeignKey("offres.reference"))
    date_debut: Mapped[date] = mapped_column(Date)
    date_fin: Mapped[date] = mapped_column(Date)
    nb_voyageurs: Mapped[int] = mapped_column(Integer)
    montant_mad: Mapped[float] = mapped_column(Float)                      # → figé au moment de la réservation
    frais_annulation_mad: Mapped[float] = mapped_column(Float, default=0)
    statut: Mapped[str] = mapped_column(String(20), default="confirmee")   # → confirmee | annulee
    cree_le: Mapped[datetime] = mapped_column(DateTime, default=datetime.now)
    annulee_le: Mapped[Optional[datetime]] = mapped_column(DateTime)

    voyageur: Mapped["Voyageur"] = relationship(back_populates="reservations")
    voyage: Mapped[Optional["Voyage"]] = relationship(back_populates="reservations")
    offre: Mapped["Offre"] = relationship()
