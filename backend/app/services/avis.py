from dataclasses import dataclass

from app.core.exceptions import AccesRefuse, ConflitMetier, RessourceIntrouvable
from app.models.avis import Avis
from app.models.user import User
from app.repositories.avis import AvisRepository
from app.repositories.reservation import ReservationRepository
from app.repositories.user import UserRepository
from app.schemas.avis import AvisCreate

DEJA_EVALUE = "Cet emprunt est déjà évalué"


@dataclass(frozen=True)
class Reputation:
    """Ce que le service sait d'un prêteur. La moyenne est calculée à chaque lecture."""

    preteur: User
    note_moyenne: float | None
    nombre_avis: int
    avis: list[Avis]


class AvisService:
    """Règles métier des avis. Ne connaît ni HTTP ni SQL."""

    def __init__(
        self, avis: AvisRepository, reservations: ReservationRepository, users: UserRepository
    ) -> None:
        self.avis = avis
        self.reservations = reservations
        self.users = users

    def create(self, reservation_id: int, data: AvisCreate, *, auteur_id: int) -> Avis:
        """Dépose l'avis de l'emprunteur sur un emprunt terminé, une seule fois.

        Les vérifications vont du plus général au plus précis : l'emprunt existe, l'auteur
        y a droit, l'emprunt est dans le bon état, il n'est pas déjà évalué.
        """
        reservation = self.reservations.get(reservation_id)
        if reservation is None:
            raise RessourceIntrouvable(f"Emprunt {reservation_id} introuvable")
        # Le prêteur est le propriétaire de l'objet : il n'est jamais lu dans la requête.
        preteur_id = reservation.item.owner_id
        # Vérifié avant « seul l'emprunteur » : le prêteur qui vise l'emprunt de son objet
        # reçoit ce message, qu'il en soit l'emprunteur ou non (AC-01.5).
        if preteur_id == auteur_id:
            raise AccesRefuse("Un prêteur ne peut pas s'évaluer lui-même")
        if reservation.borrower_id != auteur_id:
            raise AccesRefuse("Seul l'emprunteur de cet emprunt peut l'évaluer")
        if reservation.statut == "active":
            raise ConflitMetier("Cet emprunt n'est pas terminé")
        if reservation.statut == "annulee":
            raise ConflitMetier("Cet emprunt n'a pas eu lieu : la réservation a été annulée")
        if self.avis.get_par_reservation(reservation_id) is not None:
            raise ConflitMetier(DEJA_EVALUE)
        avis = self.avis.add(
            Avis(
                reservation_id=reservation_id,
                auteur_id=auteur_id,
                preteur_id=preteur_id,
                note=data.note,
                commentaire=data.commentaire,
            )
        )
        if avis is None:
            # Une requête simultanée a inséré son avis entre la vérification et l'INSERT.
            raise ConflitMetier(DEJA_EVALUE)
        return avis

    def reputation(self, preteur_id: int) -> Reputation:
        """Renvoie la réputation d'un utilisateur, ou lève `RessourceIntrouvable`."""
        preteur = self.users.get(preteur_id)
        if preteur is None:
            raise RessourceIntrouvable(f"Utilisateur {preteur_id} introuvable")
        nombre, moyenne = self.avis.statistiques(preteur_id)
        return Reputation(
            preteur=preteur,
            # L'agrégat SQL rend un Decimal, que le JSON écrirait comme un texte ("4.5").
            note_moyenne=float(moyenne) if moyenne is not None else None,
            nombre_avis=nombre,
            avis=self.avis.find_par_preteur(preteur_id),
        )
