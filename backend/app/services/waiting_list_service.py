from datetime import datetime, timezone

from sqlalchemy import select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.algorithms.fifo_queue import FIFOQueue
from app.models import Booking, ParkingSlot, WaitingList
from app.schemas.waiting_list import WaitingListCreate


def expire_waiting_list_entries(
    db: Session,
    user_id: int | None = None,
    slot_id: int | None = None,
) -> int:
    if user_id is None and slot_id is None:
        raise ValueError("A user ID or slot ID is required")

    now = datetime.now(timezone.utc)

    statement = (
        update(WaitingList)
        .where(
            WaitingList.status == "waiting",
            WaitingList.start_time <= now,
        )
        .values(status="expired")
    )

    if user_id is not None:
        statement = statement.where(WaitingList.user_id == user_id)

    if slot_id is not None:
        statement = statement.where(WaitingList.slot_id == slot_id)

    result = db.execute(statement)
    return result.rowcount or 0


def create_waiting_list_entry(
    db: Session,
    user_id: int,
    entry_data: WaitingListCreate,
) -> WaitingList:
    slot = db.scalar(
        select(ParkingSlot)
        .where(ParkingSlot.id == entry_data.slot_id)
        .with_for_update()
    )

    if slot is None:
        raise LookupError("Parking slot not found")

    if entry_data.start_time <= datetime.now(timezone.utc):
        raise ValueError("Requested start time must be in the future")

    conflict = db.scalar(
        select(Booking.id)
        .where(
            Booking.slot_id == entry_data.slot_id,
            Booking.status == "confirmed",
            Booking.start_time < entry_data.end_time,
            Booking.end_time > entry_data.start_time,
        )
        .limit(1)
    )

    if conflict is None:
        raise ValueError(
            "This slot is available. Please create a booking instead."
        )

    existing_entry = db.scalar(
        select(WaitingList.id).where(
            WaitingList.user_id == user_id,
            WaitingList.slot_id == entry_data.slot_id,
            WaitingList.start_time == entry_data.start_time,
            WaitingList.end_time == entry_data.end_time,
            WaitingList.status.in_(["waiting", "notified"]),
        )
    )

    if existing_entry is not None:
        raise ValueError("You are already on this waiting list")

    entry = WaitingList(
        user_id=user_id,
        slot_id=entry_data.slot_id,
        start_time=entry_data.start_time,
        end_time=entry_data.end_time,
        status="waiting",
    )

    db.add(entry)

    try:
        db.commit()
        db.refresh(entry)
    except IntegrityError as exc:
        db.rollback()
        raise ValueError("Unable to create waiting-list entry") from exc

    return entry


def get_user_waiting_list(
    db: Session,
    user_id: int,
    skip: int = 0,
    limit: int = 20,
) -> list[WaitingList]:
    try:
        expire_waiting_list_entries(db, user_id=user_id)
        db.commit()
    except Exception:
        db.rollback()
        raise

    statement = (
        select(WaitingList)
        .where(WaitingList.user_id == user_id)
        .order_by(WaitingList.created_at, WaitingList.id)
        .offset(skip)
        .limit(limit)
    )

    return list(db.scalars(statement).all())


def cancel_waiting_list_entry(
    db: Session,
    entry_id: int,
    user_id: int,
) -> WaitingList | None:
    entry = db.scalar(
        select(WaitingList)
        .where(
            WaitingList.id == entry_id,
            WaitingList.user_id == user_id,
        )
        .with_for_update()
    )

    if entry is None:
        return None

    if entry.status not in ("waiting", "notified"):
        raise ValueError("This waiting-list entry cannot be cancelled")

    entry.status = "cancelled"

    db.commit()
    db.refresh(entry)

    return entry


def promote_next_waiting_user(
    db: Session,
    slot_id: int,
    available_start: datetime,
    available_end: datetime,
) -> WaitingList | None:
    """
    Promote the earliest eligible waiting-list entry.

    The caller must hold the parking-slot row lock.
    The caller owns the transaction commit.
    """

    if available_end <= available_start:
        raise ValueError("Available time window must have a valid duration")

    now = datetime.now(timezone.utc)

    expire_waiting_list_entries(db, slot_id=slot_id)

    entries = db.scalars(
        select(WaitingList)
        .where(
            WaitingList.slot_id == slot_id,
            WaitingList.status == "waiting",
            WaitingList.start_time < available_end,
            WaitingList.end_time > available_start,
            WaitingList.start_time > now,
            WaitingList.end_time > now,
        )
        .order_by(WaitingList.created_at, WaitingList.id)
        .with_for_update()
    ).all()

    # Load database-ordered entries into our manual FIFO Queue.
    waiting_queue: FIFOQueue[WaitingList] = FIFOQueue()

    for entry in entries:
        waiting_queue.enqueue(entry)

    # Process the queue in First-In, First-Out order.
    while not waiting_queue.is_empty():
        entry = waiting_queue.dequeue()

        conflict = db.scalar(
            select(Booking.id)
            .where(
                Booking.slot_id == slot_id,
                Booking.status == "confirmed",
                Booking.start_time < entry.end_time,
                Booking.end_time > entry.start_time,
            )
            .limit(1)
        )

        if conflict is not None:
            continue

        booking = Booking(
            user_id=entry.user_id,
            slot_id=entry.slot_id,
            start_time=entry.start_time,
            end_time=entry.end_time,
            status="confirmed",
        )

        db.add(booking)
        entry.status = "notified"

        # The caller commits the entire transaction.
        db.flush()

        return entry

    return None
