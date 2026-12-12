from datetime import datetime, timezone
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.api import parking_slots as parking_slots_api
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


def make_slot(slot_id=1):
    return SimpleNamespace(
        id=slot_id,
        lot_id=1,
        slot_number="A1",
        slot_type="standard",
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
# Create parking slot
# --------------------------------------------------

def test_create_parking_slot_successfully(api_client, monkeypatch):
    client, db = api_client
    authenticate_admin(db)

    service_mock = MagicMock(return_value=make_slot(10))
    monkeypatch.setattr(
        parking_slots_api,
        "create_parking_slot",
        service_mock,
    )

    response = client.post(
        "/parking-slots",
        headers=make_auth_headers(),
        json={
            "lot_id": 1,
            "slot_number": "A1",
            "slot_type": "standard",
        },
    )

    assert response.status_code == 201
    assert response.json()["id"] == 10
    assert response.json()["lot_id"] == 1
    assert response.json()["slot_number"] == "A1"
    assert response.json()["slot_type"] == "standard"

    service_mock.assert_called_once()


def test_normal_user_cannot_create_parking_slot(api_client, monkeypatch):
    client, db = api_client
    db.get.return_value = SimpleNamespace(id=42, role="user")

    service_mock = MagicMock(return_value=make_slot())
    monkeypatch.setattr(
        parking_slots_api,
        "create_parking_slot",
        service_mock,
    )

    response = client.post(
        "/parking-slots",
        headers=make_auth_headers(),
        json={
            "lot_id": 1,
            "slot_number": "A1",
            "slot_type": "standard",
        },
    )

    assert response.status_code == 403
    assert response.json()["detail"] == "Admin access required"

    service_mock.assert_not_called()


def test_create_slot_returns_404_when_lot_missing(api_client, monkeypatch):
    client, db = api_client
    authenticate_admin(db)

    service_mock = MagicMock(
        side_effect=LookupError("Parking lot not found")
    )
    monkeypatch.setattr(
        parking_slots_api,
        "create_parking_slot",
        service_mock,
    )

    response = client.post(
        "/parking-slots",
        headers=make_auth_headers(),
        json={
            "lot_id": 999,
            "slot_number": "A1",
            "slot_type": "standard",
        },
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Parking lot not found"


def test_create_slot_returns_409_on_conflict(api_client, monkeypatch):
    client, db = api_client
    authenticate_admin(db)

    service_mock = MagicMock(
        side_effect=ValueError("Slot number already exists in this lot")
    )
    monkeypatch.setattr(
        parking_slots_api,
        "create_parking_slot",
        service_mock,
    )

    response = client.post(
        "/parking-slots",
        headers=make_auth_headers(),
        json={
            "lot_id": 1,
            "slot_number": "A1",
            "slot_type": "standard",
        },
    )

    assert response.status_code == 409
    assert response.json()["detail"] == (
        "Slot number already exists in this lot"
    )


@pytest.mark.parametrize(
    "payload",
    [
        {
            "lot_id": 0,
            "slot_number": "A1",
            "slot_type": "standard",
        },
        {
            "lot_id": 1,
            "slot_number": "A1",
            "slot_type": "invalid",
        },
        {
            "lot_id": 1,
            "slot_number": "",
            "slot_type": "standard",
        },
    ],
)
def test_create_slot_rejects_invalid_input(api_client, monkeypatch, payload):
    client, db = api_client
    authenticate_admin(db)

    service_mock = MagicMock()
    monkeypatch.setattr(
        parking_slots_api,
        "create_parking_slot",
        service_mock,
    )

    response = client.post(
        "/parking-slots",
        headers=make_auth_headers(),
        json=payload,
    )

    assert response.status_code == 422
    service_mock.assert_not_called()


# --------------------------------------------------
# List slots by parking lot
# --------------------------------------------------

def test_list_slots_by_lot_successfully(api_client, monkeypatch):
    client, db = api_client

    expected_slots = [make_slot(1), make_slot(2)]

    service_mock = MagicMock(return_value=expected_slots)
    monkeypatch.setattr(
        parking_slots_api,
        "get_slots_by_lot",
        service_mock,
    )

    response = client.get(
        "/parking-slots/by-lot/1?skip=2&limit=10"
    )

    assert response.status_code == 200
    assert len(response.json()) == 2
    assert response.json()[0]["slot_number"] == "A1"

    service_mock.assert_called_once_with(db, 1, 2, 10)


@pytest.mark.parametrize(
    "params",
    [
        {"skip": -1},
        {"limit": 0},
        {"limit": 101},
    ],
)
def test_list_slots_rejects_invalid_pagination(api_client, monkeypatch, params):
    client, db = api_client

    service_mock = MagicMock(return_value=[])
    monkeypatch.setattr(
        parking_slots_api,
        "get_slots_by_lot",
        service_mock,
    )

    response = client.get(
        "/parking-slots/by-lot/1",
        params=params,
    )

    assert response.status_code == 422
    service_mock.assert_not_called()


# --------------------------------------------------
# Get parking slot by ID
# --------------------------------------------------

def test_get_parking_slot_successfully(api_client, monkeypatch):
    client, db = api_client

    service_mock = MagicMock(return_value=make_slot(7))
    monkeypatch.setattr(
        parking_slots_api,
        "get_parking_slot_by_id",
        service_mock,
    )

    response = client.get("/parking-slots/7")

    assert response.status_code == 200
    assert response.json()["id"] == 7
    assert response.json()["slot_number"] == "A1"

    service_mock.assert_called_once_with(db, 7)


def test_get_parking_slot_returns_404_when_missing(api_client, monkeypatch):
    client, db = api_client

    service_mock = MagicMock(return_value=None)
    monkeypatch.setattr(
        parking_slots_api,
        "get_parking_slot_by_id",
        service_mock,
    )

    response = client.get("/parking-slots/999")

    assert response.status_code == 404
    assert response.json()["detail"] == "Parking slot not found"


# --------------------------------------------------
# Update parking slot
# --------------------------------------------------

def test_update_parking_slot_successfully(api_client, monkeypatch):
    client, db = api_client
    authenticate_admin(db)

    service_mock = MagicMock(return_value=make_slot(5))
    monkeypatch.setattr(
        parking_slots_api,
        "update_parking_slot",
        service_mock,
    )

    response = client.patch(
        "/parking-slots/5",
        headers=make_auth_headers(),
        json={
            "slot_number": "B2",
            "slot_type": "electric",
        },
    )

    assert response.status_code == 200
    assert response.json()["id"] == 5

    service_mock.assert_called_once()


def test_update_parking_slot_returns_404_when_missing(api_client, monkeypatch):
    client, db = api_client
    authenticate_admin(db)

    service_mock = MagicMock(return_value=None)
    monkeypatch.setattr(
        parking_slots_api,
        "update_parking_slot",
        service_mock,
    )

    response = client.patch(
        "/parking-slots/999",
        headers=make_auth_headers(),
        json={"slot_number": "B2"},
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Parking slot not found"


def test_update_parking_slot_returns_409_on_conflict(api_client, monkeypatch):
    client, db = api_client
    authenticate_admin(db)

    service_mock = MagicMock(
        side_effect=ValueError("Slot number already exists")
    )
    monkeypatch.setattr(
        parking_slots_api,
        "update_parking_slot",
        service_mock,
    )

    response = client.patch(
        "/parking-slots/5",
        headers=make_auth_headers(),
        json={"slot_number": "B2"},
    )

    assert response.status_code == 409
    assert response.json()["detail"] == "Slot number already exists"


# --------------------------------------------------
# Delete parking slot
# --------------------------------------------------

def test_delete_parking_slot_successfully(api_client, monkeypatch):
    client, db = api_client
    authenticate_admin(db)

    service_mock = MagicMock(return_value=True)
    monkeypatch.setattr(
        parking_slots_api,
        "delete_parking_slot",
        service_mock,
    )

    response = client.delete(
        "/parking-slots/5",
        headers=make_auth_headers(),
    )

    assert response.status_code == 204
    assert response.content == b""

    service_mock.assert_called_once_with(db, 5)


def test_delete_parking_slot_returns_404_when_missing(api_client, monkeypatch):
    client, db = api_client
    authenticate_admin(db)

    service_mock = MagicMock(return_value=False)
    monkeypatch.setattr(
        parking_slots_api,
        "delete_parking_slot",
        service_mock,
    )

    response = client.delete(
        "/parking-slots/999",
        headers=make_auth_headers(),
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Parking slot not found"


def test_delete_parking_slot_returns_409_on_conflict(api_client, monkeypatch):
    client, db = api_client
    authenticate_admin(db)

    service_mock = MagicMock(
        side_effect=ValueError("Cannot delete a slot with active bookings")
    )
    monkeypatch.setattr(
        parking_slots_api,
        "delete_parking_slot",
        service_mock,
    )

    response = client.delete(
        "/parking-slots/5",
        headers=make_auth_headers(),
    )

    assert response.status_code == 409
    assert response.json()["detail"] == (
        "Cannot delete a slot with active bookings"
    )
