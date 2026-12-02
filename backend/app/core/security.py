import hashlib
import hmac
import secrets
from datetime import datetime, timedelta, timezone

import jwt  # PyJWT

from app.core.config import settings

ALGORITHM = "pbkdf2_sha256"
ITERATIONS = 600_000
SALT_BYTES = 16
JWT_ALGORITHM = "HS256"


def hash_password(password: str) -> str:
    """Hache un mot de passe. Format : algorithme$itérations$sel$condensat."""
    sel = secrets.token_bytes(SALT_BYTES)
    condensat = hashlib.pbkdf2_hmac("sha256", password.encode(), sel, ITERATIONS)
    return f"{ALGORITHM}${ITERATIONS}${sel.hex()}${condensat.hex()}"


def verify_password(password: str, stored: str) -> bool:
    """Vérifie un mot de passe. Renvoie False si le condensat stocké est malformé."""
    morceaux = stored.split("$")
    if len(morceaux) != 4 or morceaux[0] != ALGORITHM:
        return False
    try:
        iterations = int(morceaux[1])
        sel = bytes.fromhex(morceaux[2])
        attendu = bytes.fromhex(morceaux[3])
        calcule = hashlib.pbkdf2_hmac("sha256", password.encode(), sel, iterations)
    except ValueError:
        return False
    return hmac.compare_digest(calcule, attendu)


def create_access_token(user_id: int) -> str:
    """Crée un jeton signé qui identifie l'utilisateur jusqu'à son expiration."""
    maintenant = datetime.now(timezone.utc)
    payload = {
        "sub": str(user_id),  # la spécification impose une chaîne
        "iat": maintenant,
        "exp": maintenant + timedelta(minutes=settings.jwt_expire_minutes),
    }
    return jwt.encode(payload, settings.jwt_secret, algorithm=JWT_ALGORITHM)


def decode_access_token(token: str) -> int:
    """Renvoie l'identifiant porté par le jeton. Lève une exception s'il est invalide ou expiré."""
    # Liste explicite d'algorithmes : on ne fait jamais confiance au champ `alg` du jeton.
    payload = jwt.decode(token, settings.jwt_secret, algorithms=[JWT_ALGORITHM])
    return int(payload["sub"])
