from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest
from sqlalchemy.exc import IntegrityError

from app.models import ParkingSlot
from app.schemas.parking_slot import (
    ParkingSlotCreate,
    ParkingSlotUpdate,
)
from app.services.parking_slot_service import (
    create_parking_slot,
    get_slots_by_lot,
    get_parking_slot_by_id,
    update_parking_slot,
    delete_parking_slot,
)


def make_slot_data():
    return ParkingSlotCreate(
        lot_id=1,
        slot_number="A1",
        slot_type="standard",
    )


def make_slot():
    return SimpleNamespace(
        id=1,
        lot_id=1,
        slot_number="A1",
        slot_type="standard",
    )


def make_db():
    return MagicMock()


def make_integrity_error():
    return IntegrityError(
        "INSERT or UPDATE statement",
        {},
        Exception("constraint violation"),
    )


# --------------------------------------------------
# Slot creation
# --------------------------------------------------

def test_creates_parking_slot_successfully():
    db = make_db()
    db.get.return_value = SimpleNamespace(id=1)

    result = create_parking_slot(db, make_slot_data())

    assert isinstance(result, ParkingSlot)
    assert result.lot_id == 1
    assert result.slot_number == "A1"
    assert result.slot_type == "standard"

    db.add.assert_called_once_with(result)
    db.commit.assert_called_once()
    db.refresh.assert_called_once_with(result)
    db.rollback.assert_not_called()


def test_creates_slot_with_default_slot_type():
    db = make_db()
    db.get.return_value = SimpleNamespace(id=1)

    data = ParkingSlotCreate(
        lot_id=1,
        slot_number="A2",
    )

    result = create_parking_slot(db, data)

    assert result.slot_type == "standard"


def test_rejects_slot_when_parking_lot_does_not_exist():
    db = make_db()
    db.get.return_value = None

    with pytest.raises(LookupError, match="Parking lot not found"):
        create_parking_slot(db, make_slot_data())

    db.add.assert_not_called()
    db.commit.assert_not_called()


def test_rolls_back_duplicate_slot_creation():
    db = make_db()
    db.get.return_value = SimpleNamespace(id=1)
    db.commit.side_effect = make_integrity_error()

    with pytest.raises(
        ValueError,
        match="Slot number already exists",
    ):
        create_parking_slot(db, make_slot_data())

    db.add.assert_called_once()
    db.rollback.assert_called_once()
    db.refresh.assert_not_called()


# --------------------------------------------------
# Slot retrieval
# --------------------------------------------------

def test_gets_slots_by_parking_lot():
    db = make_db()
    slots = [make_slot(), make_slot()]
    db.scalars.return_value.all.return_value = slots

    result = get_slots_by_lot(db, lot_id=1)

    assert result == slots
    db.scalars.assert_called_once()


def test_get_slots_by_lot_applies_pagination():
    db = make_db()
    db.scalars.return_value.all.return_value = []

    get_slots_by_lot(
        db,
        lot_id=1,
        skip=5,
        limit=10,
    )

    statement = db.scalars.call_args.args[0]
    compiled = statement.compile()

    assert 5 in compiled.params.values()
    assert 10 in compiled.params.values()
    assert "LIMIT" in str(compiled).upper()
    assert "OFFSET" in str(compiled).upper()


def test_gets_parking_slot_by_id():
    db = make_db()
    slot = make_slot()
    db.get.return_value = slot

    result = get_parking_slot_by_id(db, 1)

    assert result is slot
    db.get.assert_called_once_with(ParkingSlot, 1)


def test_returns_none_for_missing_slot():
    db = make_db()
    db.get.return_value = None

    result = get_parking_slot_by_id(db, 999)

    assert result is None


# --------------------------------------------------
# Slot updates
# --------------------------------------------------

def test_updates_parking_slot_successfully():
    db = make_db()
    slot = make_slot()
    db.get.return_value = slot

    data = ParkingSlotUpdate(
        slot_number="B1",
        slot_type="electric",
    )

    result = update_parking_slot(db, 1, data)

    assert result is slot
    assert slot.slot_number == "B1"
    assert slot.slot_type == "electric"

    db.commit.assert_called_once()
    db.refresh.assert_called_once_with(slot)


def test_partial_update_preserves_unspecified_fields():
    db = make_db()
    slot = make_slot()
    db.get.return_value = slot

    data = ParkingSlotUpdate(slot_type="accessible")

    result = update_parking_slot(db, 1, data)

    assert result is slot
    assert slot.slot_number == "A1"
    assert slot.slot_type == "accessible"


def test_empty_update_does_not_commit():
    db = make_db()
    slot = make_slot()
    db.get.return_value = slot

    result = update_parking_slot(
        db,
        1,
        ParkingSlotUpdate(),
    )

    assert result is slot
    db.commit.assert_not_called()
    db.refresh.assert_not_called()


def test_update_returns_none_for_missing_slot():
    db = make_db()
    db.get.return_value = None

    result = update_parking_slot(
        db,
        999,
        ParkingSlotUpdate(slot_number="B2"),
    )

    assert result is None
    db.commit.assert_not_called()


def test_rolls_back_duplicate_slot_update():
    db = make_db()
    slot = make_slot()
    db.get.return_value = slot
    db.commit.side_effect = make_integrity_error()

    with pytest.raises(
        ValueError,
        match="Slot number already exists",
    ):
        update_parking_slot(
            db,
            1,
            ParkingSlotUpdate(slot_number="A2"),
        )

    db.rollback.assert_called_once()
    db.refresh.assert_not_called()


# --------------------------------------------------
# Slot deletion
# --------------------------------------------------

def test_deletes_slot_without_history():
    db = make_db()
    slot = make_slot()

    db.scalar.side_effect = [
        slot,   # Locked parking slot
        None,   # No booking history
        None,   # No waiting-list history
    ]

    result = delete_parking_slot(db, 1)

    assert result is True
    db.delete.assert_called_once_with(slot)
    db.commit.assert_called_once()
    db.rollback.assert_not_called()


def test_returns_false_when_slot_does_not_exist():
    db = make_db()
    db.scalar.return_value = None

    result = delete_parking_slot(db, 999)

    assert result is False
    db.delete.assert_not_called()
    db.commit.assert_not_called()


def test_rejects_deletion_when_booking_history_exists():
    db = make_db()
    slot = make_slot()

    db.scalar.side_effect = [
        slot,
        100,  # Existing booking ID
    ]

    with pytest.raises(
        ValueError,
        match="Cannot delete a parking slot with booking history",
    ):
        delete_parking_slot(db, 1)

    db.rollback.assert_called_once()
    db.delete.assert_not_called()
    db.commit.assert_not_called()


def test_rejects_deletion_when_waiting_list_history_exists():
    db = make_db()
    slot = make_slot()

    db.scalar.side_effect = [
        slot,
        None,  # No booking history
        200,   # Existing waiting-list entry
    ]

    with pytest.raises(
        ValueError,
        match="Cannot delete a parking slot with waiting-list history",
    ):
        delete_parking_slot(db, 1)

    db.rollback.assert_called_once()
    db.delete.assert_not_called()
    db.commit.assert_not_called()


def test_rolls_back_when_database_rejects_slot_deletion():
    db = make_db()
    slot = make_slot()

    db.scalar.side_effect = [
        slot,
        None,
        None,
    ]
    db.commit.side_effect = make_integrity_error()

    with pytest.raises(
        ValueError,
        match="Parking slot cannot be deleted",
    ):
        delete_parking_slot(db, 1)

    db.delete.assert_called_once_with(slot)
    db.rollback.assert_called_once()
