"""Contraintes de la table `messages` et cascade : ce que la base garantit, sans passer par l'API."""

from datetime import date, timedelta
from decimal import Decimal

import pytest
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models import Item, Message, Reservation, User


@pytest.fixture
def velo(db: Session, alice: User) -> Item:
    """Le vélo d'Alice, créé par l'ORM."""
    item = Item(owner_id=alice.id, titre="Vélo de ville", tarif_jour=Decimal("8.50"))
    db.add(item)
    db.flush()
    return item


@pytest.fixture
def reservation(db: Session, velo: Item, bob: User) -> Reservation:
    """Une réservation active du vélo d'Alice par Bob."""
    reservation = Reservation(
        item_id=velo.id,
        borrower_id=bob.id,
        date_debut=date.today() + timedelta(days=10),
        date_fin=date.today() + timedelta(days=15),
        statut="active",
    )
    db.add(reservation)
    db.flush()
    return reservation


def _message(reservation: Reservation, *, auteur: User, contenu: str = "Bonjour") -> Message:
    return Message(reservation_id=reservation.id, auteur_id=auteur.id, contenu=contenu)


def _nombre_messages(db: Session) -> int:
    return db.scalar(select(func.count()).select_from(Message))


# Un cas par exécution : après une IntegrityError, la transaction du test est inutilisable.
@pytest.mark.parametrize("contenu", ["", "a" * 2001])
def test_message_hors_bornes_refuse_par_la_base(
    db: Session, reservation: Reservation, bob: User, contenu: str
) -> None:
    db.add(_message(reservation, auteur=bob, contenu=contenu))

    with pytest.raises(IntegrityError, match="ck_messages_contenu_longueur"):
        db.flush()


def test_message_de_1_et_de_2000_caracteres_accepte_par_la_base(
    db: Session, reservation: Reservation, bob: User
) -> None:
    db.add(_message(reservation, auteur=bob, contenu="a"))
    db.add(_message(reservation, auteur=bob, contenu="a" * 2000))

    db.flush()

    assert _nombre_messages(db) == 2


def test_deux_messages_identiques_acceptes_par_la_base(
    db: Session, reservation: Reservation, bob: User
) -> None:
    db.add(_message(reservation, auteur=bob, contenu="ok"))
    db.add(_message(reservation, auteur=bob, contenu="ok"))

    db.flush()

    assert _nombre_messages(db) == 2


def test_supprimer_un_objet_supprime_ses_reservations_et_leurs_messages(
    db: Session, velo: Item, reservation: Reservation, alice: User, bob: User
) -> None:
    # Given : un objet, une réservation et un message de chaque participant
    db.add(_message(reservation, auteur=bob))
    db.add(_message(reservation, auteur=alice))
    db.flush()

    # When : l'objet est supprimé par l'ORM, comme le fait le service
    db.delete(velo)
    db.flush()

    # Then : aucune erreur, plus de réservation ni de message
    assert db.scalar(select(func.count()).select_from(Reservation)) == 0
    assert _nombre_messages(db) == 0
