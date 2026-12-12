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
from app.schemas.parking_slot import (
    ParkingSlotCreate,
    ParkingSlotResponse,
    ParkingSlotUpdate,
)
from app.services.parking_slot_service import (
    create_parking_slot,
    get_slots_by_lot,
    get_parking_slot_by_id,
    update_parking_slot,
    delete_parking_slot,
)


router = APIRouter(
    prefix="/parking-slots",
    tags=["Parking Slots"],
)


@router.post(
    "",
    response_model=ParkingSlotResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_slot(
    slot_data: ParkingSlotCreate,
    db: Session = Depends(get_db),
    current_admin: User = Depends(get_current_admin),
):
    try:
        return create_parking_slot(db, slot_data)
    except LookupError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        ) from exc


@router.get(
    "/by-lot/{lot_id}",
    response_model=list[ParkingSlotResponse],
)
def list_slots_by_lot(
    lot_id: int,
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=50, ge=1, le=100),
    db: Session = Depends(get_db),
):
    return get_slots_by_lot(db, lot_id, skip, limit)


@router.get(
    "/{slot_id}",
    response_model=ParkingSlotResponse,
)
def get_slot(
    slot_id: int,
    db: Session = Depends(get_db),
):
    slot = get_parking_slot_by_id(db, slot_id)

    if slot is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Parking slot not found",
        )

    return slot


@router.patch(
    "/{slot_id}",
    response_model=ParkingSlotResponse,
)
def update_slot(
    slot_id: int,
    slot_data: ParkingSlotUpdate,
    db: Session = Depends(get_db),
    current_admin: User = Depends(get_current_admin),
):
    try:
        slot = update_parking_slot(db, slot_id, slot_data)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        ) from exc

    if slot is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Parking slot not found",
        )

    return slot


@router.delete(
    "/{slot_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    response_class=Response,
)
def delete_slot(
    slot_id: int,
    db: Session = Depends(get_db),
    current_admin: User = Depends(get_current_admin),
):
    try:
        deleted = delete_parking_slot(db, slot_id)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        ) from exc

    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Parking slot not found",
        )

    return Response(status_code=status.HTTP_204_NO_CONTENT)
