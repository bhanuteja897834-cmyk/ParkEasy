from typing import Literal

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.dependencies import get_current_admin
from app.db.database import get_db
from app.models import User
from app.services.admin_dashboard_service import get_admin_dashboard_stats
from app.services.admin_booking_service import get_admin_bookings


router = APIRouter(
    prefix="/admin",
    tags=["Admin"],
)


@router.get("/dashboard")
def admin_dashboard(
    db: Session = Depends(get_db),
    current_admin: User = Depends(get_current_admin),
):
    return get_admin_dashboard_stats(db)

@router.get("/bookings")
def list_admin_bookings(
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=20, ge=1, le=100),
    booking_status: Literal["confirmed", "cancelled", "completed"] | None = Query(
        default=None,
        alias="status",
    ),
    lot_id: int | None = Query(default=None, ge=1),
    db: Session = Depends(get_db),
    current_admin: User = Depends(get_current_admin),
):
    return get_admin_bookings(
        db=db,
        skip=skip,
        limit=limit,
        status_filter=booking_status,
        lot_id=lot_id,
    )
