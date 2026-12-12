from datetime import datetime, timezone
from importlib import import_module
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.db.database import get_db, get_demo_db
from app.core.security import create_access_token, hash_password, verify_password


auth_module = import_module("app.api.auth")


@pytest.fixture
def api_client():
    db = MagicMock()

    def override_get_db():
        yield db

    previous = app.dependency_overrides.copy()
    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[get_demo_db] = override_get_db
    try:
        with TestClient(app) as client:
            yield client, db
    finally:
        app.dependency_overrides.clear()
        app.dependency_overrides.update(previous)


def make_user(role="user", email="test.user@example.com"):
    return SimpleNamespace(
        id=42,
        name="Test User",
        email=email,
        role=role,
        password_hash=hash_password("CurrentPassword@2026"),
        created_at=datetime.now(timezone.utc),
    )


def auth_headers(user):
    return {"Authorization": f"Bearer {create_access_token(user.id)}"}


def test_change_password_requires_authentication(api_client):
    client, _ = api_client
    response = client.post(
        "/auth/change-password",
        json={
            "current_password": "CurrentPassword@2026",
            "new_password": "NewPassword@2026",
        },
    )
    assert response.status_code == 401


def test_change_password_success(api_client):
    client, db = api_client
    user = make_user()
    db.get.return_value = user

    response = client.post(
        "/auth/change-password",
        headers=auth_headers(user),
        json={
            "current_password": "CurrentPassword@2026",
            "new_password": "NewPassword@2026",
        },
    )

    assert response.status_code == 200
    assert response.json()["message"] == "Password updated successfully"
    assert verify_password("NewPassword@2026", user.password_hash)
    db.commit.assert_called_once()


def test_change_password_rejects_wrong_current_password(api_client):
    client, db = api_client
    user = make_user()
    original_hash = user.password_hash
    db.get.return_value = user

    response = client.post(
        "/auth/change-password",
        headers=auth_headers(user),
        json={
            "current_password": "WrongPassword@2026",
            "new_password": "NewPassword@2026",
        },
    )

    assert response.status_code == 400
    assert user.password_hash == original_hash
    db.commit.assert_not_called()


def test_demo_login_is_disabled_by_default(api_client, monkeypatch):
    client, db = api_client
    monkeypatch.setattr(auth_module, "DEMO_MODE", False)

    response = client.post("/auth/demo/user")

    assert response.status_code == 404
    db.scalar.assert_not_called()


@pytest.mark.parametrize(
    ("role", "email"),
    [
        ("user", "demo.user@example.com"),
        ("admin", "demo.admin@example.com"),
    ],
)
def test_demo_login_returns_token_for_configured_role(
    api_client, monkeypatch, role, email
):
    client, db = api_client
    user = make_user(role=role, email=email)
    db.scalar.return_value = user

    monkeypatch.setattr(auth_module, "DEMO_MODE", True)
    monkeypatch.setattr(auth_module, "DEMO_DATABASE_CONFIRMATION", "isolated-demo-db")
    monkeypatch.setattr(auth_module, "DEMO_USER_EMAIL", "demo.user@example.com")
    monkeypatch.setattr(auth_module, "DEMO_ADMIN_EMAIL", "demo.admin@example.com")

    response = client.post(f"/auth/demo/{role}")

    assert response.status_code == 200
    data = response.json()
    assert data["access_token"]
    assert data["user"]["role"] == role
    assert data["user"]["email"] == email




def test_demo_account_cannot_change_password(api_client):
    client, db = api_client
    user = make_user()
    original_hash = user.password_hash
    db.get.return_value = user

    token = create_access_token(subject=user.id, database="demo")
    response = client.post(
        "/auth/change-password",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "current_password": "CurrentPassword@2026",
            "new_password": "NewPassword@2026",
        },
    )

    assert response.status_code == 403
    assert response.json()["detail"] == (
        "Password changes are disabled for demo accounts"
    )
    assert user.password_hash == original_hash
    db.commit.assert_not_called()
