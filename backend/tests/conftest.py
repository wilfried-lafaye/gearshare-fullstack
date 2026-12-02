from collections.abc import Iterator
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine, create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.api.deps import get_db
from app.core.config import settings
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
def item_velo(client: TestClient, alice: User) -> dict[str, Any]:
    """Un item déjà créé, renvoyé tel que l'API l'expose."""
    corps = {
        "owner_id": alice.id,
        "titre": "Vélo de ville",
        "description": "Trois vitesses",
        "tarif_jour": 8.5,
    }
    response = client.post("/items", json=corps)
    assert response.status_code == 201
    return response.json()
