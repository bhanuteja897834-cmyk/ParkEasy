from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.api import admin as admin_api
from app.db.database import get_db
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


def make_headers(user_id=42):
    token = create_access_token(subject=user_id)
    return {"Authorization": f"Bearer {token}"}


def set_user(db, role="user"):
    db.get.return_value = SimpleNamespace(
        id=42,
        name="Test User",
        email="test.user@example.com",
        role=role,
    )


def test_admin_bookings_requires_authentication(api_client, monkeypatch):
    client, db = api_client

    service = MagicMock(return_value={
        "items": [],
        "total": 0,
        "skip": 0,
        "limit": 20,
    })
    monkeypatch.setattr(admin_api, "get_admin_bookings", service)

    response = client.get("/admin/bookings")

    assert response.status_code == 401
    service.assert_not_called()
    db.get.assert_not_called()


def test_normal_user_cannot_list_admin_bookings(api_client, monkeypatch):
    client, db = api_client
    set_user(db, role="user")

    service = MagicMock(return_value={})
    monkeypatch.setattr(admin_api, "get_admin_bookings", service)

    response = client.get(
        "/admin/bookings",
        headers=make_headers(),
    )

    assert response.status_code == 403
    assert response.json()["detail"] == "Admin access required"
    service.assert_not_called()


def test_admin_can_list_bookings_with_filters(api_client, monkeypatch):
    client, db = api_client
    set_user(db, role="admin")

    expected = {
        "items": [],
        "total": 12,
        "skip": 5,
        "limit": 10,
    }

    service = MagicMock(return_value=expected)
    monkeypatch.setattr(admin_api, "get_admin_bookings", service)

    response = client.get(
        "/admin/bookings",
        params={
            "skip": 5,
            "limit": 10,
            "status": "confirmed",
            "lot_id": 1,
        },
        headers=make_headers(),
    )

    assert response.status_code == 200
    assert response.json() == expected

    service.assert_called_once_with(
        db=db,
        skip=5,
        limit=10,
        status_filter="confirmed",
        lot_id=1,
    )


def test_admin_bookings_default_parameters(api_client, monkeypatch):
    client, db = api_client
    set_user(db, role="admin")

    service = MagicMock(return_value={
        "items": [],
        "total": 0,
        "skip": 0,
        "limit": 20,
    })
    monkeypatch.setattr(admin_api, "get_admin_bookings", service)

    response = client.get(
        "/admin/bookings",
        headers=make_headers(),
    )

    assert response.status_code == 200
    service.assert_called_once_with(
        db=db,
        skip=0,
        limit=20,
        status_filter=None,
        lot_id=None,
    )


@pytest.mark.parametrize(
    "params",
    [
        {"skip": -1},
        {"limit": 0},
        {"limit": 101},
        {"status": "unknown"},
        {"lot_id": 0},
    ],
)
def test_admin_bookings_reject_invalid_filters(
    api_client,
    monkeypatch,
    params,
):
    client, db = api_client
    set_user(db, role="admin")

    service = MagicMock(return_value={})
    monkeypatch.setattr(admin_api, "get_admin_bookings", service)

    response = client.get(
        "/admin/bookings",
        params=params,
        headers=make_headers(),
    )

    assert response.status_code == 422
    service.assert_not_called()
