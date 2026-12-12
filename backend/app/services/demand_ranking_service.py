from datetime import datetime

from sqlalchemy.orm import Session

from app.algorithms.sorting import merge_sort, quick_sort
from app.services.occupancy_service import build_hourly_occupancy


def rank_peak_hours(
    db: Session,
    lot_id: int,
    start_time: datetime,
    limit: int = 10,
    algorithm: str = "merge",
) -> list[dict]:
    """
    Rank parking-lot hours by reservation-based occupancy.

    Highest occupancy appears first.
    Ties are resolved by earlier hour.

    Supported algorithms:
        - merge
        - quick
    """

    if not 1 <= limit <= 24:
        raise ValueError("Limit must be between 1 and 24")

    if algorithm not in ("merge", "quick"):
        raise ValueError("Algorithm must be 'merge' or 'quick'")

    hourly_buckets, _ = build_hourly_occupancy(
        db=db,
        lot_id=lot_id,
        start_time=start_time,
    )

    ranking_key = lambda bucket: (
        bucket["occupied_slots"],
        -bucket["hour_index"],
    )

    if algorithm == "merge":
        ranked = merge_sort(
            hourly_buckets,
            key=ranking_key,
            reverse=True,
        )
    else:
        ranked = quick_sort(
            hourly_buckets,
            key=ranking_key,
            reverse=True,
        )

    return ranked[:limit]
