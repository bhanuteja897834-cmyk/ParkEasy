import pytest

from app.algorithms.graph_algorithms import WeightedGraph


def test_bfs_fewest_edges():
    graph = WeightedGraph[int]()

    graph.add_edge(1, 2, 10)
    graph.add_edge(2, 4, 10)
    graph.add_edge(1, 3, 2)
    graph.add_edge(3, 4, 2)

    assert graph.bfs(1, 4) == [1, 2, 4]


def test_dijkstra_shortest_distance():
    graph = WeightedGraph[int]()

    graph.add_edge(1, 2, 10)
    graph.add_edge(2, 4, 10)
    graph.add_edge(1, 3, 2)
    graph.add_edge(3, 4, 2)

    result = graph.dijkstra(1, 4)

    assert result == (4.0, [1, 3, 4])


def test_bfs_same_source_and_destination():
    graph = WeightedGraph[int]()
    graph.add_node(1)

    assert graph.bfs(1, 1) == [1]


def test_dijkstra_same_source_and_destination():
    graph = WeightedGraph[int]()
    graph.add_node(1)

    assert graph.dijkstra(1, 1) == (0.0, [1])


def test_unreachable_destination():
    graph = WeightedGraph[int]()

    graph.add_edge(1, 2, 5)
    graph.add_node(3)

    assert graph.bfs(1, 3) is None
    assert graph.dijkstra(1, 3) is None


def test_missing_source():
    graph = WeightedGraph[int]()
    graph.add_node(1)

    assert graph.bfs(99, 1) is None
    assert graph.dijkstra(99, 1) is None


def test_bidirectional_edges():
    graph = WeightedGraph[int]()

    graph.add_edge(1, 2, 5)

    assert graph.bfs(1, 2) == [1, 2]
    assert graph.bfs(2, 1) == [2, 1]


def test_directed_edges():
    graph = WeightedGraph[int]()

    graph.add_edge(1, 2, 5, bidirectional=False)

    assert graph.bfs(1, 2) == [1, 2]
    assert graph.bfs(2, 1) is None


def test_negative_weight_rejected():
    graph = WeightedGraph[int]()

    with pytest.raises(ValueError):
        graph.add_edge(1, 2, -5)


def test_non_finite_weight_rejected():
    graph = WeightedGraph[int]()

    with pytest.raises(ValueError):
        graph.add_edge(1, 2, float("inf"))


def test_dijkstra_multiple_paths():
    graph = WeightedGraph[int]()

    graph.add_edge(1, 2, 4)
    graph.add_edge(1, 3, 1)
    graph.add_edge(3, 2, 1)
    graph.add_edge(2, 4, 2)
    graph.add_edge(3, 4, 8)

    assert graph.dijkstra(1, 4) == (4.0, [1, 3, 2, 4])


def test_bfs_uses_fewest_edges_not_weights():
    graph = WeightedGraph[int]()

    graph.add_edge(1, 2, 100)
    graph.add_edge(2, 4, 100)
    graph.add_edge(1, 3, 1)
    graph.add_edge(3, 4, 1)
    graph.add_edge(1, 4, 500)

    assert graph.bfs(1, 4) == [1, 4]


def test_invalid_source_destination_weight():
    graph = WeightedGraph[int]()

    with pytest.raises(ValueError):
        graph.add_edge(1, 1, 5)


def test_string_nodes():
    graph = WeightedGraph[str]()

    graph.add_edge("Entrance", "Intersection", 10)
    graph.add_edge("Intersection", "Parking Area", 15)

    result = graph.dijkstra("Entrance", "Parking Area")

    assert result == (
        25.0,
        ["Entrance", "Intersection", "Parking Area"],
    )
