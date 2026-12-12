from decimal import Decimal
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest
from sqlalchemy.exc import IntegrityError

from app.models import ParkingLot
from app.schemas.parking_lot import (
    ParkingLotCreate,
    ParkingLotUpdate,
)
from app.services.parking_lot_service import (
    create_parking_lot,
    get_all_parking_lots,
    get_parking_lot_by_id,
    update_parking_lot,
    delete_parking_lot,
)


def make_lot_data():
    return ParkingLotCreate(
        name="Central Parking",
        address="Dhanbad, Jharkhand, India",
        hourly_rate=Decimal("30.00"),
    )


def make_lot():
    return SimpleNamespace(
        id=1,
        name="Central Parking",
        address="Dhanbad, Jharkhand, India",
        hourly_rate=Decimal("30.00"),
    )


def make_db():
    return MagicMock()


def make_integrity_error():
    return IntegrityError(
        "DELETE statement",
        {},
        Exception("related record exists"),
    )


def test_creates_parking_lot_successfully():
    db = make_db()

    result = create_parking_lot(db, make_lot_data())

    assert isinstance(result, ParkingLot)
    assert result.name == "Central Parking"
    assert result.address == "Dhanbad, Jharkhand, India"
    assert result.hourly_rate == Decimal("30.00")

    db.add.assert_called_once_with(result)
    db.commit.assert_called_once()
    db.refresh.assert_called_once_with(result)


def test_gets_all_parking_lots():
    db = make_db()
    lots = [make_lot(), make_lot()]
    db.scalars.return_value.all.return_value = lots

    result = get_all_parking_lots(db)

    assert result == lots
    db.scalars.assert_called_once()


def test_get_all_parking_lots_applies_pagination():
    db = make_db()
    db.scalars.return_value.all.return_value = []

    get_all_parking_lots(db, skip=5, limit=10)

    statement = db.scalars.call_args.args[0]
    compiled = statement.compile()

    assert 5 in compiled.params.values()
    assert 10 in compiled.params.values()
    assert "LIMIT" in str(compiled).upper()
    assert "OFFSET" in str(compiled).upper()


def test_gets_parking_lot_by_id():
    db = make_db()
    lot = make_lot()
    db.get.return_value = lot

    result = get_parking_lot_by_id(db, 1)

    assert result is lot
    db.get.assert_called_once_with(ParkingLot, 1)


def test_returns_none_for_missing_parking_lot():
    db = make_db()
    db.get.return_value = None

    result = get_parking_lot_by_id(db, 999)

    assert result is None


def test_updates_parking_lot_fields():
    db = make_db()
    lot = make_lot()
    db.get.return_value = lot

    update_data = ParkingLotUpdate(
        name="Updated Central Parking",
        hourly_rate=Decimal("40.00"),
    )

    result = update_parking_lot(db, 1, update_data)

    assert result is lot
    assert lot.name == "Updated Central Parking"
    assert lot.address == "Dhanbad, Jharkhand, India"
    assert lot.hourly_rate == Decimal("40.00")

    db.commit.assert_called_once()
    db.refresh.assert_called_once_with(lot)


def test_partial_update_preserves_unspecified_fields():
    db = make_db()
    lot = make_lot()
    db.get.return_value = lot

    update_data = ParkingLotUpdate(
        name="New Parking Name",
    )

    update_parking_lot(db, 1, update_data)

    assert lot.name == "New Parking Name"
    assert lot.address == "Dhanbad, Jharkhand, India"
    assert lot.hourly_rate == Decimal("30.00")


def test_empty_update_does_not_commit():
    db = make_db()
    lot = make_lot()
    db.get.return_value = lot

    result = update_parking_lot(
        db,
        1,
        ParkingLotUpdate(),
    )

    assert result is lot
    db.commit.assert_not_called()
    db.refresh.assert_not_called()


def test_update_returns_none_for_missing_lot():
    db = make_db()
    db.get.return_value = None

    result = update_parking_lot(
        db,
        999,
        ParkingLotUpdate(name="New Name"),
    )

    assert result is None
    db.commit.assert_not_called()


def test_deletes_parking_lot_without_history():
    db = make_db()
    lot = make_lot()

    db.get.return_value = lot
    db.scalar.side_effect = [None, None]

    result = delete_parking_lot(db, 1)

    assert result is True
    db.delete.assert_called_once_with(lot)
    db.commit.assert_called_once()
    db.rollback.assert_not_called()


def test_returns_false_when_deleting_missing_lot():
    db = make_db()
    db.get.return_value = None

    result = delete_parking_lot(db, 999)

    assert result is False
    db.scalar.assert_not_called()
    db.delete.assert_not_called()
    db.commit.assert_not_called()


def test_rejects_deletion_when_booking_history_exists():
    db = make_db()
    db.get.return_value = make_lot()
    db.scalar.return_value = 100

    with pytest.raises(
        ValueError,
        match="Cannot delete a parking lot with booking history",
    ):
        delete_parking_lot(db, 1)

    db.delete.assert_not_called()
    db.commit.assert_not_called()


def test_rejects_deletion_when_waiting_list_history_exists():
    db = make_db()
    db.get.return_value = make_lot()
    db.scalar.side_effect = [None, 200]

    with pytest.raises(
        ValueError,
        match="Cannot delete a parking lot with waiting-list history",
    ):
        delete_parking_lot(db, 1)

    db.delete.assert_not_called()
    db.commit.assert_not_called()


def test_rolls_back_when_database_rejects_deletion():
    db = make_db()
    lot = make_lot()

    db.get.return_value = lot
    db.scalar.side_effect = [None, None]
    db.commit.side_effect = make_integrity_error()

    with pytest.raises(
        ValueError,
        match="Parking lot cannot be deleted",
    ):
        delete_parking_lot(db, 1)

    db.delete.assert_called_once_with(lot)
    db.rollback.assert_called_once()
