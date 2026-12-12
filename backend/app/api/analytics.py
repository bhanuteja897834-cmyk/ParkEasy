from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.services.occupancy_service import (
    build_hourly_occupancy,
    query_occupancy_range,
)


router = APIRouter(
    prefix="/analytics",
    tags=["Analytics"],
)


@router.get("/parking-lots/{lot_id}/occupancy")
def get_parking_lot_occupancy(
    lot_id: int,
    start_time: datetime,
    start_hour: int = Query(default=0, ge=0, le=24),
    end_hour: int = Query(default=24, ge=0, le=24),
    db: Session = Depends(get_db),
):
    try:
        hourly_buckets, segment_tree = build_hourly_occupancy(
            db=db,
            lot_id=lot_id,
            start_time=start_time,
        )

        total_occupied_slot_hours = query_occupancy_range(
            segment_tree=segment_tree,
            start_hour=start_hour,
            end_hour=end_hour,
        )

        return {
            "lot_id": lot_id,
            "start_time": start_time,
            "hourly_occupancy": hourly_buckets,
            "queried_range": {
                "start_hour": start_hour,
                "end_hour": end_hour,
            },
            "total_occupied_slot_hours": total_occupied_slot_hours,
        }

    except LookupError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc

    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=str(exc),
        ) from exc
