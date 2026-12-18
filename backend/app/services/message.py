from app.core.exceptions import AccesRefuse, RessourceIntrouvable
from app.models.message import Message
from app.models.reservation import Reservation
from app.repositories.message import MessageRepository
from app.repositories.reservation import ReservationRepository
from app.schemas.message import MessageCreate


class MessageService:
    """Règles métier de la messagerie. Ne connaît ni HTTP ni SQL."""

    def __init__(self, messages: MessageRepository, reservations: ReservationRepository) -> None:
        self.messages = messages
        self.reservations = reservations

    def verifier_acces(self, reservation_id: int, *, user_id: int) -> Reservation:
        """Renvoie la réservation si cet utilisateur a accès à son fil.

        La réservation doit exister, et l'utilisateur en être l'emprunteur ou le prêteur.
        Aucune règle sur le statut : un fil se lit et s'écrit aussi après clôture ou annulation.
        """
        reservation = self.reservations.get(reservation_id)
        if reservation is None:
            raise RessourceIntrouvable(f"Réservation {reservation_id} introuvable")
        if not reservation.a_pour_participant(user_id):
            raise AccesRefuse(
                "Seuls l'emprunteur et le prêteur de cette réservation ont accès à son fil"
            )
        return reservation

    def lire_fil(self, reservation_id: int, *, user_id: int) -> list[Message]:
        """Tous les messages du fil, du plus ancien au plus récent, pour un participant."""
        self.verifier_acces(reservation_id, user_id=user_id)
        return self.messages.find_par_reservation(reservation_id)

    def create(self, reservation_id: int, data: MessageCreate, *, auteur_id: int) -> Message:
        """Ajoute un message au fil, au nom d'un participant."""
        # Vérifié ici même si la route l'a déjà fait par une dépendance : le contrôle ne doit
        # pas dépendre de la façon dont la route est déclarée.
        self.verifier_acces(reservation_id, user_id=auteur_id)
        return self.messages.add(
            Message(reservation_id=reservation_id, auteur_id=auteur_id, contenu=data.contenu)
        )
