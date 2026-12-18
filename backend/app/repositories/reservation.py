from datetime import date

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.models.reservation import Reservation


class ReservationRepository:
    """Accès aux réservations en base. Aucun commit : la transaction appartient à `get_db`."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def get(self, reservation_id: int) -> Reservation | None:
        return self.db.get(Reservation, reservation_id)

    def find(
        self, *, item_id: int | None = None, skip: int = 0, limit: int = 20
    ) -> list[Reservation]:
        stmt = select(Reservation)
        if item_id is not None:
            stmt = stmt.where(Reservation.item_id == item_id)
        # Une requête pour tous les objets : `je_participe` lit le propriétaire de chacun.
        stmt = stmt.options(selectinload(Reservation.item))
        stmt = stmt.order_by(Reservation.id).offset(skip).limit(limit)
        return list(self.db.scalars(stmt))

    def find_chevauchements(self, item_id: int, debut: date, fin: date) -> list[Reservation]:
        """Réservations actives de l'item qui recoupent [debut, fin[ (fin exclusive).

        Finir le jour où l'autre commence n'est pas un conflit.
        """
        stmt = select(Reservation).where(
            Reservation.item_id == item_id,
            Reservation.statut == "active",
            Reservation.date_debut < fin,
            Reservation.date_fin > debut,
        )
        return list(self.db.scalars(stmt))

    def find_terminees_de(
        self, borrower_id: int, item_id: int | None = None
    ) -> list[Reservation]:
        """Emprunts terminés d'un emprunteur, limités à un item si `item_id` est donné."""
        stmt = select(Reservation).where(
            Reservation.borrower_id == borrower_id, Reservation.statut == "terminee"
        )
        if item_id is not None:
            stmt = stmt.where(Reservation.item_id == item_id)
        # Une requête pour tous les avis : `avis_laisse` ne relit pas la base à chaque emprunt.
        stmt = stmt.options(selectinload(Reservation.avis)).order_by(Reservation.id)
        return list(self.db.scalars(stmt))

    def add(self, reservation: Reservation) -> Reservation:
        self.db.add(reservation)
        self.db.flush()  # envoie l'INSERT : l'id est attribué, rien n'est validé
        self.db.refresh(reservation)
        return reservation

    def save(self, reservation: Reservation) -> Reservation:
        """Envoie les modifications faites sur une réservation déjà chargée."""
        self.db.flush()
        self.db.refresh(reservation)
        return reservation
