"""Comptes de démonstration : python -m db.seed_auth (depuis la racine du dépôt).

Crée les 13 comptes du plan (section 3.2) avec le mot de passe fictif Demo1234!, haché avec bcrypt.
Relancer le script remet ces comptes dans leur état de démo (nom, rôle, actif, mot de passe) sans créer de doublon.
"""
from db.database import SessionLocal                                          # → session sur safarnova.db
from db.init_db import creer_tables                                           # → crée la table utilisateurs si besoin
from db.models_auth import Utilisateur                                        # → table des comptes
from backend.core.securite import hacher_mot_de_passe                         # → hachage bcrypt

MOT_DE_PASSE_DEMO = "Demo1234!"                                               # → mot de passe fictif, indiqué dans le README

COMPTES = (
    [(1, "anas@safarnova.test", "Anas El Idrissi", "voyageur"),               # → scénario 1 (Lisbonne)
     (2, "hind@safarnova.test", "Hind Benjelloun", "voyageur"),               # → scénario 2 (Agadir, RSV-3012)
     (3, "bennani@safarnova.test", "Karim Bennani", "voyageur")]              # → scénario 3 (famille Bennani)
    + [(n, f"voyageur{n}@safarnova.test", f"Voyageur {n}", "voyageur") for n in range(4, 11)]
    + [(10 + n, f"conseiller{n}@safarnova.test", f"Conseiller {n}", "conseiller") for n in (1, 2)]
    + [(13, "admin@safarnova.test", "Administrateur Safarnova", "admin")]
)                                                                             # → (id, email, nom, rôle) : identifiants fixes du plan


def creer_comptes(session) -> int:
    """Crée ou remet à l'état de démo les 13 comptes. Renvoie le nombre de comptes traités."""
    for identifiant, email, nom, role in COMPTES:
        compte = session.get(Utilisateur, identifiant)                        # → recherche par id fixe
        if compte is None:
            compte = Utilisateur(id=identifiant)
            session.add(compte)
        compte.email, compte.nom, compte.role, compte.actif = email, nom, role, True
        compte.mot_de_passe_hash = hacher_mot_de_passe(MOT_DE_PASSE_DEMO)     # → un sel différent pour chaque compte
    session.commit()
    return len(COMPTES)


if __name__ == "__main__":
    creer_tables()
    with SessionLocal() as session:
        print(f"{creer_comptes(session)} comptes de démo prêts (mot de passe : {MOT_DE_PASSE_DEMO})")
