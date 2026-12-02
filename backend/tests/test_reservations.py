from datetime import date, timedelta
from typing import Any

import pytest
from fastapi.testclient import TestClient

from app.models import User


def _corps(item_id: int, borrower_id: int, debut: int, fin: int) -> dict[str, Any]:
    """Corps d'une demande de réservation, du jour +`debut` au jour +`fin`."""
    return {
        "item_id": item_id,
        "borrower_id": borrower_id,
        "date_debut": str(date.today() + timedelta(days=debut)),
        "date_fin": str(date.today() + timedelta(days=fin)),
    }


@pytest.fixture
def reservation_active(client: TestClient, item_velo: dict[str, Any], bob: User) -> dict[str, Any]:
    """Une réservation active du vélo, du jour +10 au jour +15."""
    response = client.post("/reservations", json=_corps(item_velo["id"], bob.id, 10, 15))

    assert response.status_code == 201
    return response.json()


# POST /reservations


def test_creer_reservation_valide_renvoie_201_et_est_relisible(
    client: TestClient, item_velo: dict[str, Any], bob: User
) -> None:
    # Given
    corps = _corps(item_velo["id"], bob.id, 10, 15)

    # When
    response = client.post("/reservations", json=corps)

    # Then : statut actif, et GET renvoie la même réservation
    assert response.status_code == 201
    reservation = response.json()
    assert reservation["statut"] == "active"
    assert client.get(f"/reservations/{reservation['id']}").json() == reservation


def test_creer_reservation_avec_fin_avant_debut_renvoie_422(
    client: TestClient, item_velo: dict[str, Any], bob: User
) -> None:
    # Given : la fin est avant le début
    corps = _corps(item_velo["id"], bob.id, 15, 10)

    # When
    response = client.post("/reservations", json=corps)

    # Then
    assert response.status_code == 422


def test_creer_reservation_sur_item_absent_renvoie_404(client: TestClient, bob: User) -> None:
    response = client.post("/reservations", json=_corps(999999, bob.id, 10, 15))

    assert response.status_code == 404


def test_creer_reservation_sur_item_indisponible_renvoie_409(
    client: TestClient, alice: User, bob: User
) -> None:
    # Given : un item indisponible
    corps_item = {"owner_id": alice.id, "titre": "Tente", "tarif_jour": 4, "disponible": False}
    tente = client.post("/items", json=corps_item)
    assert tente.status_code == 201

    # When
    response = client.post("/reservations", json=_corps(tente.json()["id"], bob.id, 10, 15))

    # Then
    assert response.status_code == 409


def test_creer_reservation_qui_chevauche_une_active_renvoie_409(
    client: TestClient, item_velo: dict[str, Any], bob: User, reservation_active: dict[str, Any]
) -> None:
    # Given : la réservation existante va du jour +10 au jour +15 ; on demande du +12 au +18
    corps = _corps(item_velo["id"], bob.id, 12, 18)

    # When
    response = client.post("/reservations", json=corps)

    # Then
    assert response.status_code == 409


def test_creer_reservation_qui_commence_quand_une_autre_finit_est_acceptee(
    client: TestClient, item_velo: dict[str, Any], bob: User, reservation_active: dict[str, Any]
) -> None:
    # Given : la réservation existante finit le jour +15 ; on demande du +15 au +20
    corps = _corps(item_velo["id"], bob.id, 15, 20)

    # When
    response = client.post("/reservations", json=corps)

    # Then : la fin est exclusive, il n'y a pas de chevauchement
    assert response.status_code == 201


# GET /reservations


def test_lister_reservations_filtre_sur_item_id(
    client: TestClient,
    alice: User,
    bob: User,
    reservation_active: dict[str, Any],
) -> None:
    # Given : la fixture a réservé le vélo ; on réserve aussi un second item
    tente = client.post("/items", json={"owner_id": alice.id, "titre": "Tente", "tarif_jour": 4})
    assert tente.status_code == 201
    autre = client.post("/reservations", json=_corps(tente.json()["id"], bob.id, 10, 15))
    assert autre.status_code == 201

    # When
    response = client.get("/reservations", params={"item_id": reservation_active["item_id"]})

    # Then
    resultats = response.json()
    assert len(resultats) == 1
    assert resultats[0]["id"] == reservation_active["id"]


# GET /reservations/{id}


def test_lire_reservation_existante_renvoie_200(
    client: TestClient, reservation_active: dict[str, Any]
) -> None:
    response = client.get(f"/reservations/{reservation_active['id']}")

    assert response.status_code == 200
    assert response.json() == reservation_active


def test_lire_reservation_absente_renvoie_404(client: TestClient) -> None:
    response = client.get("/reservations/999999")

    assert response.status_code == 404


# PATCH /reservations/{id}
# L'annulation de la séance 1 (POST /annuler) est devenue un PATCH {"statut": "annulee"}.


def test_annuler_reservation_renvoie_200_et_statut_annulee(
    client: TestClient, reservation_active: dict[str, Any]
) -> None:
    # Given
    reservation_id = reservation_active["id"]

    # When
    response = client.patch(f"/reservations/{reservation_id}", json={"statut": "annulee"})

    # Then : le statut est changé, à la relecture aussi
    assert response.status_code == 200
    assert response.json()["statut"] == "annulee"
    assert client.get(f"/reservations/{reservation_id}").json()["statut"] == "annulee"


def test_annuler_reservation_absente_renvoie_404(client: TestClient) -> None:
    response = client.patch("/reservations/999999", json={"statut": "annulee"})

    assert response.status_code == 404


def test_annuler_deux_fois_renvoie_409(
    client: TestClient, reservation_active: dict[str, Any]
) -> None:
    # Given : une réservation déjà annulée
    reservation_id = reservation_active["id"]
    premiere = client.patch(f"/reservations/{reservation_id}", json={"statut": "annulee"})
    assert premiere.status_code == 200

    # When
    response = client.patch(f"/reservations/{reservation_id}", json={"statut": "annulee"})

    # Then
    assert response.status_code == 409


def test_modifier_vers_un_statut_autre_qu_annulee_renvoie_422(
    client: TestClient, reservation_active: dict[str, Any]
) -> None:
    response = client.patch(
        f"/reservations/{reservation_active['id']}", json={"statut": "terminee"}
    )

    assert response.status_code == 422
