from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models import Booking, ParkingLot, ParkingSlot, WaitingList
from app.schemas.parking_slot import ParkingSlotCreate, ParkingSlotUpdate


def create_parking_slot(
    db: Session,
    slot_data: ParkingSlotCreate,
) -> ParkingSlot:
    lot = db.get(ParkingLot, slot_data.lot_id)

    if lot is None:
        raise LookupError("Parking lot not found")

    slot = ParkingSlot(**slot_data.model_dump())
    db.add(slot)

    try:
        db.commit()
        db.refresh(slot)
    except IntegrityError as exc:
        db.rollback()
        raise ValueError(
            "Slot number already exists in this parking lot"
        ) from exc

    return slot


def get_slots_by_lot(
    db: Session,
    lot_id: int,
    skip: int = 0,
    limit: int = 50,
) -> list[ParkingSlot]:
    statement = (
        select(ParkingSlot)
        .where(ParkingSlot.lot_id == lot_id)
        .order_by(ParkingSlot.id)
        .offset(skip)
        .limit(limit)
    )

    return list(db.scalars(statement).all())


def get_parking_slot_by_id(
    db: Session,
    slot_id: int,
) -> ParkingSlot | None:
    return db.get(ParkingSlot, slot_id)


def update_parking_slot(
    db: Session,
    slot_id: int,
    slot_data: ParkingSlotUpdate,
) -> ParkingSlot | None:
    slot = db.get(ParkingSlot, slot_id)

    if slot is None:
        return None

    updates = slot_data.model_dump(
        exclude_unset=True,
        exclude_none=True,
    )

    for field, value in updates.items():
        setattr(slot, field, value)

    if updates:
        try:
            db.commit()
            db.refresh(slot)
        except IntegrityError as exc:
            db.rollback()
            raise ValueError(
                "Slot number already exists in this parking lot"
            ) from exc

    return slot


def delete_parking_slot(
    db: Session,
    slot_id: int,
) -> bool:
    # Lock the slot to coordinate with booking and waiting-list creation.
    slot = db.scalar(
        select(ParkingSlot)
        .where(ParkingSlot.id == slot_id)
        .with_for_update()
    )

    if slot is None:
        return False

    # Preserve all booking history, including cancelled bookings.
    existing_booking = db.scalar(
        select(Booking.id)
        .where(Booking.slot_id == slot_id)
        .limit(1)
    )

    if existing_booking is not None:
        db.rollback()
        raise ValueError(
            "Cannot delete a parking slot with booking history"
        )

    # Preserve waiting-list history.
    existing_entry = db.scalar(
        select(WaitingList.id)
        .where(WaitingList.slot_id == slot_id)
        .limit(1)
    )

    if existing_entry is not None:
        db.rollback()
        raise ValueError(
            "Cannot delete a parking slot with waiting-list history"
        )

    try:
        db.delete(slot)
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise ValueError(
            "Parking slot cannot be deleted because related records exist"
        ) from exc

    return True
