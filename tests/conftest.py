import os

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

os.environ["SECRET_KEY"] = "test-only-secret-key-with-at-least-32-characters"
os.environ["DATABASE_URL"] = "sqlite://"

from app.database import Base, get_db
from app.main import app


@pytest.fixture
def client():
    # TEST_DATABASE_URL faqat alohida, bo'sh test PostgreSQL bazasi uchun!
    url = os.getenv("TEST_DATABASE_URL", "sqlite://")
    options = {"connect_args": {"check_same_thread": False}, "poolclass": StaticPool} if url == "sqlite://" else {}
    engine = create_engine(url, **options)
    Base.metadata.create_all(engine)
    sessions = sessionmaker(engine, expire_on_commit=False)

    def override_db():
        with sessions() as session:
            yield session

    app.dependency_overrides[get_db] = override_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()
    Base.metadata.drop_all(engine)
    engine.dispose()


def login_user(client, username="ali"):
    result = client.post("/api/auth/register/", json={"username": username, "full_name": "Ali Valiyev", "password": "testpass123"})
    assert result.status_code == 201
    token = client.post("/api/auth/login/", data={"username": username, "password": "testpass123"})
    assert token.status_code == 200
    return {"Authorization": "Bearer " + token.json()["access_token"]}


@pytest.fixture
def headers(client):
    return login_user(client)


@pytest.fixture
def debt_data():
    return {"debt_type": "owed_to", "person_name": "Vali Aliyev", "amount": "100.50", "currency": "UZS",
            "description": "Yo'l xarajati", "borrowed_at": "2026-01-01T10:00:00+05:00",
            "due_at": "2026-01-10T10:00:00+05:00"}
