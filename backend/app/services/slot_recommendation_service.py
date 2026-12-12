from datetime import datetime, timezone
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.algorithms.hash_map import HashMap
from app.algorithms.min_heap import MinHeap
from app.models import Booking, ParkingLot, ParkingSlot


def recommend_available_slots(
    db: Session,
    start_time: datetime,
    end_time: datetime,
    limit: int = 10,
) -> list[tuple[ParkingSlot, Decimal]]:
    """
    Recommend available slots by ascending hourly rate.

    Hash Map:
        Indexes slots and unavailable slot IDs.

    Min Heap:
        Prioritizes available slots by hourly rate.
    """

    if start_time.tzinfo is None or start_time.utcoffset() is None:
        raise ValueError("Start time must include timezone information")

    if end_time.tzinfo is None or end_time.utcoffset() is None:
        raise ValueError("End time must include timezone information")

    if end_time <= start_time:
        raise ValueError("End time must be after start time")

    if start_time <= datetime.now(timezone.utc):
        raise ValueError("Start time must be in the future")

    if not 1 <= limit <= 50:
        raise ValueError("Limit must be between 1 and 50")

    rows = db.execute(
        select(ParkingSlot, ParkingLot.hourly_rate)
        .join(ParkingLot, ParkingSlot.lot_id == ParkingLot.id)
    ).all()

    if not rows:
        return []

    # Custom Hash Map: slot ID -> (slot, hourly rate)
    slot_index: HashMap[
        int, tuple[ParkingSlot, Decimal]
    ] = HashMap()

    for slot, hourly_rate in rows:
        slot_index.put(slot.id, (slot, hourly_rate))

    slot_ids = [slot.id for slot, _ in rows]

    # Find confirmed bookings that overlap the requested interval.
    unavailable_ids = db.scalars(
        select(Booking.slot_id).where(
            Booking.slot_id.in_(slot_ids),
            Booking.status == "confirmed",
            Booking.start_time < end_time,
            Booking.end_time > start_time,
        )
    ).all()

    # Custom Hash Map: unavailable slot ID -> True
    unavailable_index: HashMap[int, bool] = HashMap()

    for slot_id in unavailable_ids:
        unavailable_index.put(slot_id, True)

    # Custom Min Heap: (hourly rate, slot ID)
    min_heap: MinHeap[tuple[Decimal, int]] = MinHeap()

    for slot, hourly_rate in rows:
        if unavailable_index.contains(slot.id):
            continue

        min_heap.push((hourly_rate, slot.id))

    recommendations = []

    while not min_heap.is_empty() and len(recommendations) < limit:
        hourly_rate, slot_id = min_heap.pop()

        slot_data = slot_index.get(slot_id)

        if slot_data is not None:
            slot, _ = slot_data
            recommendations.append((slot, hourly_rate))

    return recommendations
