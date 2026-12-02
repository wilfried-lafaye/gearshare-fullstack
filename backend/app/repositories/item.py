from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.models.item import Item


class ItemRepository:
    """Accès aux items en base. Aucun commit : la transaction appartient à `get_db`."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def get(self, item_id: int) -> Item | None:
        return self.db.get(Item, item_id)

    def find(
        self,
        *,
        skip: int = 0,
        limit: int = 20,
        q: str | None = None,
        disponible: bool | None = None,
    ) -> list[Item]:
        # selectinload : les propriétaires sont chargés en une seule requête supplémentaire.
        # Sans cela, la sérialisation de `owner` (ItemRead) en déclenche une par item (N+1).
        stmt = select(Item).options(selectinload(Item.owner))
        if q:
            # autoescape : un "%" ou un "_" saisi est cherché tel quel, pas comme joker.
            stmt = stmt.where(Item.titre.icontains(q, autoescape=True))
        if disponible is not None:
            stmt = stmt.where(Item.disponible == disponible)
        # Tri sur l'id : une pagination a besoin d'un ordre stable.
        stmt = stmt.order_by(Item.id).offset(skip).limit(limit)
        return list(self.db.scalars(stmt))

    def add(self, item: Item) -> Item:
        self.db.add(item)
        self.db.flush()  # envoie l'INSERT : l'id est attribué, rien n'est validé
        self.db.refresh(item)
        return item

    def save(self, item: Item) -> Item:
        """Envoie les modifications faites sur un item déjà chargé."""
        self.db.flush()
        self.db.refresh(item)
        return item

    def delete(self, item: Item) -> None:
        self.db.delete(item)
        self.db.flush()
