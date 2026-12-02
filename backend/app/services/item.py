from app.core.exceptions import RessourceIntrouvable
from app.models.item import Item
from app.repositories.item import ItemRepository
from app.schemas.item import ItemCreate, ItemUpdate


class ItemService:
    """Règles métier des items. Ne connaît ni HTTP ni SQL."""

    def __init__(self, items: ItemRepository) -> None:
        self.items = items

    def get(self, item_id: int) -> Item:
        """Renvoie l'item, ou lève `RessourceIntrouvable`."""
        item = self.items.get(item_id)
        if item is None:
            raise RessourceIntrouvable(f"Item {item_id} introuvable")
        return item

    def list(
        self, *, skip: int, limit: int, q: str | None, disponible: bool | None
    ) -> list[Item]:
        return self.items.find(skip=skip, limit=limit, q=q, disponible=disponible)

    def create(self, data: ItemCreate) -> Item:
        return self.items.add(Item(**data.model_dump()))

    def update(self, item_id: int, data: ItemUpdate) -> Item:
        item = self.get(item_id)
        # exclude_unset : ignore les champs que le client n'a pas envoyés
        for champ, valeur in data.model_dump(exclude_unset=True).items():
            setattr(item, champ, valeur)
        return self.items.save(item)

    def delete(self, item_id: int) -> None:
        self.items.delete(self.get(item_id))
