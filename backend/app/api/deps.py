from collections.abc import Generator
from typing import Annotated

import jwt
from fastapi import Depends, HTTPException, Path
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session

from app.core.security import decode_access_token
from app.db.session import SessionLocal
from app.models.user import User
from app.repositories.avis import AvisRepository
from app.repositories.item import ItemRepository
from app.repositories.message import MessageRepository
from app.repositories.reservation import ReservationRepository
from app.repositories.user import UserRepository
from app.services.auth import AuthService
from app.services.avis import AvisService
from app.services.item import ItemService
from app.services.message import MessageService
from app.services.reservation import ReservationService


def get_db() -> Generator[Session, None, None]:
    """Ouvre une session par requête : commit si tout va bien, rollback sur exception."""
    db = SessionLocal()
    try:
        yield db
        db.commit()
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


DbSession = Annotated[Session, Depends(get_db)]


def get_item_service(db: DbSession) -> ItemService:
    """Assemble le service des items sur la session de la requête."""
    return ItemService(ItemRepository(db))


ItemServiceDep = Annotated[ItemService, Depends(get_item_service)]


def get_reservation_service(db: DbSession) -> ReservationService:
    """Assemble le service des réservations sur la session de la requête."""
    return ReservationService(ReservationRepository(db), ItemRepository(db))


ReservationServiceDep = Annotated[ReservationService, Depends(get_reservation_service)]


def get_avis_service(db: DbSession) -> AvisService:
    """Assemble le service des avis sur la session de la requête."""
    return AvisService(AvisRepository(db), ReservationRepository(db), UserRepository(db))


AvisServiceDep = Annotated[AvisService, Depends(get_avis_service)]


def get_message_service(db: DbSession) -> MessageService:
    """Assemble le service de messagerie sur la session de la requête."""
    return MessageService(MessageRepository(db), ReservationRepository(db))


MessageServiceDep = Annotated[MessageService, Depends(get_message_service)]


def get_auth_service(db: DbSession) -> AuthService:
    """Assemble le service des comptes sur la session de la requête."""
    return AuthService(UserRepository(db))


AuthServiceDep = Annotated[AuthService, Depends(get_auth_service)]


# Lit l'en-tête `Authorization: Bearer <jeton>` ; tokenUrl sert au bouton « Authorize » de Swagger.
# auto_error=False : sans jeton, on reçoit None et on renvoie nous-mêmes le 401 commun.
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="auth/login", auto_error=False)

# Une seule réponse pour toutes les causes d'échec : un message détaillé aiderait l'attaquant.
CREDENTIALS_EXCEPTION = HTTPException(
    status_code=401,
    detail="Identifiants invalides",
    headers={"WWW-Authenticate": "Bearer"},
)


def get_current_user(
    token: Annotated[str | None, Depends(oauth2_scheme)], db: DbSession
) -> User:
    """Renvoie l'utilisateur désigné par le jeton ; 401 si le jeton ou l'utilisateur est invalide."""
    if token is None:
        raise CREDENTIALS_EXCEPTION
    try:
        user_id = decode_access_token(token)
    except (jwt.PyJWTError, KeyError, ValueError):
        # Jeton malformé, mal signé, expiré, ou sans `sub` exploitable.
        raise CREDENTIALS_EXCEPTION
    # Relu en base : un compte supprimé ne doit plus pouvoir utiliser son ancien jeton.
    user = UserRepository(db).get(user_id)
    if user is None:
        raise CREDENTIALS_EXCEPTION
    return user


CurrentUser = Annotated[User, Depends(get_current_user)]


def verifier_acces_au_fil(
    current_user: CurrentUser,
    service: MessageServiceDep,
    reservation_id: int = Path(ge=1),
) -> None:
    """Refuse l'accès au fil d'une réservation avant que le corps de la requête ne soit validé.

    La règle reste dans le service : cette dépendance ne fait que l'appeler plus tôt, pour que
    l'ordre des refus soit 401, 404, 403, puis 422.
    """
    service.verifier_acces(reservation_id, user_id=current_user.id)
