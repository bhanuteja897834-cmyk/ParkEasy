from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest
from sqlalchemy.exc import IntegrityError

from app.models import Booking
from app.schemas.waiting_list import WaitingListCreate
from app.services.waiting_list_service import (
    expire_waiting_list_entries,
    create_waiting_list_entry,
    get_user_waiting_list,
    cancel_waiting_list_entry,
    promote_next_waiting_user,
)


def future_window():
    start = datetime.now(timezone.utc) + timedelta(days=1)
    return start, start + timedelta(hours=2)


def make_entry_data():
    start, end = future_window()

    return WaitingListCreate(
        slot_id=1,
        start_time=start,
        end_time=end,
    )


def make_entry(entry_id, user_id, slot_id=1, start=None, end=None):
    if start is None:
        start, end = future_window()

    return SimpleNamespace(
        id=entry_id,
        user_id=user_id,
        slot_id=slot_id,
        start_time=start,
        end_time=end,
        status="waiting",
    )


def make_db():
    return MagicMock()


def make_integrity_error():
    return IntegrityError(
        "INSERT statement",
        {},
        Exception("constraint violation"),
    )


# --------------------------------------------------
# Expiration tests
# --------------------------------------------------

def test_expiration_requires_user_or_slot_id():
    db = make_db()

    with pytest.raises(
        ValueError,
        match="A user ID or slot ID is required",
    ):
        expire_waiting_list_entries(db)

    db.execute.assert_not_called()


def test_expiration_filters_by_user_and_slot():
    db = make_db()
    db.execute.return_value.rowcount = 3

    result = expire_waiting_list_entries(
        db,
        user_id=10,
        slot_id=1,
    )

    statement = db.execute.call_args.args[0]
    compiled = statement.compile()

    assert result == 3
    assert "waiting_list.user_id" in str(statement)
    assert "waiting_list.slot_id" in str(statement)
    assert 10 in compiled.params.values()
    assert 1 in compiled.params.values()
    assert "expired" in compiled.params.values()


def test_expiration_returns_zero_for_none_rowcount():
    db = make_db()
    db.execute.return_value.rowcount = None

    assert expire_waiting_list_entries(db, user_id=10) == 0


# --------------------------------------------------
# Waiting-list creation tests
# --------------------------------------------------

def test_creates_waiting_list_entry_successfully():
    db = make_db()
    db.scalar.side_effect = [
        SimpleNamespace(id=1),  # Parking slot
        200,                    # Existing booking conflict
        None,                   # No duplicate waiting entry
    ]

    result = create_waiting_list_entry(
        db,
        user_id=10,
        entry_data=make_entry_data(),
    )

    assert result.user_id == 10
    assert result.slot_id == 1
    assert result.status == "waiting"

    db.add.assert_called_once_with(result)
    db.commit.assert_called_once()
    db.refresh.assert_called_once_with(result)


def test_rejects_missing_parking_slot():
    db = make_db()
    db.scalar.return_value = None

    with pytest.raises(LookupError, match="Parking slot not found"):
        create_waiting_list_entry(
            db,
            user_id=10,
            entry_data=make_entry_data(),
        )

    db.add.assert_not_called()
    db.commit.assert_not_called()


def test_rejects_past_start_time():
    db = make_db()
    db.scalar.return_value = SimpleNamespace(id=1)

    start = datetime.now(timezone.utc) - timedelta(days=1)
    data = WaitingListCreate(
        slot_id=1,
        start_time=start,
        end_time=start + timedelta(hours=2),
    )

    with pytest.raises(
        ValueError,
        match="Requested start time must be in the future",
    ):
        create_waiting_list_entry(db, 10, data)

    db.add.assert_not_called()


def test_rejects_waiting_list_when_slot_is_available():
    db = make_db()
    db.scalar.side_effect = [
        SimpleNamespace(id=1),
        None,
    ]

    with pytest.raises(
        ValueError,
        match="Please create a booking instead",
    ):
        create_waiting_list_entry(
            db,
            user_id=10,
            entry_data=make_entry_data(),
        )

    db.add.assert_not_called()


def test_rejects_duplicate_active_waiting_entry():
    db = make_db()
    db.scalar.side_effect = [
        SimpleNamespace(id=1),
        200,
        500,
    ]

    with pytest.raises(
        ValueError,
        match="already on this waiting list",
    ):
        create_waiting_list_entry(
            db,
            user_id=10,
            entry_data=make_entry_data(),
        )

    db.add.assert_not_called()
    db.commit.assert_not_called()


def test_rolls_back_waiting_entry_after_integrity_error():
    db = make_db()
    db.scalar.side_effect = [
        SimpleNamespace(id=1),
        200,
        None,
    ]
    db.commit.side_effect = make_integrity_error()

    with pytest.raises(
        ValueError,
        match="Unable to create waiting-list entry",
    ):
        create_waiting_list_entry(
            db,
            user_id=10,
            entry_data=make_entry_data(),
        )

    db.rollback.assert_called_once()
    db.refresh.assert_not_called()


# --------------------------------------------------
# Waiting-list retrieval tests
# --------------------------------------------------

def test_get_user_waiting_list_expires_and_returns_entries():
    db = make_db()
    entries = [make_entry(1, 10), make_entry(2, 10)]

    db.execute.return_value.rowcount = 1
    db.scalars.return_value.all.return_value = entries

    result = get_user_waiting_list(db, user_id=10)

    assert result == entries
    db.execute.assert_called_once()
    db.commit.assert_called_once()
    db.scalars.assert_called_once()


def test_get_user_waiting_list_rolls_back_on_expiration_error():
    db = make_db()
    db.execute.side_effect = RuntimeError("Database failure")

    with pytest.raises(RuntimeError, match="Database failure"):
        get_user_waiting_list(db, user_id=10)

    db.rollback.assert_called_once()
    db.scalars.assert_not_called()


# --------------------------------------------------
# Waiting-list cancellation tests
# --------------------------------------------------

def test_cancels_waiting_entry_successfully():
    db = make_db()
    entry = make_entry(1, 10)
    db.scalar.return_value = entry

    result = cancel_waiting_list_entry(db, 1, 10)

    assert result is entry
    assert result.status == "cancelled"
    db.commit.assert_called_once()
    db.refresh.assert_called_once_with(entry)


def test_returns_none_when_entry_does_not_belong_to_user():
    db = make_db()
    db.scalar.return_value = None

    result = cancel_waiting_list_entry(db, 1, 99)

    assert result is None
    db.commit.assert_not_called()


@pytest.mark.parametrize("status", ["cancelled", "expired"])
def test_rejects_cancellation_of_inactive_entry(status):
    db = make_db()
    entry = make_entry(1, 10)
    entry.status = status
    db.scalar.return_value = entry

    with pytest.raises(
        ValueError,
        match="cannot be cancelled",
    ):
        cancel_waiting_list_entry(db, 1, 10)

    db.commit.assert_not_called()


def test_can_cancel_notified_entry():
    db = make_db()
    entry = make_entry(1, 10)
    entry.status = "notified"
    db.scalar.return_value = entry

    result = cancel_waiting_list_entry(db, 1, 10)

    assert result.status == "cancelled"
    db.commit.assert_called_once()


# --------------------------------------------------
# Waiting-list promotion tests
# --------------------------------------------------

def test_rejects_invalid_available_time_window():
    db = make_db()
    start, end = future_window()

    with pytest.raises(
        ValueError,
        match="valid duration",
    ):
        promote_next_waiting_user(
            db,
            slot_id=1,
            available_start=end,
            available_end=start,
        )

    db.execute.assert_not_called()
    db.scalars.assert_not_called()


def test_promotion_query_filters_by_released_time_window():
    db = make_db()
    start, end = future_window()

    db.execute.return_value.rowcount = 0
    db.scalars.return_value.all.return_value = []

    result = promote_next_waiting_user(
        db,
        slot_id=1,
        available_start=start,
        available_end=end,
    )

    statement = db.scalars.call_args.args[0]
    compiled = statement.compile()

    assert result is None
    assert "waiting_list.start_time" in str(statement)
    assert "waiting_list.end_time" in str(statement)
    assert start in compiled.params.values()
    assert end in compiled.params.values()


def test_promotes_first_eligible_waiting_user():
    db = make_db()
    start, end = future_window()

    first = make_entry(1, 10, start=start, end=end)
    second = make_entry(2, 20, start=start, end=end)

    db.execute.return_value.rowcount = 0
    db.scalars.return_value.all.return_value = [first, second]
    db.scalar.return_value = None

    result = promote_next_waiting_user(
        db,
        slot_id=1,
        available_start=start,
        available_end=end,
    )

    assert result is first
    assert first.status == "notified"
    assert second.status == "waiting"

    db.add.assert_called_once()
    promoted_booking = db.add.call_args.args[0]

    assert isinstance(promoted_booking, Booking)
    assert promoted_booking.user_id == first.user_id
    assert promoted_booking.slot_id == first.slot_id
    assert promoted_booking.status == "confirmed"

    db.flush.assert_called_once()
    db.commit.assert_not_called()


def test_skips_conflicting_entry_and_promotes_next_fifo_entry():
    db = make_db()
    start, end = future_window()

    first = make_entry(1, 10, start=start, end=end)
    second = make_entry(2, 20, start=start, end=end)

    db.execute.return_value.rowcount = 0
    db.scalars.return_value.all.return_value = [first, second]
    db.scalar.side_effect = [999, None]

    result = promote_next_waiting_user(
        db,
        slot_id=1,
        available_start=start,
        available_end=end,
    )

    assert result is second
    assert first.status == "waiting"
    assert second.status == "notified"

    db.add.assert_called_once()


def test_returns_none_when_no_waiting_entries_exist():
    db = make_db()
    start, end = future_window()

    db.execute.return_value.rowcount = 0
    db.scalars.return_value.all.return_value = []

    result = promote_next_waiting_user(
        db,
        slot_id=1,
        available_start=start,
        available_end=end,
    )

    assert result is None
    db.add.assert_not_called()
    db.flush.assert_not_called()


def test_does_not_promote_when_all_entries_conflict():
    db = make_db()
    start, end = future_window()

    first = make_entry(1, 10, start=start, end=end)
    second = make_entry(2, 20, start=start, end=end)

    db.execute.return_value.rowcount = 0
    db.scalars.return_value.all.return_value = [first, second]
    db.scalar.side_effect = [100, 200]

    result = promote_next_waiting_user(
        db,
        slot_id=1,
        available_start=start,
        available_end=end,
    )

    assert result is None
    assert first.status == "waiting"
    assert second.status == "waiting"
    db.add.assert_not_called()


def test_promotion_does_not_commit_transaction():
    db = make_db()
    start, end = future_window()

    entry = make_entry(1, 10, start=start, end=end)

    db.execute.return_value.rowcount = 0
    db.scalars.return_value.all.return_value = [entry]
    db.scalar.return_value = None

    promote_next_waiting_user(
        db,
        slot_id=1,
        available_start=start,
        available_end=end,
    )

    db.commit.assert_not_called()
