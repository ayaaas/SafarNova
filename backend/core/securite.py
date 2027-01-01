"""Mots de passe (bcrypt) et jetons de connexion (JWT signé HS256)."""
import os                                                                     # → lit JWT_SECRET et la durée de validité
from datetime import datetime, timedelta, timezone                            # → date d'expiration du jeton
import bcrypt                                                                 # → hachage des mots de passe
import jwt                                                                    # → PyJWT : création et vérification des jetons
from dotenv import load_dotenv                                                # → charge le .env

load_dotenv()
ALGORITHME = "HS256"                                                          # → signature symétrique avec JWT_SECRET


def hacher_mot_de_passe(mot_de_passe: str) -> str:
    """Hachage bcrypt avec un sel aléatoire ; seul ce hachage est stocké en base."""
    return bcrypt.hashpw(mot_de_passe.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


def verifier_mot_de_passe(mot_de_passe: str, hachage: str) -> bool:
    """True si le mot de passe correspond au hachage stocké."""
    try:
        return bcrypt.checkpw(mot_de_passe.encode("utf-8"), hachage.encode("utf-8"))
    except ValueError:                                                        # → hachage invalide en base : refus
        return False


def creer_jeton(utilisateur_id: int, role: str) -> str:
    """Jeton signé contenant l'id (sub), le rôle et la date d'expiration."""
    minutes = int(os.getenv("JWT_EXPIRATION_MINUTES", "120"))
    contenu = {"sub": str(utilisateur_id), "role": role,
               "exp": datetime.now(timezone.utc) + timedelta(minutes=minutes)}
    return jwt.encode(contenu, os.getenv("JWT_SECRET", "a-changer"), algorithm=ALGORITHME)


def lire_jeton(jeton: str) -> int:
    """Vérifie la signature et l'expiration, puis renvoie l'id de l'utilisateur. Lève jwt.InvalidTokenError sinon."""
    contenu = jwt.decode(jeton, os.getenv("JWT_SECRET", "a-changer"), algorithms=[ALGORITHME])
    return int(contenu["sub"])
