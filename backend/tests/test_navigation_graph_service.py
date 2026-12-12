from decimal import Decimal
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest

from app.services.navigation_graph_service import (
    build_navigation_graph,
    find_parking_route,
)


def make_node(node_id):
    return SimpleNamespace(
        id=node_id,
        lot_id=1,
    )


def make_edge(source, destination, distance, bidirectional=True):
    return SimpleNamespace(
        source_node_id=source,
        destination_node_id=destination,
        distance_meters=Decimal(str(distance)),
        bidirectional=bidirectional,
        lot_id=1,
    )


def scalar_result(values):
    result = MagicMock()
    result.all.return_value = values
    return result


def make_db(nodes=(), edges=(), lot_exists=True):
    db = MagicMock()

    if lot_exists:
        db.get.return_value = SimpleNamespace(id=1)
    else:
        db.get.return_value = None

    db.scalars.side_effect = [
        scalar_result(nodes),
        scalar_result(edges),
    ]

    return db


def sample_nodes():
    return [
        make_node(1),
        make_node(2),
        make_node(3),
        make_node(4),
    ]


def sample_edges():
    return [
        make_edge(1, 2, 10),
        make_edge(2, 4, 10),
        make_edge(1, 3, 2),
        make_edge(3, 4, 2),
    ]


def test_builds_graph_from_database_nodes_and_edges():
    db = make_db(sample_nodes(), sample_edges())

    graph = build_navigation_graph(db, 1)

    assert graph.bfs(1, 4) == [1, 2, 4]
    assert graph.dijkstra(1, 4) == (4.0, [1, 3, 4])

    assert db.get.call_count == 1
    assert db.scalars.call_count == 2


def test_preserves_isolated_navigation_nodes():
    nodes = [make_node(1), make_node(2), make_node(3)]
    edges = [make_edge(1, 2, 5)]

    db = make_db(nodes, edges)

    graph = build_navigation_graph(db, 1)

    assert graph.bfs(3, 3) == [3]
    assert graph.bfs(1, 3) is None


def test_rejects_missing_parking_lot():
    db = make_db(lot_exists=False)

    with pytest.raises(LookupError, match="Parking lot not found"):
        build_navigation_graph(db, 999)

    db.scalars.assert_not_called()


def test_bidirectional_edge_is_loaded_correctly():
    nodes = [make_node(1), make_node(2)]
    edges = [make_edge(1, 2, 12, bidirectional=True)]

    db = make_db(nodes, edges)

    graph = build_navigation_graph(db, 1)

    assert graph.dijkstra(1, 2) == (12.0, [1, 2])
    assert graph.dijkstra(2, 1) == (12.0, [2, 1])


def test_directed_edge_is_loaded_correctly():
    nodes = [make_node(1), make_node(2)]
    edges = [make_edge(1, 2, 12, bidirectional=False)]

    db = make_db(nodes, edges)

    graph = build_navigation_graph(db, 1)

    assert graph.bfs(1, 2) == [1, 2]
    assert graph.bfs(2, 1) is None


def test_finds_shortest_distance_route():
    db = make_db(sample_nodes(), sample_edges())

    result = find_parking_route(
        db,
        lot_id=1,
        source_node_id=1,
        destination_node_id=4,
    )

    assert result == {
        "strategy": "shortest_distance",
        "path": [1, 3, 4],
        "total_distance": 4.0,
    }


def test_finds_fewest_hops_route():
    db = make_db(sample_nodes(), sample_edges())

    result = find_parking_route(
        db,
        lot_id=1,
        source_node_id=1,
        destination_node_id=4,
        strategy="fewest_hops",
    )

    assert result == {
        "strategy": "fewest_hops",
        "path": [1, 2, 4],
        "total_distance": None,
    }


def test_rejects_missing_source_node():
    db = make_db(sample_nodes(), sample_edges())

    with pytest.raises(
        LookupError,
        match="Source navigation node not found",
    ):
        find_parking_route(
            db,
            lot_id=1,
            source_node_id=999,
            destination_node_id=4,
        )


def test_rejects_missing_destination_node():
    db = make_db(sample_nodes(), sample_edges())

    with pytest.raises(
        LookupError,
        match="Destination navigation node not found",
    ):
        find_parking_route(
            db,
            lot_id=1,
            source_node_id=1,
            destination_node_id=999,
        )


def test_raises_when_no_path_connects_existing_nodes():
    nodes = [make_node(1), make_node(2)]
    db = make_db(nodes, [])

    with pytest.raises(LookupError, match="No route found"):
        find_parking_route(
            db,
            lot_id=1,
            source_node_id=1,
            destination_node_id=2,
        )


def test_route_to_same_node():
    nodes = [make_node(1)]
    db = make_db(nodes, [])

    result = find_parking_route(
        db,
        lot_id=1,
        source_node_id=1,
        destination_node_id=1,
    )

    assert result == {
        "strategy": "shortest_distance",
        "path": [1],
        "total_distance": 0.0,
    }


def test_rejects_unsupported_strategy():
    db = make_db(sample_nodes(), sample_edges())

    with pytest.raises(
        ValueError,
        match="Strategy must be 'fewest_hops' or 'shortest_distance'",
    ):
        find_parking_route(
            db,
            lot_id=1,
            source_node_id=1,
            destination_node_id=4,
            strategy="fastest",
        )
