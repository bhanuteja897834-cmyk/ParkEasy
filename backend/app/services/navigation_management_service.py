from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models import NavigationEdge, NavigationNode, ParkingLot
from app.schemas.navigation import (
    NavigationNodeCreate,
    NavigationEdgeCreate,
)


def create_navigation_node(
    db: Session,
    node_data: NavigationNodeCreate,
) -> NavigationNode:
    """Create a navigation node inside an existing parking lot."""

    lot = db.get(ParkingLot, node_data.lot_id)

    if lot is None:
        raise LookupError("Parking lot not found")

    node = NavigationNode(
        lot_id=node_data.lot_id,
        name=node_data.name.strip(),
        node_type=node_data.node_type,
    )

    db.add(node)

    try:
        db.commit()
        db.refresh(node)
    except IntegrityError as exc:
        db.rollback()
        raise ValueError(
            "A navigation node with this name already exists in the lot"
        ) from exc

    return node


def create_navigation_edge(
    db: Session,
    edge_data: NavigationEdgeCreate,
) -> NavigationEdge:
    """Connect two navigation nodes within the same parking lot."""

    lot = db.get(ParkingLot, edge_data.lot_id)

    if lot is None:
        raise LookupError("Parking lot not found")

    node_ids = set(
        db.scalars(
            select(NavigationNode.id).where(
                NavigationNode.lot_id == edge_data.lot_id,
                NavigationNode.id.in_([
                    edge_data.source_node_id,
                    edge_data.destination_node_id,
                ]),
            )
        ).all()
    )

    expected_ids = {
        edge_data.source_node_id,
        edge_data.destination_node_id,
    }

    if node_ids != expected_ids:
        raise LookupError(
            "Both navigation nodes must exist in the selected parking lot"
        )

    edge = NavigationEdge(
        lot_id=edge_data.lot_id,
        source_node_id=edge_data.source_node_id,
        destination_node_id=edge_data.destination_node_id,
        distance_meters=edge_data.distance_meters,
        bidirectional=edge_data.bidirectional,
    )

    db.add(edge)

    try:
        db.commit()
        db.refresh(edge)
    except IntegrityError as exc:
        db.rollback()
        raise ValueError(
            "This navigation connection already exists or violates a database constraint"
        ) from exc

    return edge
