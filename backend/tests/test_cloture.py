"""US-04 : le propriétaire d'un objet clôture un prêt (`POST /reservations/{id}/cloture`)."""

from typing import Any

from fastapi.testclient import TestClient


def _cloture(reservation_id: int) -> str:
    return f"/reservations/{reservation_id}/cloture"


def test_ac_04_1_proprietaire_cloture_un_pret_actif_renvoie_200_et_statut_terminee(
    client_alice: TestClient, client_bob: TestClient, reservation_active: dict[str, Any]
) -> None:
    # When : Alice, propriétaire du vélo, clôture le prêt de Bob
    response = client_alice.post(_cloture(reservation_active["id"]))

    # Then : le statut est changé, à la relecture aussi
    assert response.status_code == 200
    assert response.json()["statut"] == "terminee"
    relecture = client_bob.get(f"/reservations/{reservation_active['id']}").json()
    assert relecture["statut"] == "terminee"


def test_ac_04_2_anonyme_ne_peut_pas_cloturer_renvoie_401(
    client: TestClient, client_bob: TestClient, reservation_active: dict[str, Any]
) -> None:
    response = client.post(_cloture(reservation_active["id"]))

    # Then : refusé, et le prêt est toujours actif
    assert response.status_code == 401
    assert response.headers["WWW-Authenticate"] == "Bearer"
    relecture = client_bob.get(f"/reservations/{reservation_active['id']}").json()
    assert relecture["statut"] == "active"


def test_ac_04_3_emprunteur_ne_peut_pas_cloturer_renvoie_403(
    client_bob: TestClient, reservation_active: dict[str, Any]
) -> None:
    # When : Bob, l'emprunteur, tente de clôturer lui-même
    response = client_bob.post(_cloture(reservation_active["id"]))

    # Then : refusé, et le prêt est toujours actif
    assert response.status_code == 403
    relecture = client_bob.get(f"/reservations/{reservation_active['id']}").json()
    assert relecture["statut"] == "active"


def test_ac_04_4_cloturer_un_pret_deja_termine_renvoie_409(
    client_alice: TestClient, reservation_active: dict[str, Any]
) -> None:
    # Given : un prêt déjà clôturé
    premiere = client_alice.post(_cloture(reservation_active["id"]))
    assert premiere.status_code == 200

    # When
    response = client_alice.post(_cloture(reservation_active["id"]))

    # Then
    assert response.status_code == 409
    assert "déjà terminé" in response.json()["detail"]


def test_ac_04_5_cloturer_une_reservation_annulee_renvoie_409(
    client_alice: TestClient, client_bob: TestClient, reservation_active: dict[str, Any]
) -> None:
    # Given : Bob a annulé sa réservation
    annulation = client_bob.patch(
        f"/reservations/{reservation_active['id']}", json={"statut": "annulee"}
    )
    assert annulation.status_code == 200

    # When
    response = client_alice.post(_cloture(reservation_active["id"]))

    # Then : refusé, et la réservation reste annulée
    assert response.status_code == 409
    assert "annulée" in response.json()["detail"]
    relecture = client_bob.get(f"/reservations/{reservation_active['id']}").json()
    assert relecture["statut"] == "annulee"


def test_ac_04_6_cloturer_un_pret_absent_renvoie_404(client_alice: TestClient) -> None:
    response = client_alice.post(_cloture(999999))

    assert response.status_code == 404
