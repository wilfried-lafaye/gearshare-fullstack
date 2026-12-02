import os
from typing import Annotated

from fastapi import Depends, Request

COOKIE_JETON = "access_token"
# Défaut à true : un oubli de configuration doit donner un cookie trop protégé, pas l'inverse.
COOKIE_SECURE = os.environ.get("COOKIE_SECURE", "true").lower() == "true"


def get_token(request: Request) -> str | None:
    """Lit le jeton dans le cookie de la requête ; None si l'utilisateur n'est pas connecté."""
    return request.cookies.get(COOKIE_JETON)


# Le frontend ne vérifie jamais le jeton : il le recopie, seul le backend juge de sa validité.
Token = Annotated[str | None, Depends(get_token)]
