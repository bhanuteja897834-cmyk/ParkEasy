from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest

from app.algorithms.segment_tree import SegmentTree
from app.services.occupancy_service import (
    build_hourly_occupancy,
    query_occupancy_range,
)


def aligned_start():
    now = datetime.now(timezone.utc)
    return now.replace(
        minute=0,
        second=0,
        microsecond=0,
    ) + timedelta(days=1)


def make_db(booking_rows=(), lot_exists=True):
    db = MagicMock()

    if lot_exists:
        db.get.return_value = SimpleNamespace(id=1)
    else:
        db.get.return_value = None

    db.execute.return_value.all.return_value = list(booking_rows)

    return db


def test_rejects_naive_start_time():
    start = aligned_start().replace(tzinfo=None)
    db = make_db()

    with pytest.raises(
        ValueError,
        match="Start time must include timezone information",
    ):
        build_hourly_occupancy(db, 1, start)

    db.get.assert_not_called()


@pytest.mark.parametrize(
    "offset",
    [
        timedelta(minutes=30),
        timedelta(seconds=30),
        timedelta(microseconds=1),
    ],
)
def test_rejects_start_time_not_aligned_to_hour(offset):
    start = aligned_start() + offset
    db = make_db()

    with pytest.raises(
        ValueError,
        match="Start time must be aligned to a full hour",
    ):
        build_hourly_occupancy(db, 1, start)

    db.get.assert_not_called()


def test_rejects_missing_parking_lot():
    start = aligned_start()
    db = make_db(lot_exists=False)

    with pytest.raises(LookupError, match="Parking lot not found"):
        build_hourly_occupancy(db, 999, start)

    db.execute.assert_not_called()


def test_returns_24_hourly_buckets():
    start = aligned_start()
    db = make_db()

    buckets, tree = build_hourly_occupancy(db, 1, start)

    assert len(buckets) == 24
    assert tree.query(0, 24) == 0

    for hour, bucket in enumerate(buckets):
        assert bucket["hour_index"] == hour
        assert bucket["start_time"] == start + timedelta(hours=hour)
        assert bucket["end_time"] == start + timedelta(hours=hour + 1)
        assert bucket["occupied_slots"] == 0


def test_empty_bookings_produce_zero_occupancy():
    start = aligned_start()
    db = make_db([])

    buckets, tree = build_hourly_occupancy(db, 1, start)

    assert all(bucket["occupied_slots"] == 0 for bucket in buckets)
    assert tree.query(0, 24) == 0


def test_counts_distinct_slots_once_per_hour():
    start = aligned_start()

    booking_rows = [
        # Slot 1 has two overlapping bookings in hour 0.
        (1, start + timedelta(minutes=10),
            start + timedelta(hours=1, minutes=10)),
        (1, start + timedelta(minutes=20),
            start + timedelta(minutes=40)),

        # Slot 2 overlaps hours 0 and 1.
        (2, start + timedelta(minutes=59),
            start + timedelta(hours=2)),

        # Slot 3 starts exactly at hour 2.
        (3, start + timedelta(hours=2),
            start + timedelta(hours=3)),

        # Slot 4 starts before the requested window.
        (4, start - timedelta(hours=1),
            start + timedelta(minutes=30)),
    ]

    db = make_db(booking_rows)

    buckets, tree = build_hourly_occupancy(db, 1, start)

    assert buckets[0]["occupied_slots"] == 3
    assert buckets[1]["occupied_slots"] == 2
    assert buckets[2]["occupied_slots"] == 1
    assert buckets[3]["occupied_slots"] == 0

    assert tree.query(0, 3) == 6


def test_booking_crossing_hour_boundary_counts_in_both_hours():
    start = aligned_start()

    booking_rows = [
        (
            10,
            start + timedelta(minutes=45),
            start + timedelta(hours=1, minutes=15),
        ),
    ]

    db = make_db(booking_rows)

    buckets, tree = build_hourly_occupancy(db, 1, start)

    assert buckets[0]["occupied_slots"] == 1
    assert buckets[1]["occupied_slots"] == 1
    assert tree.query(0, 2) == 2


def test_booking_ending_at_hour_boundary_does_not_overlap_next_hour():
    start = aligned_start()

    booking_rows = [
        (
            10,
            start,
            start + timedelta(hours=1),
        ),
    ]

    db = make_db(booking_rows)

    buckets, _ = build_hourly_occupancy(db, 1, start)

    assert buckets[0]["occupied_slots"] == 1
    assert buckets[1]["occupied_slots"] == 0


def test_query_full_occupancy_range():
    tree = SegmentTree([2, 3, 1, 4, 0])

    assert query_occupancy_range(tree, 0, 5) == 10


def test_query_partial_occupancy_range():
    tree = SegmentTree([2, 3, 1, 4, 0])

    assert query_occupancy_range(tree, 1, 4) == 8


def test_query_single_hour():
    tree = SegmentTree([2, 3, 1, 4, 0])

    assert query_occupancy_range(tree, 2, 3) == 1


def test_query_empty_range():
    tree = SegmentTree([2, 3, 1, 4, 0])

    assert query_occupancy_range(tree, 2, 2) == 0


@pytest.mark.parametrize(
    ("start_hour", "end_hour"),
    [
        (-1, 2),
        (0, 25),
        (5, 4),
        (25, 25),
    ],
)
def test_rejects_invalid_occupancy_range(start_hour, end_hour):
    tree = SegmentTree([1, 2, 3])

    with pytest.raises(
        ValueError,
        match="Hour range must be within 0 and 24",
    ):
        query_occupancy_range(tree, start_hour, end_hour)
