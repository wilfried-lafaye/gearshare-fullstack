from fastapi import APIRouter, Path

from app.api.deps import AvisServiceDep, CurrentUser
from app.models.avis import Avis
from app.schemas.avis import AvisCreate, AvisRead, ReputationRead
from app.services.avis import Reputation

# Pas de préfixe : les routes des avis vivent sous /reservations et, plus tard, sous /users.
router = APIRouter(tags=["avis"])


@router.post("/reservations/{reservation_id}/avis", response_model=AvisRead, status_code=201)
def create_avis(
    payload: AvisCreate,
    current_user: CurrentUser,
    service: AvisServiceDep,
    reservation_id: int = Path(ge=1),
) -> Avis:
    """Dépose un avis au nom de l'utilisateur connecté ; 403 s'il n'est pas l'emprunteur ou
    s'il est le prêteur, 404 si l'emprunt est absent, 409 s'il n'est pas terminé, a été
    annulé ou est déjà évalué."""
    return service.create(reservation_id, payload, auteur_id=current_user.id)


# Publique : pas de CurrentUser, un visiteur non connecté lit la réputation d'un prêteur.
@router.get("/users/{user_id}/reputation", response_model=ReputationRead)
def read_reputation(service: AvisServiceDep, user_id: int = Path(ge=1)) -> Reputation:
    """Renvoie la moyenne, le nombre et la liste des avis reçus par un prêteur ; 404 si
    l'utilisateur n'existe pas."""
    return service.reputation(user_id)
