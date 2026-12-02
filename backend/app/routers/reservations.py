from fastapi import APIRouter, Path, Query

from app.api.deps import ReservationServiceDep
from app.models.reservation import Reservation
from app.schemas.reservation import ReservationCreate, ReservationRead, ReservationUpdate

router = APIRouter(prefix="/reservations", tags=["reservations"])


@router.post("", response_model=ReservationRead, status_code=201)
def create_reservation(payload: ReservationCreate, service: ReservationServiceDep) -> Reservation:
    """Crée une réservation active ; 404 si l'item n'existe pas, 409 s'il est indisponible
    ou si la période chevauche une réservation active."""
    return service.create(payload)


@router.get("", response_model=list[ReservationRead])
def list_reservations(
    service: ReservationServiceDep,
    item_id: int | None = Query(default=None, ge=1),
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=20, ge=1, le=100),
) -> list[Reservation]:
    """Liste les réservations, filtrées par item si `item_id` est donné, avec pagination."""
    return service.list(item_id=item_id, skip=skip, limit=limit)


@router.get("/{reservation_id}", response_model=ReservationRead)
def get_reservation(service: ReservationServiceDep, reservation_id: int = Path(ge=1)) -> Reservation:
    """Renvoie une réservation ; 404 si elle n'existe pas."""
    return service.get(reservation_id)


@router.patch("/{reservation_id}", response_model=ReservationRead)
def update_reservation(
    payload: ReservationUpdate,
    service: ReservationServiceDep,
    reservation_id: int = Path(ge=1),
) -> Reservation:
    """Annule une réservation (`{"statut": "annulee"}`) ; 404 si absente, 409 si non active."""
    return service.cancel(reservation_id)
