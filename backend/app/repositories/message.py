from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.models.message import Message


class MessageRepository:
    """Accès aux messages en base. Aucun commit : la transaction appartient à `get_db`."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def add(self, message: Message) -> Message:
        self.db.add(message)
        self.db.flush()  # envoie l'INSERT : l'id et la date sont attribués, rien n'est validé
        self.db.refresh(message)
        return message

    def find_par_reservation(self, reservation_id: int) -> list[Message]:
        """Messages du fil d'une réservation, du plus ancien au plus récent."""
        stmt = (
            select(Message)
            .where(Message.reservation_id == reservation_id)
            # Une requête pour tous les auteurs, au lieu d'une par message à la sérialisation.
            .options(selectinload(Message.auteur))
            # `id` départage deux messages créés au même instant (même transaction).
            .order_by(Message.created_at, Message.id)
        )
        return list(self.db.scalars(stmt))
