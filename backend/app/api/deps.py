from collections.abc import Generator
from typing import Annotated

from fastapi import Depends
from sqlalchemy.orm import Session

from app.db.session import SessionLocal
from app.repositories.item import ItemRepository
from app.repositories.reservation import ReservationRepository
from app.services.item import ItemService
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
