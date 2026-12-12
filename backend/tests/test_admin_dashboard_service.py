from unittest.mock import MagicMock

from app.services.admin_dashboard_service import (
    get_admin_dashboard_stats,
)


def make_db(values):
    db = MagicMock()
    db.scalar.side_effect = values
    return db


def test_returns_all_dashboard_statistics():
    db = make_db([
        12,  # Total users
        3,   # Total parking lots
        20,  # Total slots
        50,  # Total bookings
        30,  # Confirmed bookings
        10,  # Cancelled bookings
        10,  # Completed bookings
        4,   # Waiting-list entries
        6,   # Occupied slots
    ])

    result = get_admin_dashboard_stats(db)

    assert result == {
        "total_users": 12,
        "total_parking_lots": 3,
        "total_parking_slots": 20,
        "total_bookings": 50,
        "confirmed_bookings": 30,
        "cancelled_bookings": 10,
        "completed_bookings": 10,
        "waiting_list_entries": 4,
        "occupied_slots": 6,
        "available_slots": 14,
        "occupancy_percentage": 30.0,
    }

    assert db.scalar.call_count == 9


def test_handles_none_database_counts_as_zero():
    db = make_db([None] * 9)

    result = get_admin_dashboard_stats(db)

    assert result == {
        "total_users": 0,
        "total_parking_lots": 0,
        "total_parking_slots": 0,
        "total_bookings": 0,
        "confirmed_bookings": 0,
        "cancelled_bookings": 0,
        "completed_bookings": 0,
        "waiting_list_entries": 0,
        "occupied_slots": 0,
        "available_slots": 0,
        "occupancy_percentage": 0.0,
    }


def test_calculates_all_slots_as_available_when_none_are_occupied():
    db = make_db([
        5,
        2,
        15,
        10,
        5,
        2,
        3,
        1,
        0,
    ])

    result = get_admin_dashboard_stats(db)

    assert result["total_parking_slots"] == 15
    assert result["occupied_slots"] == 0
    assert result["available_slots"] == 15
    assert result["occupancy_percentage"] == 0.0


def test_calculates_full_occupancy():
    db = make_db([
        10,
        2,
        10,
        25,
        15,
        5,
        5,
        3,
        10,
    ])

    result = get_admin_dashboard_stats(db)

    assert result["occupied_slots"] == 10
    assert result["available_slots"] == 0
    assert result["occupancy_percentage"] == 100.0


def test_calculates_fractional_occupancy_percentage():
    db = make_db([
        10,
        2,
        12,
        20,
        10,
        5,
        5,
        2,
        5,
    ])

    result = get_admin_dashboard_stats(db)

    assert result["available_slots"] == 7
    assert result["occupancy_percentage"] == 41.67


def test_occupancy_query_counts_distinct_active_confirmed_slots():
    db = make_db([
        1,
        1,
        10,
        10,
        5,
        2,
        3,
        1,
        4,
    ])

    get_admin_dashboard_stats(db)

    # The ninth query calculates currently occupied slots.
    occupancy_statement = db.scalar.call_args_list[8].args[0]

    sql = str(occupancy_statement).lower()
    compiled = occupancy_statement.compile()

    assert "distinct" in sql
    assert "bookings.slot_id" in sql
    assert "bookings.status" in sql
    assert "bookings.start_time" in sql
    assert "bookings.end_time" in sql
    assert "confirmed" in compiled.params.values()

    # The query must include the current-time boundary.
    assert "<=" in sql
    assert ">" in sql
