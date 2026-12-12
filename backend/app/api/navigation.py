from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.dependencies import get_current_admin
from app.db.database import get_db
from app.models import User
from app.schemas.navigation import (
    NavigationNodeCreate,
    NavigationNodeResponse,
    NavigationEdgeCreate,
    NavigationEdgeResponse,
    NavigationRouteRequest,
    NavigationRouteResponse,
)
from app.services.navigation_graph_service import find_parking_route
from app.services.navigation_management_service import (
    create_navigation_node,
    create_navigation_edge,
)


router = APIRouter(
    prefix="/navigation",
    tags=["Navigation"],
)


@router.post(
    "/nodes",
    response_model=NavigationNodeResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_node(
    node_data: NavigationNodeCreate,
    db: Session = Depends(get_db),
    current_admin: User = Depends(get_current_admin),
):
    try:
        return create_navigation_node(db, node_data)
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


@router.post(
    "/edges",
    response_model=NavigationEdgeResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_edge(
    edge_data: NavigationEdgeCreate,
    db: Session = Depends(get_db),
    current_admin: User = Depends(get_current_admin),
):
    try:
        return create_navigation_edge(db, edge_data)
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


@router.post(
    "/route",
    response_model=NavigationRouteResponse,
)
def calculate_route(
    route_data: NavigationRouteRequest,
    db: Session = Depends(get_db),
):
    try:
        result = find_parking_route(
            db=db,
            lot_id=route_data.lot_id,
            source_node_id=route_data.source_node_id,
            destination_node_id=route_data.destination_node_id,
            strategy=route_data.strategy,
        )

        return {
            "lot_id": route_data.lot_id,
            **result,
        }

    except LookupError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc
