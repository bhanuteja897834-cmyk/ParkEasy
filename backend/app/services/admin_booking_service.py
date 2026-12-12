from sqlalchemy import func, select
from sqlalchemy.orm import Session, joinedload

from app.models import Booking, ParkingSlot


def get_admin_bookings(
    db: Session,
    skip: int = 0,
    limit: int = 20,
    status_filter: str | None = None,
    lot_id: int | None = None,
) -> dict:
    """Return paginated platform-wide booking records for administrators."""

    filters = []

    if status_filter is not None:
        filters.append(Booking.status == status_filter)

    if lot_id is not None:
        filters.append(ParkingSlot.lot_id == lot_id)

    count_statement = (
        select(func.count(Booking.id))
        .select_from(Booking)
        .join(Booking.slot)
    )

    statement = (
        select(Booking)
        .join(Booking.slot)
        .options(
            joinedload(Booking.user),
            joinedload(Booking.slot).joinedload(ParkingSlot.lot),
        )
        .order_by(Booking.created_at.desc(), Booking.id.desc())
        .offset(skip)
        .limit(limit)
    )

    if filters:
        count_statement = count_statement.where(*filters)
        statement = statement.where(*filters)

    total = db.scalar(count_statement) or 0
    bookings = db.scalars(statement).unique().all()

    items = []

    for booking in bookings:
        slot = booking.slot
        lot = slot.lot
        customer = booking.user

        items.append({
            "id": booking.id,
            "user_id": booking.user_id,
            "customer_name": customer.name,
            "customer_email": customer.email,
            "slot_id": booking.slot_id,
            "slot_number": slot.slot_number,
            "slot_type": slot.slot_type,
            "lot_id": lot.id,
            "lot_name": lot.name,
            "lot_address": lot.address,
            "hourly_rate": lot.hourly_rate,
            "start_time": booking.start_time,
            "end_time": booking.end_time,
            "status": booking.status,
            "created_at": booking.created_at,
        })

    return {
        "items": items,
        "total": total,
        "skip": skip,
        "limit": limit,
    }
