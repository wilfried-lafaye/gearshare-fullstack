from datetime import datetime

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Identity, Integer, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base


class Message(Base):
    """Message du fil de discussion d'une réservation, écrit par l'emprunteur ou le prêteur."""

    __tablename__ = "messages"
    __table_args__ = (
        # Filet en base de la validation du schéma `MessageCreate`. Pas d'unicité : le même
        # texte peut être envoyé deux fois. La règle « l'auteur est un participant » traverse
        # `reservations` et `items` : elle n'est garantie que par le service.
        CheckConstraint("char_length(contenu) BETWEEN 1 AND 2000", name="contenu_longueur"),
    )

    id: Mapped[int] = mapped_column(Integer, Identity(always=True), primary_key=True)
    # CASCADE : le fil disparaît avec la réservation. Index : un fil se lit par `reservation_id`.
    reservation_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("reservations.id", ondelete="CASCADE", name="fk_messages_reservation"),
        nullable=False,
        index=True,
    )
    # RESTRICT : voir Item.owner_id.
    auteur_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("users.id", ondelete="RESTRICT", name="fk_messages_auteur"),
        nullable=False,
    )
    contenu: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )

    reservation: Mapped["Reservation"] = relationship(back_populates="messages")
    auteur: Mapped["User"] = relationship()
