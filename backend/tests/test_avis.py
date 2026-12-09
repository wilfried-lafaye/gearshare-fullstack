"""Avis sur les prêteurs.

US-01 : l'emprunteur laisse un avis sur un emprunt terminé (`POST /reservations/{id}/avis`).
US-02 : n'importe qui lit la réputation d'un prêteur (`GET /users/{id}/reputation`).
US-03 : l'utilisateur connecté lit ses emprunts terminés (`GET /reservations/mes-emprunts-termines`).
"""

from datetime import date, timedelta
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import Avis
from app.repositories.avis import AvisRepository

MESSAGE_NOTE = "note doit être un entier de 1 à 5"


def _avis(reservation_id: int) -> str:
    return f"/reservations/{reservation_id}/avis"


def _reputation(user_id: int) -> str:
    return f"/users/{user_id}/reputation"


def _cles(valeur: Any) -> set[str]:
    """Toutes les clés d'une réponse JSON, à tous les niveaux."""
    if isinstance(valeur, dict):
        return set(valeur).union(*(_cles(v) for v in valeur.values()))
    if isinstance(valeur, list):
        return set().union(*(_cles(v) for v in valeur))
    return set()


def _nombre_avis(db: Session) -> int:
    return db.scalar(select(func.count()).select_from(Avis))


def _notes_en_base(db: Session) -> list[int]:
    """Les notes lues par une requête, pas dans les objets déjà chargés par la session."""
    return list(db.scalars(select(Avis.note).order_by(Avis.id)))


def _emprunt_termine(
    emprunteur: TestClient, preteur: TestClient, item_id: int, debut: int, fin: int
) -> dict[str, Any]:
    """Réserve l'item du jour +`debut` au jour +`fin`, puis le fait clôturer par le prêteur."""
    corps = {
        "item_id": item_id,
        "date_debut": str(date.today() + timedelta(days=debut)),
        "date_fin": str(date.today() + timedelta(days=fin)),
    }
    reservation = emprunteur.post("/reservations", json=corps)
    assert reservation.status_code == 201
    cloture = preteur.post(f"/reservations/{reservation.json()['id']}/cloture")
    assert cloture.status_code == 200
    return cloture.json()


def test_ac_01_1_avis_avec_note_et_commentaire_renvoie_201(
    client_bob: TestClient, emprunt_termine: dict[str, Any]
) -> None:
    corps = {"note": 4, "commentaire": "Ponctuelle et arrangeante"}

    response = client_bob.post(_avis(emprunt_termine["id"]), json=corps)

    assert response.status_code == 201
    avis = response.json()
    assert avis["note"] == 4
    assert avis["commentaire"] == "Ponctuelle et arrangeante"
    assert avis["auteur"]["display_name"] == "Bob"


def test_ac_01_2_avis_sans_commentaire_renvoie_201(
    client_bob: TestClient, emprunt_termine: dict[str, Any]
) -> None:
    response = client_bob.post(_avis(emprunt_termine["id"]), json={"note": 5})

    assert response.status_code == 201
    assert response.json()["note"] == 5
    assert response.json()["commentaire"] is None


def test_ac_01_3_anonyme_ne_peut_pas_laisser_d_avis_renvoie_401(
    client: TestClient, db: Session, emprunt_termine: dict[str, Any]
) -> None:
    response = client.post(_avis(emprunt_termine["id"]), json={"note": 4})

    # Then : refusé, et aucun avis n'est enregistré
    assert response.status_code == 401
    assert response.headers["WWW-Authenticate"] == "Bearer"
    assert _nombre_avis(db) == 0


def test_ac_01_4_tiers_ne_peut_pas_evaluer_l_emprunt_d_un_autre_renvoie_403(
    client_carol: TestClient, db: Session, emprunt_termine: dict[str, Any]
) -> None:
    # When : Carol tente d'évaluer l'emprunt de Bob
    response = client_carol.post(_avis(emprunt_termine["id"]), json={"note": 1})

    assert response.status_code == 403
    assert "Seul l'emprunteur" in response.json()["detail"]
    assert _nombre_avis(db) == 0


def test_ac_01_5_preteur_ne_peut_pas_evaluer_l_emprunt_de_son_objet_renvoie_403(
    client_alice: TestClient, db: Session, emprunt_termine: dict[str, Any]
) -> None:
    # When : Alice, la prêteuse, tente d'évaluer l'emprunt de son vélo par Bob
    response = client_alice.post(_avis(emprunt_termine["id"]), json={"note": 5})

    assert response.status_code == 403
    assert "s'évaluer" in response.json()["detail"]
    assert _nombre_avis(db) == 0


def test_ac_01_5_preteur_emprunteur_de_son_propre_objet_renvoie_403(
    client_alice: TestClient, db: Session, item_velo: dict[str, Any]
) -> None:
    # Given : Alice a réservé son propre vélo, puis clôturé le prêt
    emprunt = _emprunt_termine(client_alice, client_alice, item_velo["id"], 10, 15)

    # When : elle tente de s'attribuer un avis
    response = client_alice.post(_avis(emprunt["id"]), json={"note": 5})

    assert response.status_code == 403
    assert "s'évaluer" in response.json()["detail"]
    assert _nombre_avis(db) == 0


def test_ac_01_6_avis_sur_un_emprunt_en_cours_renvoie_409(
    client_bob: TestClient, reservation_active: dict[str, Any]
) -> None:
    response = client_bob.post(_avis(reservation_active["id"]), json={"note": 4})

    assert response.status_code == 409
    assert "pas terminé" in response.json()["detail"]


def test_ac_01_7_avis_sur_une_reservation_annulee_renvoie_409(
    client_bob: TestClient, reservation_active: dict[str, Any]
) -> None:
    # Given : Bob a annulé sa réservation
    annulation = client_bob.patch(
        f"/reservations/{reservation_active['id']}", json={"statut": "annulee"}
    )
    assert annulation.status_code == 200

    response = client_bob.post(_avis(reservation_active["id"]), json={"note": 4})

    assert response.status_code == 409
    assert "n'a pas eu lieu" in response.json()["detail"]


def test_ac_01_8_second_avis_sur_le_meme_emprunt_renvoie_409(
    client_bob: TestClient, db: Session, emprunt_termine: dict[str, Any]
) -> None:
    # Given : un premier avis
    premier = client_bob.post(_avis(emprunt_termine["id"]), json={"note": 4})
    assert premier.status_code == 201

    # When
    response = client_bob.post(_avis(emprunt_termine["id"]), json={"note": 1})

    # Then : refusé, un seul avis en base, celui du premier dépôt
    assert response.status_code == 409
    assert "déjà évalué" in response.json()["detail"]
    assert _notes_en_base(db) == [4]


def test_ac_01_8_avis_simultane_refuse_par_la_contrainte_renvoie_409(
    client_bob: TestClient,
    db: Session,
    emprunt_termine: dict[str, Any],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # Given : un premier avis, puis une vérification « déjà évalué » qui ne voit rien, comme
    # si la seconde requête l'avait passée avant l'insertion de la première
    premier = client_bob.post(_avis(emprunt_termine["id"]), json={"note": 4})
    assert premier.status_code == 201
    monkeypatch.setattr(AvisRepository, "get_par_reservation", lambda self, reservation_id: None)

    # When : le second dépôt arrive jusqu'à l'INSERT
    response = client_bob.post(_avis(emprunt_termine["id"]), json={"note": 1})

    # Then : la contrainte d'unicité donne un 409 et non un 500, le premier avis est intact
    assert response.status_code == 409
    assert "déjà évalué" in response.json()["detail"]
    assert _notes_en_base(db) == [4]


def test_ac_01_9_deux_emprunts_distincts_recoivent_chacun_un_avis(
    client_alice: TestClient,
    client_bob: TestClient,
    db: Session,
    item_velo: dict[str, Any],
    emprunt_termine: dict[str, Any],
) -> None:
    # Given : un second emprunt terminé du même vélo, sur une période disjointe
    second = _emprunt_termine(client_bob, client_alice, item_velo["id"], 20, 25)

    # When
    reponse_1 = client_bob.post(_avis(emprunt_termine["id"]), json={"note": 4})
    reponse_2 = client_bob.post(_avis(second["id"]), json={"note": 5})

    # Then
    assert reponse_1.status_code == 201
    assert reponse_2.status_code == 201
    assert _notes_en_base(db) == [4, 5]


@pytest.mark.parametrize(
    "corps",
    [
        {},
        {"note": None},
        {"note": 0},
        {"note": 6},
        {"note": 4.5},
        {"note": 4.0},
        {"note": "4"},
        {"note": "abc"},
        {"note": True},
    ],
    ids=["absente", "null", "0", "6", "4.5", "4.0", "texte_4", "texte_abc", "true"],
)
def test_ac_01_10_note_absente_hors_bornes_ou_non_entiere_renvoie_422(
    client_bob: TestClient, db: Session, emprunt_termine: dict[str, Any], corps: dict[str, Any]
) -> None:
    response = client_bob.post(_avis(emprunt_termine["id"]), json=corps)

    # Then : même message dans tous les cas, et rien n'est enregistré
    assert response.status_code == 422
    messages = [erreur["msg"] for erreur in response.json()["detail"]]
    assert messages == [f"Value error, {MESSAGE_NOTE}"]
    assert _nombre_avis(db) == 0


def test_ac_01_11_commentaire_de_plus_de_500_caracteres_renvoie_422(
    client_bob: TestClient, db: Session, emprunt_termine: dict[str, Any]
) -> None:
    # When : 501 caractères
    refuse = client_bob.post(
        _avis(emprunt_termine["id"]), json={"note": 4, "commentaire": "a" * 501}
    )

    # Then : refusé avec la longueur maximale dans le message
    assert refuse.status_code == 422
    messages = [erreur["msg"] for erreur in refuse.json()["detail"]]
    assert messages == ["Value error, commentaire ne doit pas dépasser 500 caractères"]
    assert _nombre_avis(db) == 0

    # Et 500 caractères, la limite, sont acceptés
    accepte = client_bob.post(
        _avis(emprunt_termine["id"]), json={"note": 4, "commentaire": "a" * 500}
    )
    assert accepte.status_code == 201


def test_ac_01_12_avis_sur_un_emprunt_absent_renvoie_404(client_bob: TestClient) -> None:
    response = client_bob.post(_avis(999999), json={"note": 4})

    assert response.status_code == 404
    assert "introuvable" in response.json()["detail"]


# Hors critère : l'auteur vient du jeton, un corps qui le nomme est refusé (`extra="forbid"`).
def test_avis_avec_auteur_id_dans_le_corps_renvoie_422(
    client_bob: TestClient, db: Session, item_velo: dict[str, Any], emprunt_termine: dict[str, Any]
) -> None:
    # When : Bob tente de signer son avis du nom d'Alice
    corps = {"note": 4, "auteur_id": item_velo["owner"]["id"]}
    response = client_bob.post(_avis(emprunt_termine["id"]), json=corps)

    assert response.status_code == 422
    assert _nombre_avis(db) == 0


# US-02 : réputation d'un prêteur. Lue par le client anonyme, la route est publique.


def test_ac_02_1_reputation_donne_le_nom_la_moyenne_et_le_nombre(
    client: TestClient,
    client_alice: TestClient,
    client_bob: TestClient,
    item_velo: dict[str, Any],
    emprunt_termine: dict[str, Any],
) -> None:
    # Given : Alice a reçu deux avis, notés 4 et 5
    second = _emprunt_termine(client_bob, client_alice, item_velo["id"], 20, 25)
    assert client_bob.post(_avis(emprunt_termine["id"]), json={"note": 4}).status_code == 201
    assert client_bob.post(_avis(second["id"]), json={"note": 5}).status_code == 201

    # When : un visiteur non connecté lit la réputation du propriétaire du vélo
    response = client.get(_reputation(item_velo["owner"]["id"]))

    # Then
    assert response.status_code == 200
    reputation = response.json()
    assert reputation["preteur"]["display_name"] == "Alice"
    assert reputation["note_moyenne"] == 4.5
    assert reputation["nombre_avis"] == 2


# Hors critère : 4, 4 et 5 font 4,333…, la moyenne rendue est arrondie à une décimale.
def test_moyenne_arrondie_a_une_decimale(
    client: TestClient,
    client_alice: TestClient,
    client_bob: TestClient,
    item_velo: dict[str, Any],
    emprunt_termine: dict[str, Any],
) -> None:
    deuxieme = _emprunt_termine(client_bob, client_alice, item_velo["id"], 20, 25)
    troisieme = _emprunt_termine(client_bob, client_alice, item_velo["id"], 30, 35)
    for emprunt, note in ((emprunt_termine, 4), (deuxieme, 4), (troisieme, 5)):
        assert client_bob.post(_avis(emprunt["id"]), json={"note": note}).status_code == 201

    reputation = client.get(_reputation(item_velo["owner"]["id"])).json()

    assert reputation["note_moyenne"] == 4.3
    assert reputation["nombre_avis"] == 3


def test_ac_02_2_avis_du_plus_recent_au_plus_ancien_avec_auteur_et_date(
    client: TestClient,
    client_alice: TestClient,
    client_bob: TestClient,
    client_carol: TestClient,
    item_velo: dict[str, Any],
    emprunt_termine: dict[str, Any],
    db: Session,
) -> None:
    # Given : un avis de Carol, puis un avis de Bob, celui de Bob étant daté de la veille.
    # Dans un test tout se passe dans une transaction, `now()` ne bouge pas : sans cette date
    # forcée, seul le départage par `id` serait prouvé. Ici l'avis le plus récent (Carol) a le
    # plus petit `id`, donc un tri par `id` seul le placerait en second.
    emprunt_carol = _emprunt_termine(client_carol, client_alice, item_velo["id"], 20, 25)
    avis_carol = client_carol.post(_avis(emprunt_carol["id"]), json={"note": 2}).json()
    avis_bob = client_bob.post(
        _avis(emprunt_termine["id"]), json={"note": 4, "commentaire": "Ponctuelle et arrangeante"}
    ).json()
    assert avis_carol["id"] < avis_bob["id"]
    en_base = db.get(Avis, avis_bob["id"])
    en_base.created_at = en_base.created_at - timedelta(days=1)
    db.flush()

    # When
    response = client.get(_reputation(item_velo["owner"]["id"]))

    # Then : le plus récent (Carol) en premier, chacun avec note, commentaire, date et auteur
    assert response.status_code == 200
    assert [avis["id"] for avis in response.json()["avis"]] == [avis_carol["id"], avis_bob["id"]]
    premier, second = response.json()["avis"]
    assert premier["auteur"]["display_name"] == "Carol"
    assert second["auteur"]["display_name"] == "Bob"
    assert second["note"] == 4
    assert second["commentaire"] == "Ponctuelle et arrangeante"
    assert second["created_at"]


def test_ac_02_3_avis_sur_un_autre_objet_du_preteur_est_compte(
    client: TestClient,
    client_alice: TestClient,
    client_bob: TestClient,
    item_velo: dict[str, Any],
) -> None:
    # Given : un avis reçu par Alice pour un emprunt de sa tente, pas de son vélo
    tente = client_alice.post("/items", json={"titre": "Tente deux places", "tarif_jour": 12})
    assert tente.status_code == 201
    emprunt = _emprunt_termine(client_bob, client_alice, tente.json()["id"], 10, 15)
    depot = client_bob.post(_avis(emprunt["id"]), json={"note": 5, "commentaire": "Tente propre"})
    assert depot.status_code == 201

    # When : la réputation lue depuis la fiche du vélo
    response = client.get(_reputation(item_velo["owner"]["id"]))

    # Then : la réputation est celle du prêteur, tous objets confondus
    assert response.json()["nombre_avis"] == 1
    assert response.json()["avis"][0]["commentaire"] == "Tente propre"


def test_ac_02_4_preteur_sans_avis_moyenne_nulle_et_liste_vide(
    client: TestClient, item_velo: dict[str, Any]
) -> None:
    response = client.get(_reputation(item_velo["owner"]["id"]))

    assert response.status_code == 200
    reputation = response.json()
    assert reputation["note_moyenne"] is None
    assert reputation["nombre_avis"] == 0
    assert reputation["avis"] == []


def test_ac_02_5_aucun_email_dans_la_reputation_ni_dans_l_item(
    client: TestClient,
    client_bob: TestClient,
    item_velo: dict[str, Any],
    emprunt_termine: dict[str, Any],
) -> None:
    # Given : un avis de Bob sur Alice
    assert client_bob.post(_avis(emprunt_termine["id"]), json={"note": 4}).status_code == 201

    # When : les deux lectures dont la fiche d'un objet a besoin
    reputation = client.get(_reputation(item_velo["owner"]["id"]))
    item = client.get(f"/items/{item_velo['id']}")

    # Then : ni clé `email`, ni adresse dans le texte des réponses
    for response in (reputation, item):
        assert response.status_code == 200
        assert "email" not in _cles(response.json())
        assert "@" not in response.text


def test_ac_02_6_objet_absent_renvoie_404(client: TestClient) -> None:
    response = client.get("/items/999999")

    assert response.status_code == 404


# Décision du plan, sans critère dans la fiche : AC-02.6 ne parle que de l'objet absent.
def test_reputation_d_un_preteur_absent_renvoie_404(client: TestClient) -> None:
    response = client.get(_reputation(999999))

    assert response.status_code == 404


# Décision 2 de la fiche : les avis disparaissent avec la réservation quand l'objet est supprimé.
def test_supprimer_un_objet_supprime_ses_avis(
    client: TestClient,
    client_alice: TestClient,
    client_bob: TestClient,
    item_velo: dict[str, Any],
    emprunt_termine: dict[str, Any],
) -> None:
    # Given : Alice a un avis, reçu pour son vélo
    assert client_bob.post(_avis(emprunt_termine["id"]), json={"note": 1}).status_code == 201
    assert client.get(_reputation(item_velo["owner"]["id"])).json()["nombre_avis"] == 1

    # When : elle supprime le vélo
    suppression = client_alice.delete(f"/items/{item_velo['id']}")

    # Then : la suppression passe, et l'avis a disparu de sa réputation
    assert suppression.status_code == 204
    reputation = client.get(_reputation(item_velo["owner"]["id"])).json()
    assert reputation["nombre_avis"] == 0
    assert reputation["note_moyenne"] is None
    assert reputation["avis"] == []


# US-03 : mes emprunts terminés

MES_EMPRUNTS = "/reservations/mes-emprunts-termines"


def test_ac_03_1_emprunt_termine_sans_avis_est_a_evaluer(
    client_alice: TestClient,
    client_bob: TestClient,
    item_velo: dict[str, Any],
    emprunt_termine: dict[str, Any],
) -> None:
    # Given : Bob a aussi un emprunt terminé d'un autre objet d'Alice, sa tente. Il ne doit pas
    # apparaître sur la fiche du vélo.
    tente = client_alice.post("/items", json={"titre": "Tente deux places", "tarif_jour": 12})
    assert tente.status_code == 201
    _emprunt_termine(client_bob, client_alice, tente.json()["id"], 10, 15)

    # Given : Bob a aussi, sur le même vélo, un emprunt encore actif et une réservation annulée
    debut_actif, debut_annule = date.today() + timedelta(days=20), date.today() + timedelta(days=30)
    actif = client_bob.post(
        "/reservations",
        json={
            "item_id": item_velo["id"],
            "date_debut": str(debut_actif),
            "date_fin": str(debut_actif + timedelta(days=5)),
        },
    )
    assert actif.status_code == 201
    annule = client_bob.post(
        "/reservations",
        json={
            "item_id": item_velo["id"],
            "date_debut": str(debut_annule),
            "date_fin": str(debut_annule + timedelta(days=5)),
        },
    )
    assert annule.status_code == 201
    annulation = client_bob.patch(
        f"/reservations/{annule.json()['id']}", json={"statut": "annulee"}
    )
    assert annulation.status_code == 200

    # When : Bob lit ses emprunts terminés de ce vélo
    response = client_bob.get(MES_EMPRUNTS, params={"item_id": item_velo["id"]})

    # Then : seul l'emprunt terminé du vélo apparaît, et il reste à évaluer
    assert response.status_code == 200
    assert response.json() == [
        {
            "id": emprunt_termine["id"],
            "item_id": item_velo["id"],
            "date_debut": emprunt_termine["date_debut"],
            "date_fin": emprunt_termine["date_fin"],
            "avis_laisse": False,
        }
    ]


def test_ac_03_2_emprunt_deja_evalue_est_marque_avis_laisse(
    client_bob: TestClient, item_velo: dict[str, Any], emprunt_termine: dict[str, Any]
) -> None:
    # Given : Bob a déjà évalué son emprunt
    assert client_bob.post(_avis(emprunt_termine["id"]), json={"note": 4}).status_code == 201

    # When
    response = client_bob.get(MES_EMPRUNTS, params={"item_id": item_velo["id"]})

    # Then : l'emprunt est toujours listé, marqué comme évalué
    assert response.status_code == 200
    assert [(e["id"], e["avis_laisse"]) for e in response.json()] == [
        (emprunt_termine["id"], True)
    ]


def test_ac_03_3_tiers_ne_recoit_aucun_emprunt_a_evaluer(
    client_carol: TestClient, item_velo: dict[str, Any], emprunt_termine: dict[str, Any]
) -> None:
    # When : Carol, qui n'a rien emprunté, lit ses emprunts terminés du vélo
    response = client_carol.get(MES_EMPRUNTS, params={"item_id": item_velo["id"]})

    # Then : l'emprunt de Bob n'est pas à elle
    assert response.status_code == 200
    assert response.json() == []


def test_ac_03_4_anonyme_ne_recoit_aucun_emprunt_renvoie_401(
    client: TestClient, item_velo: dict[str, Any], emprunt_termine: dict[str, Any]
) -> None:
    response = client.get(MES_EMPRUNTS, params={"item_id": item_velo["id"]})

    assert response.status_code == 401
    assert response.headers["WWW-Authenticate"] == "Bearer"
