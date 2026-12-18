"""Matrice d'autorisation : pour chaque règle, l'anonyme, l'ayant droit et un autre utilisateur.

| Action                         | Anonyme | Ayant droit                  | Autre |
|--------------------------------|---------|------------------------------|-------|
| Lire les items                 | 200     |                              |       |
| Créer un item                  | 401     | 201 (propriétaire = jeton)   |       |
| Modifier un item               | 401     | 200 (propriétaire)           | 403   |
| Supprimer un item              | 401     | 204 (propriétaire)           | 403   |
| Toute route /reservations      | 401     |                              |       |
| Créer une réservation          | 401     | 201 (emprunteur = jeton)     |       |
| Annuler une réservation        | 401     | 200 (emprunteur, propriétaire) | 403 |
| Clôturer un prêt               | 401     | 200 (propriétaire)           | 403   |
| Écrire dans un fil             | 401     | 201 (emprunteur, propriétaire) | 403 |
| Lire un fil                    | 401     | 200 (emprunteur, propriétaire) | 403 |

Les deux dernières lignes sont testées dans `test_messagerie.py`.
"""

from datetime import date, timedelta
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.exceptions import AccesRefuse
from app.models import Reservation, User
from app.repositories.item import ItemRepository
from app.services.item import ItemService

ANNULATION = {"statut": "annulee"}


def _reservation(item_id: int) -> dict[str, Any]:
    """Corps d'une demande de réservation, du jour +10 au jour +15."""
    return {
        "item_id": item_id,
        "date_debut": str(date.today() + timedelta(days=10)),
        "date_fin": str(date.today() + timedelta(days=15)),
    }


def _est_un_401(response) -> None:
    assert response.status_code == 401
    assert response.headers["WWW-Authenticate"] == "Bearer"


# Lire les items : public


def test_anonyme_peut_lire_les_items(client: TestClient, item_velo: dict[str, Any]) -> None:
    assert client.get("/items").status_code == 200
    assert client.get(f"/items/{item_velo['id']}").status_code == 200


# Créer un item


def test_anonyme_ne_peut_pas_creer_un_item(client: TestClient) -> None:
    response = client.post("/items", json={"titre": "Vélo", "tarif_jour": 8.5})

    _est_un_401(response)


def test_item_cree_appartient_a_l_utilisateur_du_jeton(
    client_alice: TestClient, alice: User
) -> None:
    response = client_alice.post("/items", json={"titre": "Vélo", "tarif_jour": 8.5})

    assert response.status_code == 201
    assert response.json()["owner"]["id"] == alice.id


# Modifier un item


def test_anonyme_ne_peut_pas_modifier_un_item(
    client: TestClient, item_velo: dict[str, Any]
) -> None:
    response = client.patch(f"/items/{item_velo['id']}", json={"titre": "Volé"})

    _est_un_401(response)


def test_proprietaire_peut_modifier_son_item(
    client_alice: TestClient, item_velo: dict[str, Any]
) -> None:
    response = client_alice.patch(f"/items/{item_velo['id']}", json={"titre": "Vélo de route"})

    assert response.status_code == 200


def test_autre_utilisateur_ne_peut_pas_modifier_l_item(
    client: TestClient, client_bob: TestClient, item_velo: dict[str, Any]
) -> None:
    response = client_bob.patch(f"/items/{item_velo['id']}", json={"titre": "Volé"})

    # Then : refusé, et l'item n'a pas changé
    assert response.status_code == 403
    assert client.get(f"/items/{item_velo['id']}").json() == item_velo


# Supprimer un item


def test_anonyme_ne_peut_pas_supprimer_un_item(
    client: TestClient, item_velo: dict[str, Any]
) -> None:
    response = client.delete(f"/items/{item_velo['id']}")

    _est_un_401(response)
    assert client.get(f"/items/{item_velo['id']}").status_code == 200


def test_proprietaire_peut_supprimer_son_item(
    client_alice: TestClient, item_velo: dict[str, Any]
) -> None:
    response = client_alice.delete(f"/items/{item_velo['id']}")

    assert response.status_code == 204


def test_autre_utilisateur_ne_peut_pas_supprimer_l_item(
    client: TestClient, client_bob: TestClient, item_velo: dict[str, Any]
) -> None:
    response = client_bob.delete(f"/items/{item_velo['id']}")

    # Then : refusé, et l'item existe toujours
    assert response.status_code == 403
    assert client.get(f"/items/{item_velo['id']}").status_code == 200


def test_service_supprimer_l_item_d_un_autre_leve_acces_refuse(
    db: Session, item_velo: dict[str, Any], bob: User
) -> None:
    # Given : le service seul, sans HTTP
    service = ItemService(ItemRepository(db))

    # When / Then : la règle vit dans le service, pas dans le router
    with pytest.raises(AccesRefuse):
        service.delete(item_velo["id"], current_user_id=bob.id)


# Réservations : tout est réservé aux utilisateurs connectés


def test_anonyme_ne_peut_pas_lister_les_reservations(client: TestClient) -> None:
    response = client.get("/reservations")

    _est_un_401(response)


def test_anonyme_ne_peut_pas_lire_une_reservation(
    client: TestClient, reservation_active: dict[str, Any]
) -> None:
    response = client.get(f"/reservations/{reservation_active['id']}")

    _est_un_401(response)


def test_anonyme_ne_peut_pas_creer_une_reservation(
    client: TestClient, item_velo: dict[str, Any]
) -> None:
    response = client.post("/reservations", json=_reservation(item_velo["id"]))

    _est_un_401(response)


def test_anonyme_ne_peut_pas_annuler_une_reservation(
    client: TestClient, client_bob: TestClient, reservation_active: dict[str, Any]
) -> None:
    response = client.patch(f"/reservations/{reservation_active['id']}", json=ANNULATION)

    # Then : refusé, et la réservation est toujours active
    _est_un_401(response)
    relecture = client_bob.get(f"/reservations/{reservation_active['id']}").json()
    assert relecture["statut"] == "active"


def test_reservation_creee_appartient_a_l_utilisateur_du_jeton(
    db: Session, reservation_active: dict[str, Any], bob: User
) -> None:
    # Then : l'emprunteur n'est pas dans la réponse de l'API, on le lit en base
    reservation = db.get(Reservation, reservation_active["id"])

    assert reservation.borrower_id == bob.id


def test_reservation_avec_borrower_id_dans_le_corps_renvoie_422(
    client_bob: TestClient, item_velo: dict[str, Any], alice: User
) -> None:
    # Given : Bob tente de réserver au nom d'Alice
    corps = {**_reservation(item_velo["id"]), "borrower_id": alice.id}

    response = client_bob.post("/reservations", json=corps)

    assert response.status_code == 422


# Annuler une réservation : l'emprunteur ou le propriétaire de l'item


def test_emprunteur_peut_annuler_sa_reservation(
    client_bob: TestClient, reservation_active: dict[str, Any]
) -> None:
    response = client_bob.patch(f"/reservations/{reservation_active['id']}", json=ANNULATION)

    assert response.status_code == 200


def test_proprietaire_de_l_item_peut_annuler_la_reservation(
    client_alice: TestClient, reservation_active: dict[str, Any]
) -> None:
    response = client_alice.patch(f"/reservations/{reservation_active['id']}", json=ANNULATION)

    assert response.status_code == 200


def test_tiers_ne_peut_pas_annuler_la_reservation(
    client_bob: TestClient, client_carol: TestClient, reservation_active: dict[str, Any]
) -> None:
    response = client_carol.patch(f"/reservations/{reservation_active['id']}", json=ANNULATION)

    # Then : refusé, et la réservation est toujours active
    assert response.status_code == 403
    relecture = client_bob.get(f"/reservations/{reservation_active['id']}").json()
    assert relecture["statut"] == "active"
