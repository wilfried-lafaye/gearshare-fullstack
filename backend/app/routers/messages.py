from fastapi import APIRouter, Depends, Path

from app.api.deps import CurrentUser, MessageServiceDep, verifier_acces_au_fil
from app.models.message import Message
from app.schemas.message import MessageCreate, MessageRead

# Pas de préfixe : comme les avis, les routes des messages vivent sous /reservations.
router = APIRouter(tags=["messages"])


# `dependencies` : FastAPI résout les dépendances avant de valider le corps. Un tiers qui envoie
# un message invalide reçoit donc 403 et non 422 : il n'apprend rien des règles du fil.
@router.post(
    "/reservations/{reservation_id}/messages",
    response_model=MessageRead,
    status_code=201,
    dependencies=[Depends(verifier_acces_au_fil)],
)
def create_message(
    payload: MessageCreate,
    current_user: CurrentUser,
    service: MessageServiceDep,
    reservation_id: int = Path(ge=1),
) -> Message:
    """Ajoute un message au fil d'une réservation, au nom de l'utilisateur connecté ; 404 si
    la réservation est absente, 403 s'il n'en est ni l'emprunteur ni le prêteur, 422 si le
    message ne fait pas de 1 à 2000 caractères."""
    return service.create(reservation_id, payload, auteur_id=current_user.id)


@router.get("/reservations/{reservation_id}/messages", response_model=list[MessageRead])
def list_messages(
    current_user: CurrentUser,
    service: MessageServiceDep,
    reservation_id: int = Path(ge=1),
) -> list[Message]:
    """Renvoie le fil d'une réservation, du plus ancien message au plus récent ; 404 si la
    réservation est absente, 403 si l'utilisateur n'en est ni l'emprunteur ni le prêteur."""
    return service.lire_fil(reservation_id, user_id=current_user.id)
