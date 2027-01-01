"""Range chaque réservation dans un voyage de sa ville : python -m db.ranger_reservations (depuis la racine du dépôt).

À lancer une fois sur une base créée avant cette règle. Ne supprime rien ; le relancer ne change rien.
"""
from db.database import SessionLocal
from db.init_db import creer_tables
from metier.reservations import ranger_reservations

if __name__ == "__main__":
    creer_tables()  # → charge toutes les tables
    with SessionLocal() as session:
        print(f"{ranger_reservations(session)} réservation(s) rangée(s) dans le bon voyage")
