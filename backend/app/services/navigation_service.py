from typing import Hashable, TypeVar

from app.algorithms.graph_algorithms import WeightedGraph


Node = TypeVar("Node", bound=Hashable)


def find_fewest_hops_route(
    graph: WeightedGraph[Node],
    source: Node,
    destination: Node,
) -> list[Node]:
    """Find a route with the fewest edges using BFS."""

    path = graph.bfs(source, destination)

    if path is None:
        raise LookupError("No route found between the selected locations")

    return path


def find_shortest_distance_route(
    graph: WeightedGraph[Node],
    source: Node,
    destination: Node,
) -> tuple[float, list[Node]]:
    """Find the minimum-distance route using Dijkstra's algorithm."""

    result = graph.dijkstra(source, destination)

    if result is None:
        raise LookupError("No route found between the selected locations")

    distance, path = result

    return distance, path


def find_route(
    graph: WeightedGraph[Node],
    source: Node,
    destination: Node,
    strategy: str = "shortest_distance",
) -> dict:
    """Select a route-finding algorithm."""

    if strategy == "fewest_hops":
        path = find_fewest_hops_route(
            graph, source, destination
        )

        return {
            "strategy": strategy,
            "path": path,
            "total_distance": None,
        }

    if strategy == "shortest_distance":
        distance, path = find_shortest_distance_route(
            graph, source, destination
        )

        return {
            "strategy": strategy,
            "path": path,
            "total_distance": distance,
        }

    raise ValueError(
        "Strategy must be 'fewest_hops' or 'shortest_distance'"
    )
