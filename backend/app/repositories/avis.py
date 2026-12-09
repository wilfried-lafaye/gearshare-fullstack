from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, selectinload

from app.models.avis import Avis

CONTRAINTE_UN_AVIS_PAR_EMPRUNT = "uq_avis_reservation_id"


class AvisRepository:
    """Accès aux avis en base. Aucun commit : la transaction appartient à `get_db`."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def get_par_reservation(self, reservation_id: int) -> Avis | None:
        """Renvoie l'avis déposé sur cette réservation, s'il existe."""
        return self.db.scalar(select(Avis).where(Avis.reservation_id == reservation_id))

    def add(self, avis: Avis) -> Avis | None:
        """Insère l'avis, ou renvoie `None` si la réservation en a déjà un.

        Deux requêtes simultanées peuvent passer la vérification du service avant que l'une
        n'insère : c'est alors la contrainte d'unicité qui refuse la seconde.
        """
        try:
            # Point de sauvegarde : si l'INSERT échoue, lui seul est annulé, la transaction
            # de la requête reste utilisable.
            with self.db.begin_nested():
                self.db.add(avis)
                self.db.flush()
        except IntegrityError as exc:
            # Seule cette contrainte veut dire « déjà évalué » ; toute autre erreur remonte.
            diag = getattr(exc.orig, "diag", None)
            if getattr(diag, "constraint_name", None) != CONTRAINTE_UN_AVIS_PAR_EMPRUNT:
                raise
            return None
        self.db.refresh(avis)
        return avis

    def find_par_preteur(self, preteur_id: int) -> list[Avis]:
        """Avis reçus par un prêteur, tous objets confondus, du plus récent au plus ancien."""
        stmt = (
            select(Avis)
            .where(Avis.preteur_id == preteur_id)
            # Une requête pour tous les auteurs, au lieu d'une par avis à la sérialisation.
            .options(selectinload(Avis.auteur))
            # `id` départage deux avis créés au même instant (même transaction).
            .order_by(Avis.created_at.desc(), Avis.id.desc())
        )
        return list(self.db.scalars(stmt))

    def statistiques(self, preteur_id: int) -> tuple[int, Decimal | None]:
        """Nombre d'avis reçus et moyenne arrondie à une décimale (`None` sans avis)."""
        stmt = select(func.count(Avis.id), func.round(func.avg(Avis.note), 1)).where(
            Avis.preteur_id == preteur_id
        )
        nombre, moyenne = self.db.execute(stmt).one()
        return nombre, moyenne
