from datetime import datetime, timedelta, timezone
from decimal import Decimal
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest

from app.services.slot_recommendation_service import (
    recommend_available_slots,
)


def future_window():
    start = datetime.now(timezone.utc) + timedelta(days=1)
    end = start + timedelta(hours=2)
    return start, end


def make_slot(slot_id):
    return SimpleNamespace(
        id=slot_id,
        slot_number=f"A{slot_id}",
        lot_id=1,
    )


def make_db(rows, unavailable_ids=()):
    db = MagicMock()
    db.execute.return_value.all.return_value = rows
    db.scalars.return_value.all.return_value = list(unavailable_ids)
    return db


def test_rejects_naive_start_time():
    start, end = future_window()
    db = make_db([])

    with pytest.raises(ValueError, match="Start time must include timezone"):
        recommend_available_slots(
            db,
            start.replace(tzinfo=None),
            end,
        )

    db.execute.assert_not_called()


def test_rejects_naive_end_time():
    start, end = future_window()
    db = make_db([])

    with pytest.raises(ValueError, match="End time must include timezone"):
        recommend_available_slots(
            db,
            start,
            end.replace(tzinfo=None),
        )

    db.execute.assert_not_called()


def test_rejects_end_time_before_start_time():
    start, end = future_window()
    db = make_db([])

    with pytest.raises(ValueError, match="End time must be after start time"):
        recommend_available_slots(db, end, start)

    db.execute.assert_not_called()


def test_rejects_past_start_time():
    start = datetime.now(timezone.utc) - timedelta(days=1)
    end = start + timedelta(hours=2)
    db = make_db([])

    with pytest.raises(ValueError, match="Start time must be in the future"):
        recommend_available_slots(db, start, end)

    db.execute.assert_not_called()


@pytest.mark.parametrize("limit", [0, 51])
def test_rejects_invalid_limit(limit):
    start, end = future_window()
    db = make_db([])

    with pytest.raises(ValueError, match="Limit must be between 1 and 50"):
        recommend_available_slots(db, start, end, limit)

    db.execute.assert_not_called()


def test_returns_empty_list_when_no_slots_exist():
    start, end = future_window()
    db = make_db([])

    result = recommend_available_slots(db, start, end)

    assert result == []
    db.execute.assert_called_once()
    db.scalars.assert_not_called()


def test_recommends_available_slots_by_price():
    start, end = future_window()

    slot1 = make_slot(1)
    slot2 = make_slot(2)
    slot3 = make_slot(3)
    slot4 = make_slot(4)

    rows = [
        (slot1, Decimal("50.00")),
        (slot2, Decimal("20.00")),
        (slot3, Decimal("30.00")),
        (slot4, Decimal("10.00")),
    ]

    # Slots 2 and 4 are unavailable.
    db = make_db(rows, unavailable_ids=[2, 4])

    result = recommend_available_slots(db, start, end)

    assert [slot.id for slot, _ in result] == [3, 1]
    assert [price for _, price in result] == [
        Decimal("30.00"),
        Decimal("50.00"),
    ]


def test_respects_result_limit():
    start, end = future_window()

    rows = [
        (make_slot(1), Decimal("50.00")),
        (make_slot(2), Decimal("20.00")),
        (make_slot(3), Decimal("30.00")),
        (make_slot(4), Decimal("10.00")),
    ]

    db = make_db(rows)

    result = recommend_available_slots(
        db,
        start,
        end,
        limit=2,
    )

    assert len(result) == 2
    assert [slot.id for slot, _ in result] == [4, 2]


def test_equal_prices_are_ordered_by_slot_id():
    start, end = future_window()

    rows = [
        (make_slot(8), Decimal("25.00")),
        (make_slot(2), Decimal("25.00")),
        (make_slot(5), Decimal("25.00")),
    ]

    db = make_db(rows)

    result = recommend_available_slots(db, start, end)

    assert [slot.id for slot, _ in result] == [2, 5, 8]


def test_returns_empty_when_all_slots_are_unavailable():
    start, end = future_window()

    rows = [
        (make_slot(1), Decimal("20.00")),
        (make_slot(2), Decimal("30.00")),
    ]

    db = make_db(rows, unavailable_ids=[1, 2])

    result = recommend_available_slots(db, start, end)

    assert result == []


def test_accepts_maximum_limit_of_50():
    start, end = future_window()

    rows = [
        (make_slot(slot_id), Decimal("20.00"))
        for slot_id in range(1, 56)
    ]

    db = make_db(rows)

    result = recommend_available_slots(
        db,
        start,
        end,
        limit=50,
    )

    assert len(result) == 50


def test_queries_unavailable_bookings_once():
    start, end = future_window()

    rows = [
        (make_slot(1), Decimal("20.00")),
    ]

    db = make_db(rows)

    recommend_available_slots(db, start, end)

    db.execute.assert_called_once()
    db.scalars.assert_called_once()
