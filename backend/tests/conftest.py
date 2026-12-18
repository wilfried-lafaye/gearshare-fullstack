from collections.abc import Iterator
from datetime import date, timedelta
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine, create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.api.deps import get_db
from app.core.config import settings
from app.core.security import create_access_token
from app.main import app
from app.models import Base, User


@pytest.fixture(scope="session")
def engine() -> Iterator[Engine]:
    """Moteur de la base de test, schéma recréé une fois pour toute la session."""
    # Garde-fou : drop_all efface tout, il ne doit jamais viser la base de développement.
    assert settings.test_database_url, "TEST_DATABASE_URL n'est pas définie"
    assert settings.test_database_url != settings.database_url, "la base de test doit être distincte"
    engine = create_engine(settings.test_database_url)
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    yield engine
    Base.metadata.drop_all(engine)
    engine.dispose()


@pytest.fixture
def db(engine: Engine) -> Iterator[Session]:
    """Une session par test, dans une transaction annulée à la fin."""
    connection = engine.connect()
    transaction = connection.begin()
    session = sessionmaker(bind=connection, autoflush=False)()

    yield session

    session.close()
    transaction.rollback()  # tout ce que le test a écrit disparaît
    connection.close()


@pytest.fixture
def client(db: Session) -> Iterator[TestClient]:
    """Client de test : l'application reçoit la session de test à la place de `SessionLocal`."""
    app.dependency_overrides[get_db] = lambda: db
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()


@pytest.fixture
def alice(db: Session) -> User:
    """Propriétaire des items des tests."""
    user = User(email="alice@esiee.fr", display_name="Alice", password_hash="x")
    db.add(user)
    db.flush()
    return user


@pytest.fixture
def bob(db: Session) -> User:
    """Emprunteur des réservations des tests."""
    user = User(email="bob@esiee.fr", display_name="Bob", password_hash="x")
    db.add(user)
    db.flush()
    return user


@pytest.fixture
def carol(db: Session) -> User:
    """Tiers : ni propriétaire ni emprunteuse dans les tests."""
    user = User(email="carol@esiee.fr", display_name="Carol", password_hash="x")
    db.add(user)
    db.flush()
    return user


def _bearer(user: User) -> dict[str, str]:
    """En-tête d'authentification : le jeton est fabriqué directement, sans passer par le login."""
    return {"Authorization": f"Bearer {create_access_token(user.id)}"}


# Chaque identité a sa propre instance de TestClient : avec un client partagé, un test qui
# demande `client` et `client_alice` n'aurait plus de client anonyme.
# Les trois dépendent de `client` sans s'en servir : c'est lui qui branche la base de test.
@pytest.fixture
def client_alice(client: TestClient, alice: User) -> TestClient:
    return TestClient(app, headers=_bearer(alice))


@pytest.fixture
def client_bob(client: TestClient, bob: User) -> TestClient:
    return TestClient(app, headers=_bearer(bob))


@pytest.fixture
def client_carol(client: TestClient, carol: User) -> TestClient:
    return TestClient(app, headers=_bearer(carol))


@pytest.fixture
def item_velo(client_alice: TestClient) -> dict[str, Any]:
    """Un item d'Alice déjà créé, renvoyé tel que l'API l'expose."""
    corps = {
        "titre": "Vélo de ville",
        "description": "Trois vitesses",
        "tarif_jour": 8.5,
    }
    response = client_alice.post("/items", json=corps)
    assert response.status_code == 201
    return response.json()


@pytest.fixture
def reservation_active(client_bob: TestClient, item_velo: dict[str, Any]) -> dict[str, Any]:
    """Bob a réservé le vélo d'Alice du jour +10 au jour +15 : une réservation active."""
    corps = {
        "item_id": item_velo["id"],
        "date_debut": str(date.today() + timedelta(days=10)),
        "date_fin": str(date.today() + timedelta(days=15)),
    }
    response = client_bob.post("/reservations", json=corps)
    assert response.status_code == 201
    return response.json()


@pytest.fixture
def emprunt_termine(
    client_alice: TestClient, reservation_active: dict[str, Any]
) -> dict[str, Any]:
    """L'emprunt du vélo d'Alice par Bob, clôturé par Alice : il peut recevoir un avis."""
    response = client_alice.post(f"/reservations/{reservation_active['id']}/cloture")
    assert response.status_code == 200
    return response.json()


@pytest.fixture
def reservation_annulee(
    client_bob: TestClient, reservation_active: dict[str, Any]
) -> dict[str, Any]:
    """La réservation du vélo d'Alice par Bob, annulée par Bob.

    Construite sur `reservation_active`, comme `emprunt_termine` : c'est la même réservation,
    un test ne peut donc pas demander les deux à la fois.
    """
    response = client_bob.patch(
        f"/reservations/{reservation_active['id']}", json={"statut": "annulee"}
    )
    assert response.status_code == 200
    return response.json()
