from fastapi import APIRouter, Depends, Path, Query

from app.api.deps import CurrentUser, ReservationServiceDep, get_current_user
from app.models.reservation import Reservation
from app.models.user import User
from app.schemas.reservation import (
    EmpruntTermineRead,
    ReservationCreate,
    ReservationRead,
    ReservationUpdate,
)

# Toutes les routes des réservations exigent un utilisateur connecté (401 sinon).
router = APIRouter(
    prefix="/reservations",
    tags=["reservations"],
    dependencies=[Depends(get_current_user)],
)


def _vers_lecture(reservation: Reservation, current_user: User) -> ReservationRead:
    """Représente une réservation pour l'utilisateur du jeton, avec `je_participe`."""
    return ReservationRead(
        id=reservation.id,
        item_id=reservation.item_id,
        date_debut=reservation.date_debut,
        date_fin=reservation.date_fin,
        statut=reservation.statut,
        je_participe=reservation.a_pour_participant(current_user.id),
    )


@router.post("", response_model=ReservationRead, status_code=201)
def create_reservation(
    payload: ReservationCreate, current_user: CurrentUser, service: ReservationServiceDep
) -> ReservationRead:
    """Crée une réservation active au nom de l'utilisateur connecté ; 404 si l'item n'existe
    pas, 409 s'il est indisponible ou si la période chevauche une réservation active."""
    return _vers_lecture(service.create(payload, borrower_id=current_user.id), current_user)


@router.get("", response_model=list[ReservationRead])
def list_reservations(
    current_user: CurrentUser,
    service: ReservationServiceDep,
    item_id: int | None = Query(default=None, ge=1),
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=20, ge=1, le=100),
) -> list[ReservationRead]:
    """Liste les réservations, filtrées par item si `item_id` est donné, avec pagination."""
    reservations = service.list(item_id=item_id, skip=skip, limit=limit)
    return [_vers_lecture(reservation, current_user) for reservation in reservations]


# Déclarée avant /{reservation_id}, sinon "mes-emprunts-termines" serait lu comme un
# identifiant (422).
@router.get("/mes-emprunts-termines", response_model=list[EmpruntTermineRead])
def list_mes_emprunts_termines(
    current_user: CurrentUser,
    service: ReservationServiceDep,
    item_id: int | None = Query(default=None, ge=1),
) -> list[Reservation]:
    """Liste les emprunts terminés de l'utilisateur connecté, filtrés par item si `item_id`
    est donné, chacun avec `avis_laisse`."""
    # L'emprunteur vient du jeton : personne ne lit les emprunts d'un autre.
    return service.list_terminees_de(current_user.id, item_id=item_id)


@router.get("/{reservation_id}", response_model=ReservationRead)
def get_reservation(
    current_user: CurrentUser, service: ReservationServiceDep, reservation_id: int = Path(ge=1)
) -> ReservationRead:
    """Renvoie une réservation ; 404 si elle n'existe pas."""
    return _vers_lecture(service.get(reservation_id), current_user)


@router.patch("/{reservation_id}", response_model=ReservationRead)
def update_reservation(
    payload: ReservationUpdate,
    current_user: CurrentUser,
    service: ReservationServiceDep,
    reservation_id: int = Path(ge=1),
) -> ReservationRead:
    """Annule une réservation (`{"statut": "annulee"}`) ; 403 si l'utilisateur n'est ni
    l'emprunteur ni le propriétaire de l'item, 404 si absente, 409 si non active."""
    return _vers_lecture(
        service.cancel(reservation_id, current_user_id=current_user.id), current_user
    )


@router.post("/{reservation_id}/cloture", response_model=ReservationRead)
def close_reservation(
    current_user: CurrentUser,
    service: ReservationServiceDep,
    reservation_id: int = Path(ge=1),
) -> ReservationRead:
    """Clôture un prêt actif (statut `terminee`) ; 403 si l'utilisateur n'est pas le
    propriétaire de l'item, 404 si absent, 409 s'il est déjà terminé ou annulé."""
    return _vers_lecture(
        service.close(reservation_id, current_user_id=current_user.id), current_user
    )
