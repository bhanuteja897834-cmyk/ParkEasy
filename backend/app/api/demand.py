from datetime import datetime
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.services.demand_ranking_service import rank_peak_hours


router = APIRouter(
    prefix="/analytics",
    tags=["Analytics"],
)


@router.get("/parking-lots/{lot_id}/peak-hours")
def get_peak_hours(
    lot_id: int,
    start_time: datetime,
    limit: int = Query(default=10, ge=1, le=24),
    algorithm: Literal["merge", "quick"] = Query(default="merge"),
    db: Session = Depends(get_db),
):
    try:
        ranked_hours = rank_peak_hours(
            db=db,
            lot_id=lot_id,
            start_time=start_time,
            limit=limit,
            algorithm=algorithm,
        )

        return {
            "lot_id": lot_id,
            "algorithm": algorithm,
            "ranked_peak_hours": ranked_hours,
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
