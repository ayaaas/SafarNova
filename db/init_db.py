import importlib                                   # → importe un module à partir de son nom
import pkgutil                                     # → liste les fichiers d'un package
import db                                          # → le package db/
from db.database import Base, engine


def creer_tables():
    for module in pkgutil.iter_modules(db.__path__):          # → parcourt les fichiers de db/
        if module.name.startswith("models_"):
            importlib.import_module(f"db.{module.name}")      # → enregistre les tables de chaque models_*.py
    Base.metadata.create_all(engine)                          # → crée les tables manquantes


if __name__ == "__main__":
    creer_tables()
    print("Tables créées")
