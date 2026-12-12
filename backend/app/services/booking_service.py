from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models import Booking, ParkingSlot
from app.schemas.booking import BookingCreate
from app.services.waiting_list_service import promote_next_waiting_user
from app.services.booking_lifecycle_service import complete_expired_bookings


def create_booking(
    db: Session,
    user_id: int,
    booking_data: BookingCreate,
) -> Booking:
    slot = db.scalar(
        select(ParkingSlot)
        .where(ParkingSlot.id == booking_data.slot_id)
        .with_for_update()
    )

    if slot is None:
        raise LookupError("Parking slot not found")

    if booking_data.start_time <= datetime.now(timezone.utc):
        raise ValueError("Booking start time must be in the future")

    conflicting_booking = db.scalar(
        select(Booking.id)
        .where(
            Booking.slot_id == booking_data.slot_id,
            Booking.status == "confirmed",
            Booking.start_time < booking_data.end_time,
            Booking.end_time > booking_data.start_time,
        )
        .limit(1)
    )

    if conflicting_booking is not None:
        raise ValueError(
            "Parking slot is already booked for this time period"
        )

    booking = Booking(
        user_id=user_id,
        slot_id=booking_data.slot_id,
        start_time=booking_data.start_time,
        end_time=booking_data.end_time,
        status="confirmed",
    )

    db.add(booking)

    try:
        db.commit()
        db.refresh(booking)
    except IntegrityError as exc:
        db.rollback()
        raise ValueError(
            "Parking slot was booked by another request. "
            "Please choose another time."
        ) from exc

    return booking


def get_user_bookings(
    db: Session,
    user_id: int,
    skip: int = 0,
    limit: int = 20,
) -> list[Booking]:

    try:
        # Automatically complete bookings whose end time has passed.
        complete_expired_bookings(
            db=db,
            user_id=user_id,
        )

        db.commit()

    except Exception:
        db.rollback()
        raise

    statement = (
        select(Booking)
        .where(Booking.user_id == user_id)
        .order_by(Booking.created_at.desc())
        .offset(skip)
        .limit(limit)
    )

    return list(db.scalars(statement).all())


def cancel_booking(
    db: Session,
    booking_id: int,
    user_id: int,
) -> Booking | None:

    candidate = db.scalar(
        select(Booking).where(
            Booking.id == booking_id,
            Booking.user_id == user_id,
        )
    )

    if candidate is None:
        return None

    # Lock the slot first for consistent concurrency control.
    slot = db.scalar(
        select(ParkingSlot)
        .where(ParkingSlot.id == candidate.slot_id)
        .with_for_update()
    )

    if slot is None:
        return None

    booking = db.scalar(
        select(Booking)
        .where(
            Booking.id == booking_id,
            Booking.user_id == user_id,
        )
        .with_for_update()
    )

    if booking is None:
        db.rollback()
        return None

    if booking.status != "confirmed":
        db.rollback()
        raise ValueError("Only confirmed bookings can be cancelled")

    try:
        booking.status = "cancelled"
        db.flush()

        promote_next_waiting_user(
            db=db,
            slot_id=booking.slot_id,
            available_start=booking.start_time,
            available_end=booking.end_time,
        )

        db.commit()
        db.refresh(booking)

    except IntegrityError as exc:
        db.rollback()
        raise ValueError(
            "Unable to complete cancellation and waiting-list promotion"
        ) from exc

    except Exception:
        db.rollback()
        raise

    return booking
