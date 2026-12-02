from fastapi import APIRouter, Path, Query, Response

from app.api.deps import CurrentUser, ItemServiceDep
from app.models.item import Item
from app.schemas.item import ItemCreate, ItemRead, ItemUpdate

router = APIRouter(prefix="/items", tags=["items"])


@router.get("", response_model=list[ItemRead])
def list_items(
    service: ItemServiceDep,
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=20, ge=1, le=100),
    q: str | None = None,
    disponible: bool | None = None,
) -> list[Item]:
    """Liste les items, filtrés par titre (`q`) et disponibilité, avec pagination."""
    return service.list(skip=skip, limit=limit, q=q, disponible=disponible)


@router.post("", response_model=ItemRead, status_code=201)
def create_item(payload: ItemCreate, current_user: CurrentUser, service: ItemServiceDep) -> Item:
    """Crée un item appartenant à l'utilisateur connecté ; 401 sans jeton valide."""
    return service.create(payload, owner_id=current_user.id)


@router.get("/{item_id}", response_model=ItemRead)
def get_item(service: ItemServiceDep, item_id: int = Path(ge=1)) -> Item:
    """Renvoie un item ; 404 s'il n'existe pas."""
    return service.get(item_id)


@router.patch("/{item_id}", response_model=ItemRead)
def update_item(
    payload: ItemUpdate,
    current_user: CurrentUser,
    service: ItemServiceDep,
    item_id: int = Path(ge=1),
) -> Item:
    """Modifie seulement les champs envoyés ; 401 sans jeton, 403 si l'item appartient à
    un autre, 404 s'il n'existe pas."""
    return service.update(item_id, payload, current_user_id=current_user.id)


@router.delete("/{item_id}", status_code=204, response_class=Response)
def delete_item(
    current_user: CurrentUser, service: ItemServiceDep, item_id: int = Path(ge=1)
) -> None:
    """Supprime un item (204, sans corps) ; 401 sans jeton, 403 si l'item appartient à
    un autre, 404 s'il n'existe pas."""
    service.delete(item_id, current_user_id=current_user.id)
