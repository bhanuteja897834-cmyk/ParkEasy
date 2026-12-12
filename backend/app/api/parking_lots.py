from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    Query,
    Response,
    status,
)
from sqlalchemy.orm import Session

from app.core.dependencies import get_current_admin
from app.db.database import get_db
from app.models import User
from app.schemas.parking_lot import (
    ParkingLotCreate,
    ParkingLotResponse,
    ParkingLotUpdate,
)
from app.services.parking_lot_service import (
    create_parking_lot,
    get_all_parking_lots,
    get_parking_lot_by_id,
    update_parking_lot,
    delete_parking_lot,
)


router = APIRouter(
    prefix="/parking-lots",
    tags=["Parking Lots"],
)


@router.get("", response_model=list[ParkingLotResponse])
def list_parking_lots(
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
):
    return get_all_parking_lots(db, skip, limit)


@router.get("/{lot_id}", response_model=ParkingLotResponse)
def get_parking_lot(
    lot_id: int,
    db: Session = Depends(get_db),
):
    lot = get_parking_lot_by_id(db, lot_id)

    if lot is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Parking lot not found",
        )

    return lot


@router.post(
    "",
    response_model=ParkingLotResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_lot(
    lot_data: ParkingLotCreate,
    db: Session = Depends(get_db),
    current_admin: User = Depends(get_current_admin),
):
    return create_parking_lot(db, lot_data)


@router.patch("/{lot_id}", response_model=ParkingLotResponse)
def update_lot(
    lot_id: int,
    lot_data: ParkingLotUpdate,
    db: Session = Depends(get_db),
    current_admin: User = Depends(get_current_admin),
):
    lot = update_parking_lot(db, lot_id, lot_data)

    if lot is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Parking lot not found",
        )

    return lot


@router.delete(
    "/{lot_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    response_class=Response,
)
def delete_lot(
    lot_id: int,
    db: Session = Depends(get_db),
    current_admin: User = Depends(get_current_admin),
):
    try:
        deleted = delete_parking_lot(db, lot_id)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        ) from exc

    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Parking lot not found",
        )

    return Response(status_code=status.HTTP_204_NO_CONTENT)
