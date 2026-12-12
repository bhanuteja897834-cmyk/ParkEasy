from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.schemas.recommendation import SlotRecommendationResponse
from app.services.slot_recommendation_service import (
    recommend_available_slots,
)


router = APIRouter(
    prefix="/recommendations",
    tags=["Recommendations"],
)


@router.get(
    "/parking-slots",
    response_model=list[SlotRecommendationResponse],
)
def get_recommended_parking_slots(
    start_time: datetime,
    end_time: datetime,
    limit: int = Query(default=10, ge=1, le=50),
    db: Session = Depends(get_db),
):
    try:
        recommendations = recommend_available_slots(
            db=db,
            start_time=start_time,
            end_time=end_time,
            limit=limit,
        )

        return [
            {
                "slot_id": slot.id,
                "lot_id": slot.lot_id,
                "slot_number": slot.slot_number,
                "slot_type": slot.slot_type,
                "hourly_rate": hourly_rate,
            }
            for slot, hourly_rate in recommendations
        ]

    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=str(exc),
        ) from exc
