from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest
from sqlalchemy.exc import IntegrityError

from app.models import Booking
from app.schemas.booking import BookingCreate
from app.services import booking_service as service


def future_window():
    start = datetime.now(timezone.utc) + timedelta(days=1)
    return start, start + timedelta(hours=2)


def make_booking_data():
    start, end = future_window()

    return BookingCreate(
        slot_id=1,
        start_time=start,
        end_time=end,
    )


def make_booking(status="confirmed"):
    start, end = future_window()

    return SimpleNamespace(
        id=100,
        user_id=10,
        slot_id=1,
        start_time=start,
        end_time=end,
        status=status,
    )


def make_integrity_error():
    return IntegrityError(
        "INSERT statement",
        {},
        Exception("constraint violation"),
    )


def make_db():
    return MagicMock()


# --------------------------------------------------
# Booking creation
# --------------------------------------------------

def test_creates_booking_successfully():
    db = make_db()
    db.scalar.side_effect = [
        SimpleNamespace(id=1),  # Parking slot exists
        None,                   # No conflicting booking
    ]

    result = service.create_booking(
        db,
        user_id=10,
        booking_data=make_booking_data(),
    )

    assert isinstance(result, Booking)
    assert result.user_id == 10
    assert result.slot_id == 1
    assert result.status == "confirmed"

    db.add.assert_called_once_with(result)
    db.commit.assert_called_once()
    db.refresh.assert_called_once_with(result)
    db.rollback.assert_not_called()


def test_rejects_booking_for_missing_slot():
    db = make_db()
    db.scalar.return_value = None

    with pytest.raises(LookupError, match="Parking slot not found"):
        service.create_booking(db, 10, make_booking_data())

    db.add.assert_not_called()
    db.commit.assert_not_called()


def test_rejects_booking_with_past_start_time():
    db = make_db()
    db.scalar.return_value = SimpleNamespace(id=1)

    start = datetime.now(timezone.utc) - timedelta(days=1)

    data = BookingCreate(
        slot_id=1,
        start_time=start,
        end_time=start + timedelta(hours=2),
    )

    with pytest.raises(
        ValueError,
        match="Booking start time must be in the future",
    ):
        service.create_booking(db, 10, data)

    db.add.assert_not_called()
    db.commit.assert_not_called()


def test_rejects_conflicting_confirmed_booking():
    db = make_db()
    db.scalar.side_effect = [
        SimpleNamespace(id=1),
        500,  # Conflicting booking ID
    ]

    with pytest.raises(
        ValueError,
        match="already booked for this time period",
    ):
        service.create_booking(db, 10, make_booking_data())

    db.add.assert_not_called()
    db.commit.assert_not_called()


def test_rolls_back_when_database_rejects_booking():
    db = make_db()
    db.scalar.side_effect = [
        SimpleNamespace(id=1),
        None,
    ]
    db.commit.side_effect = make_integrity_error()

    with pytest.raises(
        ValueError,
        match="booked by another request",
    ):
        service.create_booking(db, 10, make_booking_data())

    db.add.assert_called_once()
    db.rollback.assert_called_once()
    db.refresh.assert_not_called()


# --------------------------------------------------
# Booking history
# --------------------------------------------------

def test_get_user_bookings_completes_expired_and_returns_history(
    monkeypatch,
):
    db = make_db()
    bookings = [make_booking(), make_booking()]

    lifecycle_mock = MagicMock(return_value=2)

    monkeypatch.setattr(
        service,
        "complete_expired_bookings",
        lifecycle_mock,
    )

    db.scalars.return_value.all.return_value = bookings

    result = service.get_user_bookings(
        db,
        user_id=10,
        skip=0,
        limit=20,
    )

    assert result == bookings

    lifecycle_mock.assert_called_once_with(
        db=db,
        user_id=10,
    )

    db.commit.assert_called_once()
    db.scalars.assert_called_once()


def test_get_user_bookings_applies_pagination(monkeypatch):
    db = make_db()

    lifecycle_mock = MagicMock(return_value=0)

    monkeypatch.setattr(
        service,
        "complete_expired_bookings",
        lifecycle_mock,
    )

    db.scalars.return_value.all.return_value = []

    service.get_user_bookings(
        db,
        user_id=10,
        skip=5,
        limit=10,
    )

    statement = db.scalars.call_args.args[0]
    compiled = statement.compile()

    assert 5 in compiled.params.values()
    assert 10 in compiled.params.values()
    assert "LIMIT" in str(compiled).upper()
    assert "OFFSET" in str(compiled).upper()


def test_get_user_bookings_rolls_back_on_lifecycle_error(monkeypatch):
    db = make_db()

    lifecycle_mock = MagicMock(
        side_effect=RuntimeError("Lifecycle failure")
    )

    monkeypatch.setattr(
        service,
        "complete_expired_bookings",
        lifecycle_mock,
    )

    with pytest.raises(RuntimeError, match="Lifecycle failure"):
        service.get_user_bookings(db, user_id=10)

    db.rollback.assert_called_once()
    db.commit.assert_not_called()
    db.scalars.assert_not_called()


# --------------------------------------------------
# Booking cancellation
# --------------------------------------------------

def test_cancels_booking_and_promotes_waiting_user(monkeypatch):
    db = make_db()

    candidate = SimpleNamespace(slot_id=1)
    slot = SimpleNamespace(id=1)
    booking = make_booking()

    db.scalar.side_effect = [
        candidate,
        slot,
        booking,
    ]

    promotion_mock = MagicMock(return_value=None)

    monkeypatch.setattr(
        service,
        "promote_next_waiting_user",
        promotion_mock,
    )

    result = service.cancel_booking(
        db,
        booking_id=100,
        user_id=10,
    )

    assert result is booking
    assert booking.status == "cancelled"

    promotion_mock.assert_called_once_with(
        db=db,
        slot_id=booking.slot_id,
        available_start=booking.start_time,
        available_end=booking.end_time,
    )

    db.flush.assert_called_once()
    db.commit.assert_called_once()
    db.refresh.assert_called_once_with(booking)


def test_returns_none_when_booking_does_not_exist():
    db = make_db()
    db.scalar.return_value = None

    result = service.cancel_booking(db, 999, 10)

    assert result is None
    db.commit.assert_not_called()


def test_returns_none_when_parking_slot_is_missing():
    db = make_db()

    candidate = SimpleNamespace(slot_id=1)
    db.scalar.side_effect = [
        candidate,
        None,
    ]

    result = service.cancel_booking(db, 100, 10)

    assert result is None
    db.commit.assert_not_called()


def test_rolls_back_when_booking_disappears_after_slot_lock():
    db = make_db()

    candidate = SimpleNamespace(slot_id=1)
    slot = SimpleNamespace(id=1)

    db.scalar.side_effect = [
        candidate,
        slot,
        None,
    ]

    result = service.cancel_booking(db, 100, 10)

    assert result is None
    db.rollback.assert_called_once()
    db.commit.assert_not_called()


def test_rejects_cancellation_of_non_confirmed_booking():
    db = make_db()

    candidate = SimpleNamespace(slot_id=1)
    slot = SimpleNamespace(id=1)
    booking = make_booking(status="completed")

    db.scalar.side_effect = [
        candidate,
        slot,
        booking,
    ]

    with pytest.raises(
        ValueError,
        match="Only confirmed bookings can be cancelled",
    ):
        service.cancel_booking(db, 100, 10)

    db.rollback.assert_called_once()
    db.commit.assert_not_called()


def test_rolls_back_when_promotion_fails_with_integrity_error(
    monkeypatch,
):
    db = make_db()

    candidate = SimpleNamespace(slot_id=1)
    slot = SimpleNamespace(id=1)
    booking = make_booking()

    db.scalar.side_effect = [
        candidate,
        slot,
        booking,
    ]

    promotion_mock = MagicMock(
        side_effect=make_integrity_error()
    )

    monkeypatch.setattr(
        service,
        "promote_next_waiting_user",
        promotion_mock,
    )

    with pytest.raises(
        ValueError,
        match="Unable to complete cancellation and waiting-list promotion",
    ):
        service.cancel_booking(db, 100, 10)

    db.rollback.assert_called_once()
    db.commit.assert_not_called()


def test_rolls_back_and_reraises_unexpected_promotion_error(
    monkeypatch,
):
    db = make_db()

    candidate = SimpleNamespace(slot_id=1)
    slot = SimpleNamespace(id=1)
    booking = make_booking()

    db.scalar.side_effect = [
        candidate,
        slot,
        booking,
    ]

    promotion_mock = MagicMock(
        side_effect=RuntimeError("Promotion failed")
    )

    monkeypatch.setattr(
        service,
        "promote_next_waiting_user",
        promotion_mock,
    )

    with pytest.raises(RuntimeError, match="Promotion failed"):
        service.cancel_booking(db, 100, 10)

    db.rollback.assert_called_once()
    db.commit.assert_not_called()
