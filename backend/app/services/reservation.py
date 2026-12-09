from app.core.exceptions import AccesRefuse, ConflitMetier, RessourceIntrouvable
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

    # Placée avant `list` : une fois la méthode `list` définie, le nom `list` désigne cette
    # méthode dans le corps de la classe, et l'annotation `list[Reservation]` ne s'évalue plus.
    def list_terminees_de(self, borrower_id: int, *, item_id: int | None) -> list[Reservation]:
        """Emprunts terminés de cet emprunteur : ceux qu'il peut évaluer ou a déjà évalués."""
        return self.reservations.find_terminees_de(borrower_id, item_id)

    def list(self, *, item_id: int | None, skip: int, limit: int) -> list[Reservation]:
        return self.reservations.find(item_id=item_id, skip=skip, limit=limit)

    def create(self, data: ReservationCreate, *, borrower_id: int) -> Reservation:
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
                borrower_id=borrower_id,
                date_debut=data.date_debut,
                date_fin=data.date_fin,
                statut="active",
            )
        )

    def cancel(self, reservation_id: int, *, current_user_id: int) -> Reservation:
        """Annule une réservation active ; toute autre réservation est un conflit.

        Réservé à l'emprunteur et au propriétaire de l'item.
        """
        reservation = self.get(reservation_id)
        est_emprunteur = reservation.borrower_id == current_user_id
        est_proprietaire = reservation.item.owner_id == current_user_id
        if not (est_emprunteur or est_proprietaire):
            raise AccesRefuse("Seuls l'emprunteur et le propriétaire peuvent annuler cette réservation")
        if reservation.statut != "active":
            raise ConflitMetier(
                f"Réservation {reservation_id} non annulable (statut : {reservation.statut})"
            )
        reservation.statut = "annulee"
        return self.reservations.save(reservation)

    def close(self, reservation_id: int, *, current_user_id: int) -> Reservation:
        """Clôture un prêt actif : son statut passe à `terminee`.

        Réservé au propriétaire de l'item. Un prêt déjà terminé ou annulé est un conflit.
        """
        reservation = self.get(reservation_id)
        if reservation.item.owner_id != current_user_id:
            raise AccesRefuse("Seul le propriétaire de l'objet peut clôturer ce prêt")
        if reservation.statut == "terminee":
            raise ConflitMetier(f"Le prêt {reservation_id} est déjà terminé")
        if reservation.statut == "annulee":
            raise ConflitMetier(
                f"La réservation {reservation_id} est annulée, elle ne peut pas être clôturée"
            )
        if reservation.statut != "active":
            raise ConflitMetier(
                f"Réservation {reservation_id} non clôturable (statut : {reservation.statut})"
            )
        reservation.statut = "terminee"
        return self.reservations.save(reservation)
