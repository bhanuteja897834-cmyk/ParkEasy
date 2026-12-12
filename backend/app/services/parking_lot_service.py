from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models import Booking, ParkingLot, ParkingSlot, WaitingList
from app.schemas.parking_lot import ParkingLotCreate, ParkingLotUpdate


def create_parking_lot(
    db: Session,
    lot_data: ParkingLotCreate,
) -> ParkingLot:
    lot = ParkingLot(**lot_data.model_dump())

    db.add(lot)
    db.commit()
    db.refresh(lot)

    return lot


def get_all_parking_lots(
    db: Session,
    skip: int = 0,
    limit: int = 20,
) -> list[ParkingLot]:
    statement = (
        select(ParkingLot)
        .order_by(ParkingLot.id)
        .offset(skip)
        .limit(limit)
    )

    return list(db.scalars(statement).all())


def get_parking_lot_by_id(
    db: Session,
    lot_id: int,
) -> ParkingLot | None:
    return db.get(ParkingLot, lot_id)


def update_parking_lot(
    db: Session,
    lot_id: int,
    lot_data: ParkingLotUpdate,
) -> ParkingLot | None:
    lot = db.get(ParkingLot, lot_id)

    if lot is None:
        return None

    updates = lot_data.model_dump(
        exclude_unset=True,
        exclude_none=True,
    )

    for field, value in updates.items():
        setattr(lot, field, value)

    if updates:
        db.commit()
        db.refresh(lot)

    return lot


def delete_parking_lot(
    db: Session,
    lot_id: int,
) -> bool:
    lot = db.get(ParkingLot, lot_id)

    if lot is None:
        return False

    # Check for booking history belonging to this parking lot.
    existing_booking = db.scalar(
        select(Booking.id)
        .join(ParkingSlot, Booking.slot_id == ParkingSlot.id)
        .where(ParkingSlot.lot_id == lot_id)
        .limit(1)
    )

    if existing_booking is not None:
        raise ValueError(
            "Cannot delete a parking lot with booking history"
        )

    # Check for waiting-list history.
    existing_waiting_entry = db.scalar(
        select(WaitingList.id)
        .join(
            ParkingSlot,
            WaitingList.slot_id == ParkingSlot.id,
        )
        .where(ParkingSlot.lot_id == lot_id)
        .limit(1)
    )

    if existing_waiting_entry is not None:
        raise ValueError(
            "Cannot delete a parking lot with waiting-list history"
        )

    try:
        db.delete(lot)
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise ValueError(
            "Parking lot cannot be deleted because related records exist"
        ) from exc

    return True
