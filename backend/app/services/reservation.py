from app.core.exceptions import ConflitMetier, RessourceIntrouvable
from app.models.reservation import Reservation
from app.repositories.item import ItemRepository
from app.repositories.reservation import ReservationRepository
from app.schemas.reservation import ReservationCreate


class ReservationService:
    """Règles métier des réservations. Ne connaît ni HTTP ni SQL."""

    def __init__(self, reservations: ReservationRepository, items: ItemRepository) -> None:
        self.reservations = reservations
        self.items = items

    def get(self, reservation_id: int) -> Reservation:
        """Renvoie la réservation, ou lève `RessourceIntrouvable`."""
        reservation = self.reservations.get(reservation_id)
        if reservation is None:
            raise RessourceIntrouvable(f"Réservation {reservation_id} introuvable")
        return reservation

    def list(self, *, item_id: int | None, skip: int, limit: int) -> list[Reservation]:
        return self.reservations.find(item_id=item_id, skip=skip, limit=limit)

    def create(self, data: ReservationCreate) -> Reservation:
        item = self.items.get(data.item_id)
        if item is None:
            raise RessourceIntrouvable(f"Item {data.item_id} introuvable")
        if not item.disponible:
            raise ConflitMetier(f"Item {data.item_id} indisponible")
        if self.reservations.find_chevauchements(data.item_id, data.date_debut, data.date_fin):
            raise ConflitMetier(f"Item {data.item_id} déjà réservé sur cette période")
        return self.reservations.add(
            Reservation(
                item_id=data.item_id,
                borrower_id=data.borrower_id,
                date_debut=data.date_debut,
                date_fin=data.date_fin,
                statut="active",
            )
        )

    def cancel(self, reservation_id: int) -> Reservation:
        """Annule une réservation active ; toute autre réservation est un conflit."""
        reservation = self.get(reservation_id)
        if reservation.statut != "active":
            raise ConflitMetier(
                f"Réservation {reservation_id} non annulable (statut : {reservation.statut})"
            )
        reservation.statut = "annulee"
        return self.reservations.save(reservation)
