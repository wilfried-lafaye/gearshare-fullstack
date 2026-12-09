from datetime import datetime

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Identity, Integer, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base


class Avis(Base):
    """Avis laissé par l'emprunteur sur le prêteur, à la fin d'un emprunt."""

    __tablename__ = "avis"
    __table_args__ = (
        CheckConstraint("note BETWEEN 1 AND 5", name="note"),
        # Filet en base de la règle « on ne s'évalue pas soi-même ».
        CheckConstraint("auteur_id <> preteur_id", name="auteur_pas_preteur"),
    )

    id: Mapped[int] = mapped_column(Integer, Identity(always=True), primary_key=True)
    # UNIQUE : un seul avis par emprunt. CASCADE : l'avis disparaît avec la réservation.
    reservation_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("reservations.id", ondelete="CASCADE", name="fk_avis_reservation"),
        nullable=False,
        unique=True,
    )
    # RESTRICT : voir Item.owner_id.
    auteur_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("users.id", ondelete="RESTRICT", name="fk_avis_auteur"),
        nullable=False,
    )
    # Index : la réputation d'un prêteur se lit par `preteur_id`.
    preteur_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("users.id", ondelete="RESTRICT", name="fk_avis_preteur"),
        nullable=False,
        index=True,
    )
    note: Mapped[int] = mapped_column(Integer, nullable=False)
    commentaire: Mapped[str | None] = mapped_column(String(500))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )

    reservation: Mapped["Reservation"] = relationship(back_populates="avis")
    # Deux clés étrangères vers `users` : SQLAlchemy ne peut pas deviner laquelle sert à
    # chaque relation, il faut la nommer.
    auteur: Mapped["User"] = relationship(foreign_keys=[auteur_id])
    preteur: Mapped["User"] = relationship(foreign_keys=[preteur_id])
