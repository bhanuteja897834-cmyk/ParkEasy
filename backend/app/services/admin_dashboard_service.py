from datetime import datetime, timezone

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import (
    Booking,
    ParkingLot,
    ParkingSlot,
    User,
    WaitingList,
)


def get_admin_dashboard_stats(db: Session) -> dict:
    """Calculate system-wide ParkEasy dashboard statistics."""

    now = datetime.now(timezone.utc)

    total_users = db.scalar(
        select(func.count()).select_from(User)
    ) or 0

    total_lots = db.scalar(
        select(func.count()).select_from(ParkingLot)
    ) or 0

    total_slots = db.scalar(
        select(func.count()).select_from(ParkingSlot)
    ) or 0

    total_bookings = db.scalar(
        select(func.count()).select_from(Booking)
    ) or 0

    confirmed_bookings = db.scalar(
        select(func.count()).select_from(Booking).where(
            Booking.status == "confirmed"
        )
    ) or 0

    cancelled_bookings = db.scalar(
        select(func.count()).select_from(Booking).where(
            Booking.status == "cancelled"
        )
    ) or 0

    completed_bookings = db.scalar(
        select(func.count()).select_from(Booking).where(
            Booking.status == "completed"
        )
    ) or 0

    waiting_entries = db.scalar(
        select(func.count()).select_from(WaitingList).where(
            WaitingList.status == "waiting"
        )
    ) or 0

    occupied_slots = db.scalar(
        select(func.count(func.distinct(Booking.slot_id)))
        .where(
            Booking.status == "confirmed",
            Booking.start_time <= now,
            Booking.end_time > now,
        )
    ) or 0

    available_slots = max(0, total_slots - occupied_slots)

    occupancy_percentage = (
        round((occupied_slots / total_slots) * 100, 2)
        if total_slots > 0
        else 0.0
    )

    return {
        "total_users": total_users,
        "total_parking_lots": total_lots,
        "total_parking_slots": total_slots,
        "total_bookings": total_bookings,
        "confirmed_bookings": confirmed_bookings,
        "cancelled_bookings": cancelled_bookings,
        "completed_bookings": completed_bookings,
        "waiting_list_entries": waiting_entries,
        "occupied_slots": occupied_slots,
        "available_slots": available_slots,
        "occupancy_percentage": occupancy_percentage,
    }
