"""Contraintes de la table `avis` et cascade : ce que la base garantit, sans passer par l'API."""

from datetime import date, timedelta
from decimal import Decimal

import pytest
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models import Avis, Item, Reservation, User


@pytest.fixture
def velo(db: Session, alice: User) -> Item:
    """Le vélo d'Alice, créé par l'ORM."""
    item = Item(owner_id=alice.id, titre="Vélo de ville", tarif_jour=Decimal("8.50"))
    db.add(item)
    db.flush()
    return item


@pytest.fixture
def emprunt(db: Session, velo: Item, bob: User) -> Reservation:
    """Un emprunt terminé du vélo d'Alice par Bob."""
    reservation = Reservation(
        item_id=velo.id,
        borrower_id=bob.id,
        date_debut=date.today() + timedelta(days=10),
        date_fin=date.today() + timedelta(days=15),
        statut="terminee",
    )
    db.add(reservation)
    db.flush()
    return reservation


def _avis(emprunt: Reservation, *, auteur: User, preteur: User, note: int = 4) -> Avis:
    return Avis(reservation_id=emprunt.id, auteur_id=auteur.id, preteur_id=preteur.id, note=note)


# Un cas par exécution : après une IntegrityError, la transaction du test est inutilisable.
@pytest.mark.parametrize("note", [0, 6])
def test_avis_avec_note_hors_bornes_refuse_par_la_base(
    db: Session, emprunt: Reservation, alice: User, bob: User, note: int
) -> None:
    db.add(_avis(emprunt, auteur=bob, preteur=alice, note=note))

    with pytest.raises(IntegrityError, match="ck_avis_note"):
        db.flush()


def test_second_avis_sur_la_meme_reservation_refuse_par_la_base(
    db: Session, emprunt: Reservation, alice: User, bob: User
) -> None:
    # Given : un premier avis sur l'emprunt
    db.add(_avis(emprunt, auteur=bob, preteur=alice, note=4))
    db.flush()

    # When / Then : la contrainte d'unicité refuse le second
    db.add(_avis(emprunt, auteur=bob, preteur=alice, note=1))
    with pytest.raises(IntegrityError, match="uq_avis_reservation_id"):
        db.flush()


def test_avis_dont_l_auteur_est_le_preteur_refuse_par_la_base(
    db: Session, emprunt: Reservation, alice: User
) -> None:
    db.add(_avis(emprunt, auteur=alice, preteur=alice))

    with pytest.raises(IntegrityError, match="ck_avis_auteur_pas_preteur"):
        db.flush()


def test_supprimer_un_objet_supprime_ses_reservations_et_leurs_avis(
    db: Session, velo: Item, emprunt: Reservation, alice: User, bob: User
) -> None:
    # Given : un objet, une réservation et son avis
    db.add(_avis(emprunt, auteur=bob, preteur=alice))
    db.flush()

    # When : l'objet est supprimé par l'ORM, comme le fait le service
    db.delete(velo)
    db.flush()

    # Then : aucune erreur, plus de réservation ni d'avis
    assert db.scalar(select(func.count()).select_from(Reservation)) == 0
    assert db.scalar(select(func.count()).select_from(Avis)) == 0
