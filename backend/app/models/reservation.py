from datetime import date

from sqlalchemy import CheckConstraint, Date, ForeignKey, Identity, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base


class Reservation(Base):
    __tablename__ = "reservations"
    __table_args__ = (
        CheckConstraint(
            "statut IN ('active', 'annulee', 'terminee')", name="statut"
        ),
        CheckConstraint("date_fin > date_debut", name="dates"),
    )

    id: Mapped[int] = mapped_column(Integer, Identity(always=True), primary_key=True)
    item_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("items.id", ondelete="CASCADE", name="fk_reservations_item"),
        nullable=False,
        index=True,
    )
    # RESTRICT : voir Item.owner_id.
    borrower_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("users.id", ondelete="RESTRICT", name="fk_reservations_borrower"),
        nullable=False,
        index=True,
    )
    date_debut: Mapped[date] = mapped_column(Date, nullable=False)
    date_fin: Mapped[date] = mapped_column(Date, nullable=False)
    statut: Mapped[str] = mapped_column(String(20), nullable=False, server_default="active")

    item: Mapped["Item"] = relationship(back_populates="reservations")
    borrower: Mapped["User"] = relationship(back_populates="reservations")
    # Un seul avis par réservation. La cascade supprime l'avis avec la réservation : sans elle,
    # SQLAlchemy mettrait `avis.reservation_id` à NULL et la suppression d'un item échouerait.
    avis: Mapped["Avis | None"] = relationship(
        back_populates="reservation", uselist=False, cascade="all, delete-orphan"
    )
    # Le fil de la réservation. Même raison que pour `avis` pour la cascade ;
    # `passive_deletes` laisse la base supprimer les messages (ON DELETE CASCADE) sans que
    # l'ORM les charge un par un.
    messages: Mapped[list["Message"]] = relationship(
        back_populates="reservation", cascade="all, delete-orphan", passive_deletes=True
    )

    @property
    def avis_laisse(self) -> bool:
        """Vrai si l'emprunteur a déjà évalué cet emprunt."""
        return self.avis is not None

    def a_pour_participant(self, user_id: int) -> bool:
        """Vrai si cet utilisateur est l'emprunteur ou le propriétaire de l'objet réservé."""
        return user_id in (self.borrower_id, self.item.owner_id)
