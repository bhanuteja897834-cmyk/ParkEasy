from datetime import datetime, timezone
from decimal import Decimal
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.db.database import get_db
from app.core.security import create_access_token
from app.api import (
    bookings as bookings_api,
    waiting_list as waiting_api,
    recommendations as recommendations_api,
    analytics as analytics_api,
    demand as demand_api,
    navigation as navigation_api,
)


START = datetime(2030, 1, 1, 10, 0, tzinfo=timezone.utc)
END = datetime(2030, 1, 1, 12, 0, tzinfo=timezone.utc)
CREATED = datetime(2029, 12, 1, 9, 0, tzinfo=timezone.utc)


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
        email="test@example.com",
        role=role,
    )


def booking_object(booking_id=1):
    return SimpleNamespace(
        id=booking_id,
        user_id=42,
        slot_id=5,
        start_time=START,
        end_time=END,
        status="confirmed",
        created_at=CREATED,
    )


def waiting_object(entry_id=1):
    return SimpleNamespace(
        id=entry_id,
        user_id=42,
        slot_id=5,
        start_time=START,
        end_time=END,
        created_at=CREATED,
        status="waiting",
    )


def navigation_node(node_id=1):
    return SimpleNamespace(
        id=node_id,
        lot_id=1,
        name="Entrance",
        node_type="entrance",
        created_at=CREATED,
    )


def navigation_edge(edge_id=1):
    return SimpleNamespace(
        id=edge_id,
        lot_id=1,
        source_node_id=1,
        destination_node_id=2,
        distance_meters=Decimal("10.50"),
        bidirectional=True,
        created_at=CREATED,
    )


# ==================================================
# BOOKINGS API
# ==================================================

def test_booking_create_success(api_client, monkeypatch):
    client, db = api_client
    set_user(db)

    service = MagicMock(return_value=booking_object(10))
    monkeypatch.setattr(bookings_api, "create_booking", service)

    response = client.post(
        "/bookings",
        headers=make_headers(),
        json={
            "slot_id": 5,
            "start_time": START.isoformat(),
            "end_time": END.isoformat(),
        },
    )

    assert response.status_code == 201
    assert response.json()["id"] == 10
    assert response.json()["user_id"] == 42
    service.assert_called_once()

    assert service.call_args.kwargs["user_id"] == 42
    assert service.call_args.kwargs["db"] is db


def test_booking_create_requires_authentication(api_client, monkeypatch):
    client, db = api_client

    service = MagicMock()
    monkeypatch.setattr(bookings_api, "create_booking", service)

    response = client.post(
        "/bookings",
        json={
            "slot_id": 5,
            "start_time": START.isoformat(),
            "end_time": END.isoformat(),
        },
    )

    assert response.status_code == 401
    service.assert_not_called()


def test_booking_create_returns_404_for_missing_slot(api_client, monkeypatch):
    client, db = api_client
    set_user(db)

    service = MagicMock(side_effect=LookupError("Parking slot not found"))
    monkeypatch.setattr(bookings_api, "create_booking", service)

    response = client.post(
        "/bookings",
        headers=make_headers(),
        json={
            "slot_id": 999,
            "start_time": START.isoformat(),
            "end_time": END.isoformat(),
        },
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Parking slot not found"


def test_booking_create_returns_409_on_conflict(api_client, monkeypatch):
    client, db = api_client
    set_user(db)

    service = MagicMock(side_effect=ValueError("Slot is already booked"))
    monkeypatch.setattr(bookings_api, "create_booking", service)

    response = client.post(
        "/bookings",
        headers=make_headers(),
        json={
            "slot_id": 5,
            "start_time": START.isoformat(),
            "end_time": END.isoformat(),
        },
    )

    assert response.status_code == 409
    assert response.json()["detail"] == "Slot is already booked"


@pytest.mark.parametrize(
    "payload",
    [
        {"slot_id": 0, "start_time": START.isoformat(), "end_time": END.isoformat()},
        {"slot_id": 5, "start_time": "2030-01-01T10:00:00", "end_time": END.isoformat()},
        {"slot_id": 5, "start_time": END.isoformat(), "end_time": START.isoformat()},
    ],
)
def test_booking_create_rejects_invalid_payload(api_client, monkeypatch, payload):
    client, db = api_client
    set_user(db)

    service = MagicMock()
    monkeypatch.setattr(bookings_api, "create_booking", service)

    response = client.post(
        "/bookings",
        headers=make_headers(),
        json=payload,
    )

    assert response.status_code == 422
    service.assert_not_called()


def test_list_my_bookings_success(api_client, monkeypatch):
    client, db = api_client
    set_user(db)

    service = MagicMock(return_value=[booking_object(1), booking_object(2)])
    monkeypatch.setattr(bookings_api, "get_user_bookings", service)

    response = client.get(
        "/bookings/me?skip=2&limit=10",
        headers=make_headers(),
    )

    assert response.status_code == 200
    assert len(response.json()) == 2
    service.assert_called_once_with(
        db=db,
        user_id=42,
        skip=2,
        limit=10,
    )


@pytest.mark.parametrize("params", [{"skip": -1}, {"limit": 0}, {"limit": 101}])
def test_list_my_bookings_rejects_invalid_pagination(api_client, monkeypatch, params):
    client, db = api_client
    set_user(db)

    service = MagicMock(return_value=[])
    monkeypatch.setattr(bookings_api, "get_user_bookings", service)

    response = client.get(
        "/bookings/me",
        params=params,
        headers=make_headers(),
    )

    assert response.status_code == 422
    service.assert_not_called()


def test_cancel_booking_success(api_client, monkeypatch):
    client, db = api_client
    set_user(db)

    service = MagicMock(return_value=booking_object(5))
    monkeypatch.setattr(bookings_api, "cancel_booking", service)

    response = client.post(
        "/bookings/5/cancel",
        headers=make_headers(),
    )

    assert response.status_code == 200
    assert response.json()["id"] == 5
    service.assert_called_once_with(
        db=db,
        booking_id=5,
        user_id=42,
    )


def test_cancel_booking_returns_404_when_missing(api_client, monkeypatch):
    client, db = api_client
    set_user(db)

    service = MagicMock(return_value=None)
    monkeypatch.setattr(bookings_api, "cancel_booking", service)

    response = client.post(
        "/bookings/999/cancel",
        headers=make_headers(),
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Booking not found"


def test_cancel_booking_returns_409_on_conflict(api_client, monkeypatch):
    client, db = api_client
    set_user(db)

    service = MagicMock(side_effect=ValueError("Booking cannot be cancelled"))
    monkeypatch.setattr(bookings_api, "cancel_booking", service)

    response = client.post(
        "/bookings/5/cancel",
        headers=make_headers(),
    )

    assert response.status_code == 409
    assert response.json()["detail"] == "Booking cannot be cancelled"


# ==================================================
# WAITING LIST API
# ==================================================

def test_join_waiting_list_success(api_client, monkeypatch):
    client, db = api_client
    set_user(db)

    service = MagicMock(return_value=waiting_object(10))
    monkeypatch.setattr(waiting_api, "create_waiting_list_entry", service)

    response = client.post(
        "/waiting-list",
        headers=make_headers(),
        json={
            "slot_id": 5,
            "start_time": START.isoformat(),
            "end_time": END.isoformat(),
        },
    )

    assert response.status_code == 201
    assert response.json()["id"] == 10
    assert response.json()["user_id"] == 42
    service.assert_called_once()


def test_join_waiting_list_returns_404_for_missing_slot(api_client, monkeypatch):
    client, db = api_client
    set_user(db)

    service = MagicMock(side_effect=LookupError("Parking slot not found"))
    monkeypatch.setattr(waiting_api, "create_waiting_list_entry", service)

    response = client.post(
        "/waiting-list",
        headers=make_headers(),
        json={
            "slot_id": 999,
            "start_time": START.isoformat(),
            "end_time": END.isoformat(),
        },
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Parking slot not found"


def test_join_waiting_list_returns_409_on_conflict(api_client, monkeypatch):
    client, db = api_client
    set_user(db)

    service = MagicMock(side_effect=ValueError("Already on waiting list"))
    monkeypatch.setattr(waiting_api, "create_waiting_list_entry", service)

    response = client.post(
        "/waiting-list",
        headers=make_headers(),
        json={
            "slot_id": 5,
            "start_time": START.isoformat(),
            "end_time": END.isoformat(),
        },
    )

    assert response.status_code == 409
    assert response.json()["detail"] == "Already on waiting list"


def test_join_waiting_list_rejects_invalid_time(api_client, monkeypatch):
    client, db = api_client
    set_user(db)

    service = MagicMock()
    monkeypatch.setattr(waiting_api, "create_waiting_list_entry", service)

    response = client.post(
        "/waiting-list",
        headers=make_headers(),
        json={
            "slot_id": 5,
            "start_time": "2030-01-01T10:00:00",
            "end_time": END.isoformat(),
        },
    )

    assert response.status_code == 422
    service.assert_not_called()


def test_list_my_waiting_entries_success(api_client, monkeypatch):
    client, db = api_client
    set_user(db)

    service = MagicMock(return_value=[waiting_object(1), waiting_object(2)])
    monkeypatch.setattr(waiting_api, "get_user_waiting_list", service)

    response = client.get(
        "/waiting-list/me?skip=1&limit=5",
        headers=make_headers(),
    )

    assert response.status_code == 200
    assert len(response.json()) == 2
    service.assert_called_once_with(
        db=db,
        user_id=42,
        skip=1,
        limit=5,
    )


@pytest.mark.parametrize("params", [{"skip": -1}, {"limit": 0}, {"limit": 101}])
def test_list_waiting_entries_rejects_invalid_pagination(api_client, monkeypatch, params):
    client, db = api_client
    set_user(db)

    service = MagicMock(return_value=[])
    monkeypatch.setattr(waiting_api, "get_user_waiting_list", service)

    response = client.get(
        "/waiting-list/me",
        params=params,
        headers=make_headers(),
    )

    assert response.status_code == 422
    service.assert_not_called()


def test_cancel_waiting_entry_success(api_client, monkeypatch):
    client, db = api_client
    set_user(db)

    service = MagicMock(return_value=waiting_object(5))
    monkeypatch.setattr(waiting_api, "cancel_waiting_list_entry", service)

    response = client.post(
        "/waiting-list/5/cancel",
        headers=make_headers(),
    )

    assert response.status_code == 200
    assert response.json()["id"] == 5
    service.assert_called_once_with(
        db=db,
        entry_id=5,
        user_id=42,
    )


def test_cancel_waiting_entry_returns_404(api_client, monkeypatch):
    client, db = api_client
    set_user(db)

    service = MagicMock(return_value=None)
    monkeypatch.setattr(waiting_api, "cancel_waiting_list_entry", service)

    response = client.post(
        "/waiting-list/999/cancel",
        headers=make_headers(),
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Waiting-list entry not found"


def test_cancel_waiting_entry_returns_409(api_client, monkeypatch):
    client, db = api_client
    set_user(db)

    service = MagicMock(side_effect=ValueError("Entry cannot be cancelled"))
    monkeypatch.setattr(waiting_api, "cancel_waiting_list_entry", service)

    response = client.post(
        "/waiting-list/5/cancel",
        headers=make_headers(),
    )

    assert response.status_code == 409
    assert response.json()["detail"] == "Entry cannot be cancelled"


# ==================================================
# RECOMMENDATIONS API
# ==================================================

def test_recommendations_success(api_client, monkeypatch):
    client, db = api_client

    slot = SimpleNamespace(
        id=10,
        lot_id=1,
        slot_number="A1",
        slot_type="standard",
    )

    service = MagicMock(return_value=[(slot, Decimal("30.00"))])
    monkeypatch.setattr(
        recommendations_api,
        "recommend_available_slots",
        service,
    )

    response = client.get(
        "/recommendations/parking-slots",
        params={
            "start_time": START.isoformat(),
            "end_time": END.isoformat(),
            "limit": 5,
        },
    )

    assert response.status_code == 200
    assert response.json()[0]["slot_id"] == 10
    assert response.json()[0]["slot_number"] == "A1"
    assert Decimal(response.json()[0]["hourly_rate"]) == Decimal("30.00")
    service.assert_called_once()


def test_recommendations_reject_invalid_time_range(api_client, monkeypatch):
    client, db = api_client

    service = MagicMock(side_effect=ValueError("Invalid time range"))
    monkeypatch.setattr(
        recommendations_api,
        "recommend_available_slots",
        service,
    )

    response = client.get(
        "/recommendations/parking-slots",
        params={
            "start_time": END.isoformat(),
            "end_time": START.isoformat(),
        },
    )

    assert response.status_code == 422
    assert response.json()["detail"] == "Invalid time range"


def test_recommendations_reject_invalid_limit(api_client, monkeypatch):
    client, db = api_client

    service = MagicMock(return_value=[])
    monkeypatch.setattr(
        recommendations_api,
        "recommend_available_slots",
        service,
    )

    response = client.get(
        "/recommendations/parking-slots",
        params={
            "start_time": START.isoformat(),
            "end_time": END.isoformat(),
            "limit": 51,
        },
    )

    assert response.status_code == 422
    service.assert_not_called()


def test_recommendations_require_time_parameters(api_client, monkeypatch):
    client, db = api_client

    service = MagicMock(return_value=[])
    monkeypatch.setattr(
        recommendations_api,
        "recommend_available_slots",
        service,
    )

    response = client.get("/recommendations/parking-slots")

    assert response.status_code == 422
    service.assert_not_called()


# ==================================================
# OCCUPANCY ANALYTICS API
# ==================================================

def test_occupancy_analytics_success(api_client, monkeypatch):
    client, db = api_client

    buckets = [
        {"hour": 0, "occupied_slots": 2},
        {"hour": 1, "occupied_slots": 3},
    ]

    build_mock = MagicMock(return_value=(buckets, "segment-tree"))
    query_mock = MagicMock(return_value=5)

    monkeypatch.setattr(
        analytics_api,
        "build_hourly_occupancy",
        build_mock,
    )
    monkeypatch.setattr(
        analytics_api,
        "query_occupancy_range",
        query_mock,
    )

    response = client.get(
        "/analytics/parking-lots/1/occupancy",
        params={
            "start_time": START.isoformat(),
            "start_hour": 0,
            "end_hour": 2,
        },
    )

    assert response.status_code == 200
    assert response.json()["lot_id"] == 1
    assert response.json()["hourly_occupancy"] == buckets
    assert response.json()["total_occupied_slot_hours"] == 5

    build_mock.assert_called_once_with(
        db=db,
        lot_id=1,
        start_time=START,
    )
    query_mock.assert_called_once_with(
        segment_tree="segment-tree",
        start_hour=0,
        end_hour=2,
    )


def test_occupancy_analytics_returns_404_for_missing_lot(api_client, monkeypatch):
    client, db = api_client

    build_mock = MagicMock(side_effect=LookupError("Parking lot not found"))
    monkeypatch.setattr(
        analytics_api,
        "build_hourly_occupancy",
        build_mock,
    )

    response = client.get(
        "/analytics/parking-lots/999/occupancy",
        params={"start_time": START.isoformat()},
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Parking lot not found"


def test_occupancy_analytics_returns_422_for_invalid_range(api_client, monkeypatch):
    client, db = api_client

    build_mock = MagicMock(return_value=([], "tree"))
    query_mock = MagicMock(side_effect=ValueError("Invalid hour range"))

    monkeypatch.setattr(
        analytics_api,
        "build_hourly_occupancy",
        build_mock,
    )
    monkeypatch.setattr(
        analytics_api,
        "query_occupancy_range",
        query_mock,
    )

    response = client.get(
        "/analytics/parking-lots/1/occupancy",
        params={
            "start_time": START.isoformat(),
            "start_hour": 5,
            "end_hour": 2,
        },
    )

    assert response.status_code == 422
    assert response.json()["detail"] == "Invalid hour range"


def test_occupancy_analytics_rejects_hour_above_24(api_client, monkeypatch):
    client, db = api_client

    build_mock = MagicMock(return_value=([], "tree"))
    monkeypatch.setattr(
        analytics_api,
        "build_hourly_occupancy",
        build_mock,
    )

    response = client.get(
        "/analytics/parking-lots/1/occupancy",
        params={
            "start_time": START.isoformat(),
            "end_hour": 25,
        },
    )

    assert response.status_code == 422
    build_mock.assert_not_called()


# ==================================================
# PEAK-HOUR DEMAND API
# ==================================================

@pytest.mark.parametrize("algorithm", ["merge", "quick"])
def test_peak_hours_success_for_each_algorithm(api_client, monkeypatch, algorithm):
    client, db = api_client

    ranked = [
        {"hour": 18, "booking_count": 12},
        {"hour": 19, "booking_count": 10},
    ]

    service = MagicMock(return_value=ranked)
    monkeypatch.setattr(demand_api, "rank_peak_hours", service)

    response = client.get(
        "/analytics/parking-lots/1/peak-hours",
        params={
            "start_time": START.isoformat(),
            "limit": 5,
            "algorithm": algorithm,
        },
    )

    assert response.status_code == 200
    assert response.json()["lot_id"] == 1
    assert response.json()["algorithm"] == algorithm
    assert response.json()["ranked_peak_hours"] == ranked

    service.assert_called_once_with(
        db=db,
        lot_id=1,
        start_time=START,
        limit=5,
        algorithm=algorithm,
    )


def test_peak_hours_returns_404_for_missing_lot(api_client, monkeypatch):
    client, db = api_client

    service = MagicMock(side_effect=LookupError("Parking lot not found"))
    monkeypatch.setattr(demand_api, "rank_peak_hours", service)

    response = client.get(
        "/analytics/parking-lots/999/peak-hours",
        params={"start_time": START.isoformat()},
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Parking lot not found"


def test_peak_hours_returns_422_for_invalid_request(api_client, monkeypatch):
    client, db = api_client

    service = MagicMock(side_effect=ValueError("Invalid demand window"))
    monkeypatch.setattr(demand_api, "rank_peak_hours", service)

    response = client.get(
        "/analytics/parking-lots/1/peak-hours",
        params={"start_time": START.isoformat()},
    )

    assert response.status_code == 422
    assert response.json()["detail"] == "Invalid demand window"


def test_peak_hours_rejects_invalid_algorithm(api_client, monkeypatch):
    client, db = api_client

    service = MagicMock(return_value=[])
    monkeypatch.setattr(demand_api, "rank_peak_hours", service)

    response = client.get(
        "/analytics/parking-lots/1/peak-hours",
        params={
            "start_time": START.isoformat(),
            "algorithm": "heap",
        },
    )

    assert response.status_code == 422
    service.assert_not_called()


def test_peak_hours_rejects_limit_above_24(api_client, monkeypatch):
    client, db = api_client

    service = MagicMock(return_value=[])
    monkeypatch.setattr(demand_api, "rank_peak_hours", service)

    response = client.get(
        "/analytics/parking-lots/1/peak-hours",
        params={
            "start_time": START.isoformat(),
            "limit": 25,
        },
    )

    assert response.status_code == 422
    service.assert_not_called()


# ==================================================
# NAVIGATION API
# ==================================================

def test_create_navigation_node_success(api_client, monkeypatch):
    client, db = api_client
    set_user(db, role="admin")

    service = MagicMock(return_value=navigation_node(10))
    monkeypatch.setattr(
        navigation_api,
        "create_navigation_node",
        service,
    )

    response = client.post(
        "/navigation/nodes",
        headers=make_headers(),
        json={
            "lot_id": 1,
            "name": "Entrance",
            "node_type": "entrance",
        },
    )

    assert response.status_code == 201
    assert response.json()["id"] == 10
    assert response.json()["node_type"] == "entrance"
    service.assert_called_once()


def test_normal_user_cannot_create_navigation_node(api_client, monkeypatch):
    client, db = api_client
    set_user(db, role="user")

    service = MagicMock(return_value=navigation_node())
    monkeypatch.setattr(
        navigation_api,
        "create_navigation_node",
        service,
    )

    response = client.post(
        "/navigation/nodes",
        headers=make_headers(),
        json={
            "lot_id": 1,
            "name": "Entrance",
            "node_type": "entrance",
        },
    )

    assert response.status_code == 403
    service.assert_not_called()


def test_create_navigation_node_returns_404(api_client, monkeypatch):
    client, db = api_client
    set_user(db, role="admin")

    service = MagicMock(side_effect=LookupError("Parking lot not found"))
    monkeypatch.setattr(
        navigation_api,
        "create_navigation_node",
        service,
    )

    response = client.post(
        "/navigation/nodes",
        headers=make_headers(),
        json={
            "lot_id": 999,
            "name": "Entrance",
            "node_type": "entrance",
        },
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Parking lot not found"


def test_create_navigation_node_returns_409(api_client, monkeypatch):
    client, db = api_client
    set_user(db, role="admin")

    service = MagicMock(side_effect=ValueError("Node already exists"))
    monkeypatch.setattr(
        navigation_api,
        "create_navigation_node",
        service,
    )

    response = client.post(
        "/navigation/nodes",
        headers=make_headers(),
        json={
            "lot_id": 1,
            "name": "Entrance",
            "node_type": "entrance",
        },
    )

    assert response.status_code == 409
    assert response.json()["detail"] == "Node already exists"


def test_create_navigation_node_rejects_invalid_type(api_client, monkeypatch):
    client, db = api_client
    set_user(db, role="admin")

    service = MagicMock()
    monkeypatch.setattr(
        navigation_api,
        "create_navigation_node",
        service,
    )

    response = client.post(
        "/navigation/nodes",
        headers=make_headers(),
        json={
            "lot_id": 1,
            "name": "Entrance",
            "node_type": "invalid",
        },
    )

    assert response.status_code == 422
    service.assert_not_called()


def test_create_navigation_edge_success(api_client, monkeypatch):
    client, db = api_client
    set_user(db, role="admin")

    service = MagicMock(return_value=navigation_edge(10))
    monkeypatch.setattr(
        navigation_api,
        "create_navigation_edge",
        service,
    )

    response = client.post(
        "/navigation/edges",
        headers=make_headers(),
        json={
            "lot_id": 1,
            "source_node_id": 1,
            "destination_node_id": 2,
            "distance_meters": "10.50",
            "bidirectional": True,
        },
    )

    assert response.status_code == 201
    assert response.json()["id"] == 10
    assert response.json()["source_node_id"] == 1
    service.assert_called_once()


def test_create_navigation_edge_returns_404(api_client, monkeypatch):
    client, db = api_client
    set_user(db, role="admin")

    service = MagicMock(side_effect=LookupError("Navigation node not found"))
    monkeypatch.setattr(
        navigation_api,
        "create_navigation_edge",
        service,
    )

    response = client.post(
        "/navigation/edges",
        headers=make_headers(),
        json={
            "lot_id": 1,
            "source_node_id": 1,
            "destination_node_id": 2,
            "distance_meters": "10.50",
        },
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Navigation node not found"


def test_create_navigation_edge_returns_409(api_client, monkeypatch):
    client, db = api_client
    set_user(db, role="admin")

    service = MagicMock(side_effect=ValueError("Edge already exists"))
    monkeypatch.setattr(
        navigation_api,
        "create_navigation_edge",
        service,
    )

    response = client.post(
        "/navigation/edges",
        headers=make_headers(),
        json={
            "lot_id": 1,
            "source_node_id": 1,
            "destination_node_id": 2,
            "distance_meters": "10.50",
        },
    )

    assert response.status_code == 409
    assert response.json()["detail"] == "Edge already exists"


def test_create_navigation_edge_rejects_self_loop(api_client, monkeypatch):
    client, db = api_client
    set_user(db, role="admin")

    service = MagicMock()
    monkeypatch.setattr(
        navigation_api,
        "create_navigation_edge",
        service,
    )

    response = client.post(
        "/navigation/edges",
        headers=make_headers(),
        json={
            "lot_id": 1,
            "source_node_id": 1,
            "destination_node_id": 1,
            "distance_meters": "10.50",
        },
    )

    assert response.status_code == 422
    service.assert_not_called()


def test_calculate_navigation_route_success(api_client, monkeypatch):
    client, db = api_client

    service_result = {
        "strategy": "shortest_distance",
        "path": [1, 2, 3],
        "total_distance": 25.5,
    }

    service = MagicMock(return_value=service_result)
    monkeypatch.setattr(
        navigation_api,
        "find_parking_route",
        service,
    )

    response = client.post(
        "/navigation/route",
        json={
            "lot_id": 1,
            "source_node_id": 1,
            "destination_node_id": 3,
            "strategy": "shortest_distance",
        },
    )

    assert response.status_code == 200
    assert response.json()["lot_id"] == 1
    assert response.json()["path"] == [1, 2, 3]
    assert response.json()["total_distance"] == 25.5
    service.assert_called_once()


def test_calculate_navigation_route_returns_404(api_client, monkeypatch):
    client, db = api_client

    service = MagicMock(side_effect=LookupError("Route not found"))
    monkeypatch.setattr(
        navigation_api,
        "find_parking_route",
        service,
    )

    response = client.post(
        "/navigation/route",
        json={
            "lot_id": 1,
            "source_node_id": 1,
            "destination_node_id": 3,
            "strategy": "shortest_distance",
        },
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Route not found"


def test_calculate_navigation_route_rejects_invalid_strategy(api_client, monkeypatch):
    client, db = api_client

    service = MagicMock()
    monkeypatch.setattr(
        navigation_api,
        "find_parking_route",
        service,
    )

    response = client.post(
        "/navigation/route",
        json={
            "lot_id": 1,
            "source_node_id": 1,
            "destination_node_id": 3,
            "strategy": "fastest",
        },
    )

    assert response.status_code == 422
    service.assert_not_called()


def test_calculate_navigation_route_rejects_invalid_node_ids(api_client, monkeypatch):
    client, db = api_client

    service = MagicMock()
    monkeypatch.setattr(
        navigation_api,
        "find_parking_route",
        service,
    )

    response = client.post(
        "/navigation/route",
        json={
            "lot_id": 0,
            "source_node_id": 1,
            "destination_node_id": 3,
            "strategy": "shortest_distance",
        },
    )

    assert response.status_code == 422
    service.assert_not_called()
