from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.api import admin as admin_api
from app.db.database import get_db
from app.models import User
from app.core.security import create_access_token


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


def make_user(role="user"):
    return SimpleNamespace(
        id=42,
        name="Test User",
        email="test.user@example.com",
        role=role,
    )


def make_auth_headers(user_id=42):
    token = create_access_token(subject=user_id)
    return {"Authorization": f"Bearer {token}"}


def test_admin_dashboard_requires_authentication(api_client):
    client, db = api_client

    response = client.get("/admin/dashboard")

    assert response.status_code == 401
    assert response.json()["detail"] == (
        "Invalid or expired authentication token"
    )

    db.get.assert_not_called()


def test_normal_user_cannot_access_admin_dashboard(api_client, monkeypatch):
    client, db = api_client
    db.get.return_value = make_user(role="user")

    dashboard_mock = MagicMock(return_value={"users": 10})
    monkeypatch.setattr(
        admin_api,
        "get_admin_dashboard_stats",
        dashboard_mock,
    )

    response = client.get(
        "/admin/dashboard",
        headers=make_auth_headers(),
    )

    assert response.status_code == 403
    assert response.json()["detail"] == "Admin access required"

    dashboard_mock.assert_not_called()


def test_admin_can_access_dashboard(api_client, monkeypatch):
    client, db = api_client
    db.get.return_value = make_user(role="admin")

    expected_data = {
        "total_users": 10,
        "total_parking_lots": 5,
        "total_bookings": 25,
    }

    dashboard_mock = MagicMock(return_value=expected_data)
    monkeypatch.setattr(
        admin_api,
        "get_admin_dashboard_stats",
        dashboard_mock,
    )

    response = client.get(
        "/admin/dashboard",
        headers=make_auth_headers(),
    )

    assert response.status_code == 200
    assert response.json() == expected_data

    db.get.assert_called_once_with(User, 42)
    dashboard_mock.assert_called_once_with(db)


def test_admin_dashboard_rejects_invalid_token(api_client, monkeypatch):
    client, db = api_client

    dashboard_mock = MagicMock(return_value={})
    monkeypatch.setattr(
        admin_api,
        "get_admin_dashboard_stats",
        dashboard_mock,
    )

    response = client.get(
        "/admin/dashboard",
        headers={"Authorization": "Bearer invalid.token.value"},
    )

    assert response.status_code == 401
    dashboard_mock.assert_not_called()
    db.get.assert_not_called()
