from datetime import datetime, timedelta, timezone

import jwt
import pytest

from app.config import settings


def test_register_login_me(client, headers):
    response = client.get("/api/auth/me/", headers=headers)
    assert response.status_code == 200
    assert response.json()["username"] == "ali"
    assert "password" not in response.json()
    assert "hashed_password" not in response.json()


def test_duplicate_username(client, headers):
    result = client.post("/api/auth/register/", json={"username": "ALI", "full_name": "Ali", "password": "testpass123"})
    assert result.status_code == 409


@pytest.mark.parametrize("username,password", [("ali", "wrong"), ("missing", "testpass123")])
def test_wrong_login(client, headers, username, password):
    assert client.post("/api/auth/login/", data={"username": username, "password": password}).status_code == 401


@pytest.mark.parametrize("path", ["/api/auth/me/", "/api/debts/", "/api/settings/", "/api/monitoring/", "/api/debts/reminders/"])
def test_auth_required(client, path):
    assert client.get(path).status_code == 401


def test_bad_and_expired_token(client, headers):
    expired = jwt.encode({"sub": "1", "exp": datetime.now(timezone.utc) - timedelta(seconds=1)}, settings.secret_key, algorithm="HS256")
    for token in ("broken", expired):
        assert client.get("/api/auth/me/", headers={"Authorization": f"Bearer {token}"}).status_code == 401


def test_short_password(client):
    assert client.post("/api/auth/register/", json={"username": "test", "full_name": "Test", "password": "123"}).status_code == 422
