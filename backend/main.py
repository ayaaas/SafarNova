import importlib                                               # → importe chaque routeur par son nom
import pkgutil                                                 # → liste les fichiers de backend/routers/
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware             # → autorise le frontend Angular
from backend import routers
from backend.core.erreurs import installer_gestion_erreurs        # → même format JSON pour toutes les erreurs
from db.init_db import creer_tables

app = FastAPI(title="Safarnova API", version="1.0")           # → Swagger automatique sur /docs
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:4200"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

installer_gestion_erreurs(app)                                 # → erreurs HTTP, validation, métier et inattendues
creer_tables()                                                 # → crée les tables au démarrage

for module in pkgutil.iter_modules(routers.__path__):          # → branche tous les routeurs automatiquement
    routeur = importlib.import_module(f"backend.routers.{module.name}")
    if hasattr(routeur, "router"):
        app.include_router(routeur.router, prefix="/api")
