"""Messagerie : fil de discussion par réservation.

US-01 : l'emprunteur ou le prêteur écrit dans le fil (`POST /reservations/{id}/messages`).
US-02 : l'emprunteur ou le prêteur lit le fil (`GET /reservations/{id}/messages`).
US-03 : chaque réservation renvoyée dit si l'utilisateur du jeton y participe (`je_participe`),
ce qui permet au frontend de proposer l'accès au fil.
"""

from datetime import date, timedelta
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Message, User

MESSAGE_LONGUEUR = "Un message fait de 1 à 2000 caractères"


def _fil(reservation_id: int) -> str:
    return f"/reservations/{reservation_id}/messages"


def _contenus_en_base(db: Session, reservation_id: int) -> list[str]:
    """Les contenus du fil lus par une requête, pas dans les objets déjà chargés par la session."""
    stmt = select(Message.contenu).where(Message.reservation_id == reservation_id)
    return list(db.scalars(stmt.order_by(Message.id)))


def _cles(valeur: Any) -> set[str]:
    """Toutes les clés d'une réponse JSON, à tous les niveaux."""
    if isinstance(valeur, dict):
        return set(valeur).union(*(_cles(v) for v in valeur.values()))
    if isinstance(valeur, list):
        return set().union(*(_cles(v) for v in valeur))
    return set()


def _envoyer(auteur: TestClient, reservation_id: int, contenu: str) -> dict[str, Any]:
    response = auteur.post(_fil(reservation_id), json={"contenu": contenu})
    assert response.status_code == 201
    return response.json()


def _reserver(emprunteur: TestClient, item_id: int, debut: int, fin: int) -> dict[str, Any]:
    """Réserve l'item du jour +`debut` au jour +`fin`."""
    corps = {
        "item_id": item_id,
        "date_debut": str(date.today() + timedelta(days=debut)),
        "date_fin": str(date.today() + timedelta(days=fin)),
    }
    response = emprunteur.post("/reservations", json=corps)
    assert response.status_code == 201
    return response.json()


def _reservations_de_l_item(lecteur: TestClient, item_id: int) -> list[dict[str, Any]]:
    response = lecteur.get("/reservations", params={"item_id": item_id})
    assert response.status_code == 200
    return response.json()


# US-03 : accéder au fil depuis ma réservation


@pytest.mark.parametrize(
    "fixture", ["reservation_active", "emprunt_termine", "reservation_annulee"]
)
def test_ac_03_1_emprunteur_voit_je_participe_vrai_sur_sa_reservation(
    request: pytest.FixtureRequest, client_bob: TestClient, fixture: str
) -> None:
    # Given : la réservation de Bob, dans chacun des trois statuts
    reservation = request.getfixturevalue(fixture)

    # When
    reservations = _reservations_de_l_item(client_bob, reservation["item_id"])

    # Then
    assert [(r["id"], r["je_participe"]) for r in reservations] == [(reservation["id"], True)]


def test_ac_03_2_preteur_voit_je_participe_vrai_sur_chaque_reservation_de_son_objet(
    client_alice: TestClient,
    client_bob: TestClient,
    client_carol: TestClient,
    item_velo: dict[str, Any],
) -> None:
    # Given : Bob et Carol ont chacun réservé le vélo d'Alice
    _reserver(client_bob, item_velo["id"], 10, 15)
    _reserver(client_carol, item_velo["id"], 20, 25)

    # When
    reservations = _reservations_de_l_item(client_alice, item_velo["id"])

    # Then
    assert [r["je_participe"] for r in reservations] == [True, True]


def test_ac_03_3_tiers_voit_je_participe_faux_sur_la_reservation_d_un_autre(
    client_carol: TestClient, reservation_active: dict[str, Any]
) -> None:
    reservations = _reservations_de_l_item(client_carol, reservation_active["item_id"])
    seule = client_carol.get(f"/reservations/{reservation_active['id']}")

    assert [r["je_participe"] for r in reservations] == [False]
    assert seule.status_code == 200
    assert seule.json()["je_participe"] is False


def test_ac_03_4_anonyme_ne_recoit_aucune_reservation_renvoie_401(
    client: TestClient, reservation_active: dict[str, Any]
) -> None:
    item_id = reservation_active["item_id"]

    reservations = client.get("/reservations", params={"item_id": item_id})
    item = client.get(f"/items/{item_id}")

    assert reservations.status_code == 401
    # La fiche publique de l'objet ne donne aucune réservation, donc aucun fil à ouvrir.
    assert item.status_code == 200
    assert "reservations" not in item.json()
    assert "je_participe" not in item.text


def test_je_participe_present_dans_toutes_les_reponses_de_reservation(
    client_alice: TestClient, client_bob: TestClient, item_velo: dict[str, Any]
) -> None:
    creee = _reserver(client_bob, item_velo["id"], 10, 15)
    lue = client_bob.get(f"/reservations/{creee['id']}")
    annulee = client_bob.patch(f"/reservations/{creee['id']}", json={"statut": "annulee"})
    autre = _reserver(client_bob, item_velo["id"], 20, 25)
    cloturee = client_alice.post(f"/reservations/{autre['id']}/cloture")

    assert creee["je_participe"] is True
    assert lue.json()["je_participe"] is True
    assert annulee.json()["je_participe"] is True
    assert cloturee.status_code == 200
    assert cloturee.json()["je_participe"] is True


# US-01 : écrire un message dans le fil d'une réservation


def test_ac_01_1_emprunteur_envoie_un_message_renvoie_201_avec_auteur_et_date(
    db: Session, client_bob: TestClient, bob: User, reservation_active: dict[str, Any]
) -> None:
    contenu = "Je peux passer mardi à 18 h devant la BU ?"

    response = client_bob.post(_fil(reservation_active["id"]), json={"contenu": contenu})

    assert response.status_code == 201
    message = response.json()
    assert message["contenu"] == contenu
    assert message["auteur"] == {"id": bob.id, "display_name": "Bob"}
    assert message["created_at"]
    assert _contenus_en_base(db, reservation_active["id"]) == [contenu]


def test_ac_01_2_preteur_ouvre_la_discussion_renvoie_201(
    db: Session, client_alice: TestClient, alice: User, reservation_active: dict[str, Any]
) -> None:
    # Given : personne n'a encore écrit
    assert _contenus_en_base(db, reservation_active["id"]) == []

    # When
    response = client_alice.post(_fil(reservation_active["id"]), json={"contenu": "Bonjour Bob"})

    # Then
    assert response.status_code == 201
    assert response.json()["auteur"] == {"id": alice.id, "display_name": "Alice"}
    assert _contenus_en_base(db, reservation_active["id"]) == ["Bonjour Bob"]


def test_ac_01_3_message_sur_une_reservation_terminee_renvoie_201(
    db: Session, client_alice: TestClient, client_bob: TestClient, emprunt_termine: dict[str, Any]
) -> None:
    de_bob = client_bob.post(_fil(emprunt_termine["id"]), json={"contenu": "Merci !"})
    d_alice = client_alice.post(_fil(emprunt_termine["id"]), json={"contenu": "Avec plaisir"})

    assert de_bob.status_code == 201
    assert d_alice.status_code == 201
    assert _contenus_en_base(db, emprunt_termine["id"]) == ["Merci !", "Avec plaisir"]


def test_ac_01_4_message_sur_une_reservation_annulee_renvoie_201(
    db: Session,
    client_alice: TestClient,
    client_bob: TestClient,
    reservation_annulee: dict[str, Any],
) -> None:
    de_bob = client_bob.post(_fil(reservation_annulee["id"]), json={"contenu": "Désolé"})
    d_alice = client_alice.post(_fil(reservation_annulee["id"]), json={"contenu": "Pas grave"})

    assert de_bob.status_code == 201
    assert d_alice.status_code == 201
    assert _contenus_en_base(db, reservation_annulee["id"]) == ["Désolé", "Pas grave"]


def test_ac_01_5_anonyme_ne_peut_pas_ecrire_renvoie_401(
    db: Session, client: TestClient, reservation_active: dict[str, Any]
) -> None:
    response = client.post(_fil(reservation_active["id"]), json={"contenu": "Bonjour"})

    assert response.status_code == 401
    assert _contenus_en_base(db, reservation_active["id"]) == []


def test_ac_01_6_tiers_ne_peut_pas_ecrire_renvoie_403(
    db: Session,
    client_bob: TestClient,
    client_carol: TestClient,
    reservation_active: dict[str, Any],
) -> None:
    # Given : un fil qui contient déjà un message de Bob
    _envoyer(client_bob, reservation_active["id"], "Bonjour Alice")

    # When
    response = client_carol.post(_fil(reservation_active["id"]), json={"contenu": "Coucou"})

    # Then : refus, et le fil n'a pas changé
    assert response.status_code == 403
    assert _contenus_en_base(db, reservation_active["id"]) == ["Bonjour Alice"]


# Décision de la fiche : le refus d'accès passe avant la validation de forme.
@pytest.mark.parametrize(
    "corps",
    [{"contenu": ""}, {"contenu": "a" * 2001}, {"contenu": "ok", "inconnu": 1}, {}],
    ids=["vide", "trop_long", "champ_inconnu", "corps_vide"],
)
def test_ac_01_6_tiers_avec_message_invalide_renvoie_403_et_non_422(
    db: Session,
    client_carol: TestClient,
    reservation_active: dict[str, Any],
    corps: dict[str, Any],
) -> None:
    response = client_carol.post(_fil(reservation_active["id"]), json=corps)

    assert response.status_code == 403
    # Un tiers n'apprend rien des règles du fil.
    assert MESSAGE_LONGUEUR not in response.text
    assert _contenus_en_base(db, reservation_active["id"]) == []


def test_ac_01_7_message_sur_une_reservation_absente_renvoie_404(client_bob: TestClient) -> None:
    response = client_bob.post(_fil(999999), json={"contenu": "Bonjour"})

    assert response.status_code == 404
    assert "introuvable" in response.json()["detail"]


@pytest.mark.parametrize(
    "corps", [{"contenu": ""}, {}, {"contenu": None}], ids=["vide", "absent", "null"]
)
def test_ac_01_8_message_vide_renvoie_422(
    db: Session, client_bob: TestClient, reservation_active: dict[str, Any], corps: dict[str, Any]
) -> None:
    response = client_bob.post(_fil(reservation_active["id"]), json=corps)

    assert response.status_code == 422
    assert MESSAGE_LONGUEUR in response.json()["detail"][0]["msg"]
    assert _contenus_en_base(db, reservation_active["id"]) == []


def test_ac_01_9_message_de_2001_caracteres_renvoie_422(
    db: Session, client_bob: TestClient, reservation_active: dict[str, Any]
) -> None:
    response = client_bob.post(_fil(reservation_active["id"]), json={"contenu": "a" * 2001})

    assert response.status_code == 422
    assert MESSAGE_LONGUEUR in response.json()["detail"][0]["msg"]
    assert _contenus_en_base(db, reservation_active["id"]) == []


def test_ac_01_10_messages_de_1_et_de_2000_caracteres_renvoient_201(
    db: Session, client_bob: TestClient, reservation_active: dict[str, Any]
) -> None:
    court = client_bob.post(_fil(reservation_active["id"]), json={"contenu": "a"})
    long = client_bob.post(_fil(reservation_active["id"]), json={"contenu": "b" * 2000})

    assert court.status_code == 201
    assert long.status_code == 201
    assert _contenus_en_base(db, reservation_active["id"]) == ["a", "b" * 2000]


def test_ac_01_11_message_d_un_seul_espace_renvoie_201(
    db: Session, client_bob: TestClient, reservation_active: dict[str, Any]
) -> None:
    response = client_bob.post(_fil(reservation_active["id"]), json={"contenu": " "})

    assert response.status_code == 201
    # Les caractères sont comptés et gardés tels quels : l'espace n'est pas retiré.
    assert response.json()["contenu"] == " "
    assert _contenus_en_base(db, reservation_active["id"]) == [" "]


def test_ac_01_12_meme_message_envoye_deux_fois_donne_deux_messages(
    db: Session, client_bob: TestClient, reservation_active: dict[str, Any]
) -> None:
    premier = _envoyer(client_bob, reservation_active["id"], "ok")
    second = _envoyer(client_bob, reservation_active["id"], "ok")

    assert premier["id"] != second["id"]
    assert _contenus_en_base(db, reservation_active["id"]) == ["ok", "ok"]


def test_ac_01_13_auteur_dans_le_corps_renvoie_422(
    db: Session,
    client_bob: TestClient,
    alice: User,
    reservation_active: dict[str, Any],
) -> None:
    # When : Bob se désigne comme étant Alice
    corps = {"contenu": "Je suis d'accord", "auteur_id": alice.id}
    response = client_bob.post(_fil(reservation_active["id"]), json=corps)

    # Then : refus, donc rien dans le fil au nom d'Alice
    assert response.status_code == 422
    assert _contenus_en_base(db, reservation_active["id"]) == []


# US-02 : lire le fil d'une réservation


def _echange(client_alice: TestClient, client_bob: TestClient, reservation_id: int) -> list[str]:
    """Bob, Alice, puis Bob écrivent dans le fil ; renvoie les contenus dans l'ordre d'envoi."""
    contenus = ["Mardi 18 h devant la BU ?", "D'accord pour mardi", "Parfait, à mardi"]
    _envoyer(client_bob, reservation_id, contenus[0])
    _envoyer(client_alice, reservation_id, contenus[1])
    _envoyer(client_bob, reservation_id, contenus[2])
    return contenus


def test_ac_02_1_emprunteur_lit_tous_les_messages_du_plus_ancien_au_plus_recent(
    client_alice: TestClient, client_bob: TestClient, reservation_active: dict[str, Any]
) -> None:
    contenus = _echange(client_alice, client_bob, reservation_active["id"])

    response = client_bob.get(_fil(reservation_active["id"]))

    assert response.status_code == 200
    messages = response.json()
    assert [m["contenu"] for m in messages] == contenus
    assert [m["auteur"]["display_name"] for m in messages] == ["Bob", "Alice", "Bob"]
    assert all(m["created_at"] for m in messages)


def test_ac_02_2_preteur_lit_les_memes_messages_dans_le_meme_ordre(
    client_alice: TestClient, client_bob: TestClient, reservation_active: dict[str, Any]
) -> None:
    _echange(client_alice, client_bob, reservation_active["id"])

    vue_par_alice = client_alice.get(_fil(reservation_active["id"]))
    vue_par_bob = client_bob.get(_fil(reservation_active["id"]))

    assert vue_par_alice.status_code == 200
    assert len(vue_par_alice.json()) == 3
    assert vue_par_alice.json() == vue_par_bob.json()


def test_ac_02_3_fil_sans_message_renvoie_une_liste_vide(
    client_alice: TestClient, client_bob: TestClient, reservation_active: dict[str, Any]
) -> None:
    for lecteur in (client_bob, client_alice):
        response = lecteur.get(_fil(reservation_active["id"]))

        assert response.status_code == 200
        assert response.json() == []


@pytest.mark.parametrize("fin", ["cloture", "annulation"])
def test_ac_02_4_messages_toujours_lisibles_apres_cloture_ou_annulation(
    client_alice: TestClient, client_bob: TestClient, reservation_active: dict[str, Any], fin: str
) -> None:
    # Given : des messages écrits pendant que la réservation était active
    reservation_id = reservation_active["id"]
    contenus = _echange(client_alice, client_bob, reservation_id)
    if fin == "cloture":
        changement = client_alice.post(f"/reservations/{reservation_id}/cloture")
    else:
        changement = client_bob.patch(f"/reservations/{reservation_id}", json={"statut": "annulee"})
    assert changement.status_code == 200

    # When / Then : les deux participants les relisent tous
    for lecteur in (client_bob, client_alice):
        response = lecteur.get(_fil(reservation_id))

        assert response.status_code == 200
        assert [m["contenu"] for m in response.json()] == contenus


def test_ac_02_5_anonyme_ne_peut_pas_lire_renvoie_401(
    client: TestClient, client_bob: TestClient, reservation_active: dict[str, Any]
) -> None:
    _envoyer(client_bob, reservation_active["id"], "Rendez-vous secret")

    response = client.get(_fil(reservation_active["id"]))

    assert response.status_code == 401
    assert "Rendez-vous secret" not in response.text


def test_ac_02_6_tiers_ne_peut_pas_lire_renvoie_403_sans_message_ni_nombre(
    client_alice: TestClient,
    client_bob: TestClient,
    client_carol: TestClient,
    reservation_active: dict[str, Any],
) -> None:
    contenus = _echange(client_alice, client_bob, reservation_active["id"])

    response = client_carol.get(_fil(reservation_active["id"]))

    assert response.status_code == 403
    # Rien d'autre que le message de refus : ni contenu, ni nombre de messages.
    assert set(response.json()) == {"detail"}
    assert not any(contenu in response.text for contenu in contenus)
    assert str(len(contenus)) not in response.text


def test_ac_02_7_fil_d_une_reservation_absente_renvoie_404(client_bob: TestClient) -> None:
    response = client_bob.get(_fil(999999))

    assert response.status_code == 404
    assert "introuvable" in response.json()["detail"]


def test_ac_02_8_fil_limite_aux_messages_de_sa_reservation(
    client_bob: TestClient, item_velo: dict[str, Any]
) -> None:
    # Given : Bob a deux réservations du vélo, avec un message dans chaque fil
    premiere = _reserver(client_bob, item_velo["id"], 10, 15)
    seconde = _reserver(client_bob, item_velo["id"], 20, 25)
    _envoyer(client_bob, premiere["id"], "Pour la première")
    _envoyer(client_bob, seconde["id"], "Pour la seconde")

    # When
    response = client_bob.get(_fil(premiere["id"]))

    # Then
    assert [m["contenu"] for m in response.json()] == ["Pour la première"]


def test_ac_02_9_aucun_email_dans_le_fil(
    client_alice: TestClient, client_bob: TestClient, reservation_active: dict[str, Any]
) -> None:
    envoi = client_bob.post(_fil(reservation_active["id"]), json={"contenu": "Bonjour"})
    _envoyer(client_alice, reservation_active["id"], "Bonjour Bob")
    reponses = [envoi, client_bob.get(_fil(reservation_active["id"]))]
    reponses.append(client_alice.get(_fil(reservation_active["id"])))

    for response in reponses:
        assert response.status_code in (200, 201)
        assert "email" not in _cles(response.json())
        assert "@" not in response.text


def test_ac_02_10_contenu_avec_balises_rendu_tel_quel(
    client_alice: TestClient, client_bob: TestClient, reservation_active: dict[str, Any]
) -> None:
    _envoyer(client_bob, reservation_active["id"], "<b>mardi</b>")

    response = client_alice.get(_fil(reservation_active["id"]))

    # Le backend ne retire ni ne transforme rien : l'échappement est fait à l'affichage.
    assert [m["contenu"] for m in response.json()] == ["<b>mardi</b>"]


# Hors critère de la fiche : PostgreSQL refuse le caractère nul dans un texte, le schéma doit
# donc le refuser avant la base, sinon la requête finirait en 500.
@pytest.mark.parametrize("contenu", ["\x00", "avant\x00après"], ids=["seul", "au_milieu"])
def test_message_avec_caractere_nul_renvoie_422(
    db: Session, client_bob: TestClient, reservation_active: dict[str, Any], contenu: str
) -> None:
    response = client_bob.post(_fil(reservation_active["id"]), json={"contenu": contenu})

    assert response.status_code == 422
    assert MESSAGE_LONGUEUR in response.json()["detail"][0]["msg"]
    assert _contenus_en_base(db, reservation_active["id"]) == []
