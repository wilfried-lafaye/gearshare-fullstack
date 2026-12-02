from typing import Any

from fastapi.testclient import TestClient

from app.models import User


# POST /items


def test_creer_item_valide_renvoie_201_et_est_relisible(
    client: TestClient, client_alice: TestClient, alice: User
) -> None:
    # Given
    corps = {"titre": "Vélo de ville", "tarif_jour": 8.5}

    # When
    creation = client_alice.post("/items", json=corps)

    # Then : le propriétaire vient du jeton, et la lecture reste publique (client anonyme)
    assert creation.status_code == 201
    item = creation.json()
    assert item["owner"] == {"id": alice.id, "display_name": "Alice"}
    assert client.get(f"/items/{item['id']}").json() == item


def test_creer_item_avec_titre_trop_court_renvoie_422(client_alice: TestClient) -> None:
    corps = {"titre": "ab", "tarif_jour": 5}

    response = client_alice.post("/items", json=corps)

    assert response.status_code == 422


def test_creer_item_avec_owner_id_dans_le_corps_renvoie_422(
    client_alice: TestClient, bob: User
) -> None:
    # Given : Alice tente de publier au nom de Bob
    corps = {"owner_id": bob.id, "titre": "Vélo de ville", "tarif_jour": 5}

    # When
    response = client_alice.post("/items", json=corps)

    # Then : l'identité ne vient jamais du corps, le champ est refusé (extra="forbid")
    assert response.status_code == 422
    assert client_alice.get("/items").json() == []


# GET /items


def test_lister_avec_q_filtre_sur_le_titre(
    client: TestClient, client_alice: TestClient, item_velo: dict[str, Any]
) -> None:
    # Given : un second item qui ne doit pas ressortir
    tente = client_alice.post("/items", json={"titre": "Tente", "tarif_jour": 4})
    assert tente.status_code == 201

    # When
    response = client.get("/items", params={"q": "vélo"})

    # Then
    resultats = response.json()
    assert len(resultats) == 1
    assert resultats[0]["id"] == item_velo["id"]


def test_lister_avec_skip_et_limit_renvoie_la_bonne_page(
    client: TestClient, client_alice: TestClient, item_velo: dict[str, Any]
) -> None:
    # Given : un second item
    tente = client_alice.post("/items", json={"titre": "Tente", "tarif_jour": 4})
    assert tente.status_code == 201

    # When : on saute le premier et on en prend un seul
    response = client.get("/items", params={"skip": 1, "limit": 1})

    # Then : il ne reste que la tente
    resultats = response.json()
    assert len(resultats) == 1
    assert resultats[0]["titre"] == "Tente"


def test_lister_avec_disponible_true_exclut_les_items_indisponibles(
    client: TestClient, client_alice: TestClient, item_velo: dict[str, Any]
) -> None:
    # Given : un item indisponible en plus du vélo disponible
    corps = {"titre": "Tente", "tarif_jour": 4, "disponible": False}
    tente = client_alice.post("/items", json=corps)
    assert tente.status_code == 201

    # When
    response = client.get("/items", params={"disponible": "true"})

    # Then
    resultats = response.json()
    assert len(resultats) == 1
    assert resultats[0]["id"] == item_velo["id"]


def test_lister_avec_limit_trop_grand_renvoie_422(client: TestClient) -> None:
    response = client.get("/items", params={"limit": 500})

    assert response.status_code == 422


# GET /items/{id}


def test_lire_item_existant_renvoie_200(client: TestClient, item_velo: dict[str, Any]) -> None:
    response = client.get(f"/items/{item_velo['id']}")

    assert response.status_code == 200
    assert response.json() == item_velo


def test_lire_item_absent_renvoie_404(client: TestClient) -> None:
    response = client.get("/items/999999")

    assert response.status_code == 404


# PATCH /items/{id}
# Le PUT de la séance 1 n'existe plus : le contrat de la séance 4 ne garde que le PATCH.


def test_modifier_un_champ_laisse_les_autres_inchanges(
    client_alice: TestClient, item_velo: dict[str, Any]
) -> None:
    # Given
    item_id = item_velo["id"]

    # When : on n'envoie que le titre
    response = client_alice.patch(f"/items/{item_id}", json={"titre": "Vélo de route"})

    # Then : le titre change, la description reste, à la relecture aussi
    assert response.status_code == 200
    relecture = client_alice.get(f"/items/{item_id}").json()
    assert relecture["titre"] == "Vélo de route"
    assert relecture["description"] == "Trois vitesses"


def test_modifier_item_absent_renvoie_404(client_alice: TestClient) -> None:
    response = client_alice.patch("/items/999999", json={"titre": "Vélo de route"})

    assert response.status_code == 404


# DELETE /items/{id}


def test_supprimer_item_renvoie_204_puis_404_a_la_lecture(
    client_alice: TestClient, item_velo: dict[str, Any]
) -> None:
    # Given
    item_id = item_velo["id"]

    # When
    suppression = client_alice.delete(f"/items/{item_id}")

    # Then
    assert suppression.status_code == 204
    assert client_alice.get(f"/items/{item_id}").status_code == 404


def test_supprimer_item_absent_renvoie_404(client_alice: TestClient) -> None:
    response = client_alice.delete("/items/999999")

    assert response.status_code == 404
