from datetime import datetime, timezone
from decimal import Decimal
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.api import parking_lots as parking_lots_api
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


def make_lot(lot_id=1):
    return SimpleNamespace(
        id=lot_id,
        name="ParkEasy Central",
        address="Dhanbad, Jharkhand",
        hourly_rate=Decimal("30.00"),
        created_at=datetime.now(timezone.utc),
    )


def make_auth_headers(user_id=42):
    token = create_access_token(subject=user_id)
    return {"Authorization": f"Bearer {token}"}


def authenticate_admin(db):
    db.get.return_value = SimpleNamespace(
        id=42,
        role="admin",
    )


# --------------------------------------------------
# List parking lots
# --------------------------------------------------

def test_list_parking_lots_successfully(api_client, monkeypatch):
    client, db = api_client

    expected_lots = [make_lot(1), make_lot(2)]

    service_mock = MagicMock(return_value=expected_lots)
    monkeypatch.setattr(
        parking_lots_api,
        "get_all_parking_lots",
        service_mock,
    )

    response = client.get("/parking-lots?skip=2&limit=5")

    assert response.status_code == 200
    assert len(response.json()) == 2
    assert response.json()[0]["name"] == "ParkEasy Central"
    assert Decimal(response.json()[0]["hourly_rate"]) == Decimal("30.00")

    service_mock.assert_called_once_with(db, 2, 5)


@pytest.mark.parametrize(
    "params",
    [
        {"skip": -1},
        {"limit": 0},
        {"limit": 101},
    ],
)
def test_list_parking_lots_rejects_invalid_pagination(api_client, params):
    client, db = api_client

    response = client.get("/parking-lots", params=params)

    assert response.status_code == 422
    db.execute.assert_not_called()


# --------------------------------------------------
# Get parking lot by ID
# --------------------------------------------------

def test_get_parking_lot_successfully(api_client, monkeypatch):
    client, db = api_client

    service_mock = MagicMock(return_value=make_lot(7))
    monkeypatch.setattr(
        parking_lots_api,
        "get_parking_lot_by_id",
        service_mock,
    )

    response = client.get("/parking-lots/7")

    assert response.status_code == 200
    assert response.json()["id"] == 7
    assert response.json()["name"] == "ParkEasy Central"

    service_mock.assert_called_once_with(db, 7)


def test_get_parking_lot_returns_404_when_missing(api_client, monkeypatch):
    client, db = api_client

    service_mock = MagicMock(return_value=None)
    monkeypatch.setattr(
        parking_lots_api,
        "get_parking_lot_by_id",
        service_mock,
    )

    response = client.get("/parking-lots/999")

    assert response.status_code == 404
    assert response.json()["detail"] == "Parking lot not found"


# --------------------------------------------------
# Create parking lot
# --------------------------------------------------

def test_create_parking_lot_successfully(api_client, monkeypatch):
    client, db = api_client
    authenticate_admin(db)

    service_mock = MagicMock(return_value=make_lot(10))
    monkeypatch.setattr(
        parking_lots_api,
        "create_parking_lot",
        service_mock,
    )

    response = client.post(
        "/parking-lots",
        headers=make_auth_headers(),
        json={
            "name": "ParkEasy Central",
            "address": "Dhanbad, Jharkhand",
            "hourly_rate": "30.00",
        },
    )

    assert response.status_code == 201
    assert response.json()["id"] == 10
    assert response.json()["name"] == "ParkEasy Central"

    service_mock.assert_called_once()


def test_normal_user_cannot_create_parking_lot(api_client, monkeypatch):
    client, db = api_client

    db.get.return_value = SimpleNamespace(
        id=42,
        role="user",
    )

    service_mock = MagicMock(return_value=make_lot())
    monkeypatch.setattr(
        parking_lots_api,
        "create_parking_lot",
        service_mock,
    )

    response = client.post(
        "/parking-lots",
        headers=make_auth_headers(),
        json={
            "name": "ParkEasy Central",
            "address": "Dhanbad, Jharkhand",
            "hourly_rate": "30.00",
        },
    )

    assert response.status_code == 403
    assert response.json()["detail"] == "Admin access required"

    service_mock.assert_not_called()


def test_create_parking_lot_rejects_invalid_input(api_client, monkeypatch):
    client, db = api_client
    authenticate_admin(db)

    service_mock = MagicMock()
    monkeypatch.setattr(
        parking_lots_api,
        "create_parking_lot",
        service_mock,
    )

    response = client.post(
        "/parking-lots",
        headers=make_auth_headers(),
        json={
            "name": "A",
            "address": "Dhanbad",
            "hourly_rate": "-10",
        },
    )

    assert response.status_code == 422
    service_mock.assert_not_called()


# --------------------------------------------------
# Update parking lot
# --------------------------------------------------

def test_update_parking_lot_successfully(api_client, monkeypatch):
    client, db = api_client
    authenticate_admin(db)

    service_mock = MagicMock(return_value=make_lot(5))
    monkeypatch.setattr(
        parking_lots_api,
        "update_parking_lot",
        service_mock,
    )

    response = client.patch(
        "/parking-lots/5",
        headers=make_auth_headers(),
        json={
            "name": "Updated Parking Center",
            "hourly_rate": "45.00",
        },
    )

    assert response.status_code == 200
    assert response.json()["id"] == 5

    service_mock.assert_called_once()


def test_update_parking_lot_returns_404_when_missing(api_client, monkeypatch):
    client, db = api_client
    authenticate_admin(db)

    service_mock = MagicMock(return_value=None)
    monkeypatch.setattr(
        parking_lots_api,
        "update_parking_lot",
        service_mock,
    )

    response = client.patch(
        "/parking-lots/999",
        headers=make_auth_headers(),
        json={"name": "Updated Parking Center"},
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Parking lot not found"


# --------------------------------------------------
# Delete parking lot
# --------------------------------------------------

def test_delete_parking_lot_successfully(api_client, monkeypatch):
    client, db = api_client
    authenticate_admin(db)

    service_mock = MagicMock(return_value=True)
    monkeypatch.setattr(
        parking_lots_api,
        "delete_parking_lot",
        service_mock,
    )

    response = client.delete(
        "/parking-lots/5",
        headers=make_auth_headers(),
    )

    assert response.status_code == 204
    assert response.content == b""

    service_mock.assert_called_once_with(db, 5)


def test_delete_parking_lot_returns_404_when_missing(api_client, monkeypatch):
    client, db = api_client
    authenticate_admin(db)

    service_mock = MagicMock(return_value=False)
    monkeypatch.setattr(
        parking_lots_api,
        "delete_parking_lot",
        service_mock,
    )

    response = client.delete(
        "/parking-lots/999",
        headers=make_auth_headers(),
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Parking lot not found"


def test_delete_parking_lot_returns_409_on_conflict(api_client, monkeypatch):
    client, db = api_client
    authenticate_admin(db)

    service_mock = MagicMock(
        side_effect=ValueError("Parking lot contains active slots")
    )
    monkeypatch.setattr(
        parking_lots_api,
        "delete_parking_lot",
        service_mock,
    )

    response = client.delete(
        "/parking-lots/5",
        headers=make_auth_headers(),
    )

    assert response.status_code == 409
    assert response.json()["detail"] == (
        "Parking lot contains active slots"
    )
