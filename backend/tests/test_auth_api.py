from datetime import datetime, timezone
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest
import jwt
from fastapi.testclient import TestClient

from app.main import app
from app.db.database import get_db
from app.models import User
from app.core.security import (
    hash_password,
    create_access_token,
    decode_access_token,
)


@pytest.fixture
def api_client():
    db = MagicMock()

    def override_get_db():
        yield db

    previous_overrides = app.dependency_overrides.copy()
    app.dependency_overrides[get_db] = override_get_db

    try:
        with TestClient(app) as client:
            yield client, db
    finally:
        app.dependency_overrides.clear()
        app.dependency_overrides.update(previous_overrides)


def make_user(password="ParkEasy@2026"):
    return SimpleNamespace(
        id=42,
        name="Test User",
        email="test.user@example.com",
        password_hash=hash_password(password),
        role="user",
        created_at=datetime.now(timezone.utc),
    )


# --------------------------------------------------
# Registration API
# --------------------------------------------------

def test_register_user_successfully(api_client):
    client, db = api_client
    db.scalar.return_value = None

    def populate_user(user):
        user.id = 42
        user.role = "user"
        user.created_at = datetime.now(timezone.utc)

    db.refresh.side_effect = populate_user

    response = client.post(
        "/auth/register",
        json={
            "name": "  Test User  ",
            "email": "  TEST.USER@example.com  ",
            "password": "ParkEasy@2026",
        },
    )

    assert response.status_code == 201

    data = response.json()

    assert data["id"] == 42
    assert data["name"] == "Test User"
    assert data["email"] == "test.user@example.com"
    assert data["role"] == "user"

    assert "password" not in data
    assert "password_hash" not in data

    db.add.assert_called_once()
    db.commit.assert_called_once()


def test_registration_rejects_duplicate_email(api_client):
    client, db = api_client
    db.scalar.return_value = SimpleNamespace(id=1)

    response = client.post(
        "/auth/register",
        json={
            "name": "Test User",
            "email": "test.user@example.com",
            "password": "ParkEasy@2026",
        },
    )

    assert response.status_code == 409
    assert response.json()["detail"] == "Email is already registered"

    db.add.assert_not_called()
    db.commit.assert_not_called()


def test_registration_rejects_invalid_input(api_client):
    client, db = api_client

    response = client.post(
        "/auth/register",
        json={
            "name": "A",
            "email": "test.user@example.com",
            "password": "123",
        },
    )

    assert response.status_code == 422
    db.scalar.assert_not_called()
    db.add.assert_not_called()


# --------------------------------------------------
# Login API
# --------------------------------------------------

def test_login_successfully_returns_access_token(api_client):
    client, db = api_client
    user = make_user()

    db.scalar.return_value = user

    response = client.post(
        "/auth/login",
        json={
            "email": "  TEST.USER@example.com  ",
            "password": "ParkEasy@2026",
        },
    )

    assert response.status_code == 200

    data = response.json()

    assert data["token_type"] == "bearer"
    assert data["access_token"]

    assert data["user"]["id"] == 42
    assert data["user"]["email"] == "test.user@example.com"

    payload = decode_access_token(data["access_token"])
    assert payload["sub"] == "42"

    statement = db.scalar.call_args.args[0]
    compiled = statement.compile()

    assert "test.user@example.com" in compiled.params.values()


def test_login_rejects_unknown_email(api_client):
    client, db = api_client
    db.scalar.return_value = None

    response = client.post(
        "/auth/login",
        json={
            "email": "unknown@example.com",
            "password": "ParkEasy@2026",
        },
    )

    assert response.status_code == 401
    assert response.json()["detail"] == "Incorrect email or password"
    assert response.headers["www-authenticate"] == "Bearer"


def test_login_rejects_wrong_password(api_client):
    client, db = api_client
    db.scalar.return_value = make_user()

    response = client.post(
        "/auth/login",
        json={
            "email": "test.user@example.com",
            "password": "WrongPassword@2026",
        },
    )

    assert response.status_code == 401
    assert response.json()["detail"] == "Incorrect email or password"


def test_login_rejects_invalid_request_body(api_client):
    client, db = api_client

    response = client.post(
        "/auth/login",
        json={
            "email": "test.user@example.com",
            "password": "123",
        },
    )

    assert response.status_code == 422
    db.scalar.assert_not_called()


# --------------------------------------------------
# Current user profile API
# --------------------------------------------------

def test_profile_requires_authentication(api_client):
    client, db = api_client

    response = client.get("/auth/me")

    assert response.status_code == 401
    assert response.json()["detail"] == (
        "Invalid or expired authentication token"
    )

    db.get.assert_not_called()


def test_authenticated_user_can_access_profile(api_client):
    client, db = api_client
    user = make_user()

    db.get.return_value = user

    token = create_access_token(subject=user.id)

    response = client.get(
        "/auth/me",
        headers={
            "Authorization": f"Bearer {token}",
        },
    )

    assert response.status_code == 200

    data = response.json()

    assert data["id"] == 42
    assert data["name"] == "Test User"
    assert data["email"] == "test.user@example.com"
    assert data["role"] == "user"

    assert "password_hash" not in data

    db.get.assert_called_once_with(User, 42)


def test_profile_rejects_malformed_token(api_client):
    client, db = api_client

    response = client.get(
        "/auth/me",
        headers={
            "Authorization": "Bearer invalid.token.value",
        },
    )

    assert response.status_code == 401
    db.get.assert_not_called()


def test_profile_rejects_expired_token(api_client):
    client, db = api_client

    token = create_access_token(
        subject=42,
        expires_delta=__import__("datetime").timedelta(seconds=-1),
    )

    response = client.get(
        "/auth/me",
        headers={
            "Authorization": f"Bearer {token}",
        },
    )

    assert response.status_code == 401
    db.get.assert_not_called()


def test_profile_rejects_token_for_nonexistent_user(api_client):
    client, db = api_client
    db.get.return_value = None

    token = create_access_token(subject=999)

    response = client.get(
        "/auth/me",
        headers={
            "Authorization": f"Bearer {token}",
        },
    )

    assert response.status_code == 401
    db.get.assert_called_once_with(User, 999)
