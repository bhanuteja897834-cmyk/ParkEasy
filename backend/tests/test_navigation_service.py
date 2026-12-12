import pytest

from app.algorithms.graph_algorithms import WeightedGraph
from app.services.navigation_service import (
    find_fewest_hops_route,
    find_shortest_distance_route,
    find_route,
)


def make_graph():
    graph = WeightedGraph[int]()

    graph.add_edge(1, 2, 10)
    graph.add_edge(2, 4, 10)
    graph.add_edge(1, 3, 2)
    graph.add_edge(3, 4, 2)

    return graph


def test_fewest_hops_route():
    graph = make_graph()

    result = find_fewest_hops_route(graph, 1, 4)

    # BFS chooses the direct two-edge route based on insertion order.
    assert result == [1, 2, 4]


def test_shortest_distance_route():
    graph = make_graph()

    distance, path = find_shortest_distance_route(graph, 1, 4)

    assert distance == 4.0
    assert path == [1, 3, 4]


def test_fewest_hops_raises_when_no_route_exists():
    graph = WeightedGraph[int]()
    graph.add_edge(1, 2, 5)
    graph.add_node(3)

    with pytest.raises(LookupError, match="No route found"):
        find_fewest_hops_route(graph, 1, 3)


def test_shortest_distance_raises_when_no_route_exists():
    graph = WeightedGraph[int]()
    graph.add_edge(1, 2, 5)
    graph.add_node(3)

    with pytest.raises(LookupError, match="No route found"):
        find_shortest_distance_route(graph, 1, 3)


def test_find_route_with_fewest_hops_strategy():
    graph = make_graph()

    result = find_route(
        graph,
        1,
        4,
        strategy="fewest_hops",
    )

    assert result == {
        "strategy": "fewest_hops",
        "path": [1, 2, 4],
        "total_distance": None,
    }


def test_find_route_with_shortest_distance_strategy():
    graph = make_graph()

    result = find_route(
        graph,
        1,
        4,
        strategy="shortest_distance",
    )

    assert result == {
        "strategy": "shortest_distance",
        "path": [1, 3, 4],
        "total_distance": 4.0,
    }


def test_find_route_rejects_unsupported_strategy():
    graph = make_graph()

    with pytest.raises(
        ValueError,
        match="Strategy must be 'fewest_hops' or 'shortest_distance'",
    ):
        find_route(graph, 1, 4, strategy="fastest")


def test_default_strategy_is_shortest_distance():
    graph = make_graph()

    result = find_route(graph, 1, 4)

    assert result["strategy"] == "shortest_distance"
    assert result["path"] == [1, 3, 4]
    assert result["total_distance"] == 4.0


def test_route_when_source_equals_destination():
    graph = WeightedGraph[int]()
    graph.add_node(1)

    assert find_fewest_hops_route(graph, 1, 1) == [1]

    distance, path = find_shortest_distance_route(graph, 1, 1)

    assert distance == 0.0
    assert path == [1]


def test_fewest_hops_respects_directed_edges():
    graph = WeightedGraph[int]()

    graph.add_edge(1, 2, 5, bidirectional=False)

    assert find_fewest_hops_route(graph, 1, 2) == [1, 2]

    with pytest.raises(LookupError, match="No route found"):
        find_fewest_hops_route(graph, 2, 1)
