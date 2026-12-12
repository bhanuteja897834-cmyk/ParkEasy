from sqlalchemy import select
from sqlalchemy.orm import Session

from app.algorithms.graph_algorithms import WeightedGraph
from app.models import NavigationEdge, NavigationNode, ParkingLot
from app.services.navigation_service import find_route


def build_navigation_graph(
    db: Session,
    lot_id: int,
) -> WeightedGraph[int]:
    """Load a parking lot's navigation network from PostgreSQL."""

    lot = db.get(ParkingLot, lot_id)

    if lot is None:
        raise LookupError("Parking lot not found")

    graph: WeightedGraph[int] = WeightedGraph()

    # Add all nodes, including isolated nodes.
    nodes = db.scalars(
        select(NavigationNode)
        .where(NavigationNode.lot_id == lot_id)
        .order_by(NavigationNode.id)
    ).all()

    for node in nodes:
        graph.add_node(node.id)

    # Load all connections belonging to this parking lot.
    edges = db.scalars(
        select(NavigationEdge)
        .where(NavigationEdge.lot_id == lot_id)
        .order_by(NavigationEdge.id)
    ).all()

    for edge in edges:
        graph.add_edge(
            source=edge.source_node_id,
            destination=edge.destination_node_id,
            weight=float(edge.distance_meters),
            bidirectional=edge.bidirectional,
        )

    return graph


def find_parking_route(
    db: Session,
    lot_id: int,
    source_node_id: int,
    destination_node_id: int,
    strategy: str = "shortest_distance",
) -> dict:
    """Find a route using the selected graph algorithm."""

    graph = build_navigation_graph(db, lot_id)

    if source_node_id not in graph._adjacency:
        raise LookupError("Source navigation node not found")

    if destination_node_id not in graph._adjacency:
        raise LookupError("Destination navigation node not found")

    return find_route(
        graph=graph,
        source=source_node_id,
        destination=destination_node_id,
        strategy=strategy,
    )
