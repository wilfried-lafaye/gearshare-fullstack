from datetime import datetime, timedelta, timezone

import jwt
import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.security import create_access_token
from app.models import User

INSCRIPTION = {
    "email": "dave@esiee.fr",
    "password": "motdepasse-dave",
    "display_name": "Dave",
}


@pytest.fixture
def dave(client: TestClient) -> dict:
    """Un compte créé par l'API, donc avec un vrai condensat : on peut s'y connecter."""
    response = client.post("/auth/register", json=INSCRIPTION)
    assert response.status_code == 201
    return response.json()


# POST /auth/register


def test_inscription_valide_renvoie_201_sans_mot_de_passe(client: TestClient) -> None:
    response = client.post("/auth/register", json=INSCRIPTION)

    # Then : ni le mot de passe ni son condensat ne sortent de l'API
    assert response.status_code == 201
    corps = response.json()
    assert corps["email"] == "dave@esiee.fr"
    assert "password" not in corps
    assert "password_hash" not in corps


def test_inscription_stocke_un_condensat_et_pas_le_mot_de_passe(
    client: TestClient, db: Session, dave: dict
) -> None:
    user = db.get(User, dave["id"])

    assert user.password_hash.startswith("pbkdf2_sha256$600000$")
    assert INSCRIPTION["password"] not in user.password_hash


def test_inscription_avec_un_email_deja_pris_renvoie_409(client: TestClient, dave: dict) -> None:
    response = client.post("/auth/register", json=INSCRIPTION)

    assert response.status_code == 409


def test_inscription_avec_un_email_invalide_renvoie_422(client: TestClient) -> None:
    corps = {"email": "pas-un-email", "password": "motdepasse-dave", "display_name": "Dave"}

    response = client.post("/auth/register", json=corps)

    assert response.status_code == 422


def test_inscription_avec_un_mot_de_passe_trop_court_renvoie_422(client: TestClient) -> None:
    corps = {"email": "dave@esiee.fr", "password": "abcd", "display_name": "Dave"}

    response = client.post("/auth/register", json=corps)

    assert response.status_code == 422


def test_inscription_avec_un_mot_de_passe_trop_long_renvoie_422(client: TestClient) -> None:
    corps = {"email": "dave@esiee.fr", "password": "x" * 200, "display_name": "Dave"}

    response = client.post("/auth/register", json=corps)

    assert response.status_code == 422


# POST /auth/login


def test_connexion_valide_renvoie_un_jeton_utilisable(client: TestClient, dave: dict) -> None:
    # When : le formulaire OAuth2 porte l'email dans le champ `username`
    identifiants = {"username": INSCRIPTION["email"], "password": INSCRIPTION["password"]}
    response = client.post("/auth/login", data=identifiants)

    # Then : le jeton renvoyé identifie bien Dave
    assert response.status_code == 200
    corps = response.json()
    assert corps["token_type"] == "bearer"
    assert corps["expires_in"] == settings.jwt_expire_minutes * 60
    en_tete = {"Authorization": f"Bearer {corps['access_token']}"}
    assert client.get("/auth/me", headers=en_tete).json() == dave


def test_connexion_refusee_ne_distingue_pas_les_deux_causes(client: TestClient, dave: dict) -> None:
    # When : un mauvais mot de passe, puis un email qui n'existe pas
    mauvais_mot_de_passe = client.post(
        "/auth/login", data={"username": INSCRIPTION["email"], "password": "mauvais-mot-de-passe"}
    )
    email_inconnu = client.post(
        "/auth/login", data={"username": "personne@esiee.fr", "password": INSCRIPTION["password"]}
    )

    # Then : même code, même corps, même en-tête : impossible de deviner si un compte existe
    for response in (mauvais_mot_de_passe, email_inconnu):
        assert response.status_code == 401
        assert response.headers["WWW-Authenticate"] == "Bearer"
    assert mauvais_mot_de_passe.json() == email_inconnu.json()


def test_connexion_avec_un_condensat_malforme_renvoie_401(client: TestClient, alice: User) -> None:
    # Given : le password_hash d'Alice vaut "x" (fixture), comme l'utilisateur de démonstration
    response = client.post("/auth/login", data={"username": alice.email, "password": "x"})

    # Then : un refus propre, pas une erreur 500
    assert response.status_code == 401


# GET /auth/me et get_current_user


def test_me_renvoie_l_utilisateur_connecte(client_alice: TestClient, alice: User) -> None:
    response = client_alice.get("/auth/me")

    assert response.status_code == 200
    assert response.json() == {"id": alice.id, "email": alice.email, "display_name": "Alice"}


# Le même 401 quelle que soit la cause : aucun indice sur la raison du refus.


def _est_le_401_commun(response) -> None:
    assert response.status_code == 401
    assert response.headers["WWW-Authenticate"] == "Bearer"
    assert response.json() == {"detail": "Identifiants invalides"}


def test_me_sans_jeton_renvoie_401(client: TestClient) -> None:
    response = client.get("/auth/me")

    _est_le_401_commun(response)


def test_me_avec_un_jeton_malforme_renvoie_401(client: TestClient) -> None:
    response = client.get("/auth/me", headers={"Authorization": "Bearer nimportequoi"})

    _est_le_401_commun(response)


def test_me_avec_un_jeton_expire_renvoie_401(client: TestClient, alice: User) -> None:
    # Given : un jeton correctement signé, mais expiré depuis une minute
    expiration = datetime.now(timezone.utc) - timedelta(minutes=1)
    jeton = jwt.encode(
        {"sub": str(alice.id), "exp": expiration}, settings.jwt_secret, algorithm="HS256"
    )

    # When
    response = client.get("/auth/me", headers={"Authorization": f"Bearer {jeton}"})

    # Then
    _est_le_401_commun(response)


def test_me_avec_un_jeton_signe_par_un_autre_secret_renvoie_401(
    client: TestClient, alice: User
) -> None:
    # Given : un jeton au bon format et non expiré, mais signé avec un secret qui n'est pas le nôtre
    expiration = datetime.now(timezone.utc) + timedelta(minutes=60)
    jeton = jwt.encode(
        {"sub": str(alice.id), "exp": expiration}, "un-autre-secret", algorithm="HS256"
    )

    # When
    response = client.get("/auth/me", headers={"Authorization": f"Bearer {jeton}"})

    # Then
    _est_le_401_commun(response)


def test_me_avec_le_jeton_d_un_utilisateur_disparu_renvoie_401(client: TestClient) -> None:
    # Given : un jeton valide, mais pour un utilisateur qui n'existe pas en base
    jeton = create_access_token(999999)

    # When
    response = client.get("/auth/me", headers={"Authorization": f"Bearer {jeton}"})

    # Then
    _est_le_401_commun(response)
