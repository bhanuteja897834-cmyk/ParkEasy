from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.core.dependencies import get_current_user
from app.db.database import get_db
from app.models import User
from app.schemas.waiting_list import (
    WaitingListCreate,
    WaitingListResponse,
)
from app.services.waiting_list_service import (
    create_waiting_list_entry,
    get_user_waiting_list,
    cancel_waiting_list_entry,
)


router = APIRouter(
    prefix="/waiting-list",
    tags=["Waiting List"],
)


@router.post(
    "",
    response_model=WaitingListResponse,
    status_code=status.HTTP_201_CREATED,
)
def join_waiting_list(
    entry_data: WaitingListCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    try:
        return create_waiting_list_entry(
            db=db,
            user_id=current_user.id,
            entry_data=entry_data,
        )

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
    "/me",
    response_model=list[WaitingListResponse],
)
def list_my_waiting_entries(
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return get_user_waiting_list(
        db=db,
        user_id=current_user.id,
        skip=skip,
        limit=limit,
    )


@router.post(
    "/{entry_id}/cancel",
    response_model=WaitingListResponse,
)
def cancel_my_waiting_entry(
    entry_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    try:
        entry = cancel_waiting_list_entry(
            db=db,
            entry_id=entry_id,
            user_id=current_user.id,
        )

    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        ) from exc

    if entry is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Waiting-list entry not found",
        )

    return entry
