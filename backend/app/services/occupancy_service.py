from datetime import datetime, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.algorithms.segment_tree import SegmentTree
from app.models import Booking, ParkingLot, ParkingSlot


def build_hourly_occupancy(
    db: Session,
    lot_id: int,
    start_time: datetime,
) -> tuple[list[dict], SegmentTree]:

    if start_time.tzinfo is None or start_time.utcoffset() is None:
        raise ValueError("Start time must include timezone information")

    if (
        start_time.minute != 0
        or start_time.second != 0
        or start_time.microsecond != 0
    ):
        raise ValueError("Start time must be aligned to a full hour")

    lot = db.get(ParkingLot, lot_id)

    if lot is None:
        raise LookupError("Parking lot not found")

    window_end = start_time + timedelta(hours=24)

    booking_rows = db.execute(
        select(
            Booking.slot_id,
            Booking.start_time,
            Booking.end_time,
        )
        .join(ParkingSlot, Booking.slot_id == ParkingSlot.id)
        .where(
            ParkingSlot.lot_id == lot_id,
            Booking.status == "confirmed",
            Booking.start_time < window_end,
            Booking.end_time > start_time,
        )
    ).all()

    occupancy_values = []
    hourly_buckets = []

    for hour in range(24):
        bucket_start = start_time + timedelta(hours=hour)
        bucket_end = bucket_start + timedelta(hours=1)

        # Count each physical parking slot only once per hour.
        occupied_slot_ids = {
            slot_id
            for slot_id, booking_start, booking_end in booking_rows
            if booking_start < bucket_end
            and booking_end > bucket_start
        }

        occupied = len(occupied_slot_ids)
        occupancy_values.append(occupied)

        hourly_buckets.append({
            "hour_index": hour,
            "start_time": bucket_start,
            "end_time": bucket_end,
            "occupied_slots": occupied,
        })

    segment_tree = SegmentTree(occupancy_values)

    return hourly_buckets, segment_tree


def query_occupancy_range(
    segment_tree: SegmentTree,
    start_hour: int,
    end_hour: int,
) -> int:

    if not 0 <= start_hour <= end_hour <= 24:
        raise ValueError("Hour range must be within 0 and 24")

    return segment_tree.query(start_hour, end_hour)
