import math
from typing import Generic, Hashable, TypeVar

from app.algorithms.fifo_queue import FIFOQueue
from app.algorithms.min_heap import MinHeap


Node = TypeVar("Node", bound=Hashable)


class WeightedGraph(Generic[Node]):
    """
    Weighted graph for representing parking-lot navigation.

    BFS:
        Finds a path with the fewest edges.

    Dijkstra:
        Finds a path with minimum total edge weight.
    """

    def __init__(self) -> None:
        self._adjacency: dict[Node, list[tuple[Node, float]]] = {}

    def add_node(self, node: Node) -> None:
        """Add a node to the graph."""
        if node not in self._adjacency:
            self._adjacency[node] = []

    def add_edge(
        self,
        source: Node,
        destination: Node,
        weight: float = 1.0,
        bidirectional: bool = True,
    ) -> None:
        """Connect two nodes with a non-negative edge weight."""

        if not isinstance(weight, (int, float)) or not math.isfinite(weight):
            raise ValueError("Edge weight must be a finite number")

        if weight < 0:
            raise ValueError("Edge weight cannot be negative")

        if source == destination:
            raise ValueError("Self-loops are not allowed")

        self.add_node(source)
        self.add_node(destination)

        self._adjacency[source].append((destination, float(weight)))

        if bidirectional:
            self._adjacency[destination].append((source, float(weight)))

    def _reconstruct_path(
        self,
        previous: dict[Node, Node],
        source: Node,
        destination: Node,
    ) -> list[Node]:
        path = []
        current = destination

        while current != source:
            path.append(current)
            current = previous[current]

        path.append(source)
        path.reverse()

        return path

    def bfs(
        self,
        source: Node,
        destination: Node,
    ) -> list[Node] | None:
        """
        Find a path with the fewest edges using BFS.
        Every edge is treated equally, regardless of weight.
        """

        if source not in self._adjacency or destination not in self._adjacency:
            return None

        queue: FIFOQueue[Node] = FIFOQueue()
        visited: set[Node] = {source}
        previous: dict[Node, Node] = {}

        queue.enqueue(source)

        while not queue.is_empty():
            current = queue.dequeue()

            if current == destination:
                return self._reconstruct_path(
                    previous, source, destination
                )

            for neighbor, _ in self._adjacency[current]:
                if neighbor not in visited:
                    visited.add(neighbor)
                    previous[neighbor] = current
                    queue.enqueue(neighbor)

        return None

    def dijkstra(
        self,
        source: Node,
        destination: Node,
    ) -> tuple[float, list[Node]] | None:
        """
        Find the minimum-weight path using Dijkstra's algorithm.
        Uses the manually implemented Min Heap.
        """

        if source not in self._adjacency or destination not in self._adjacency:
            return None

        if source == destination:
            return 0.0, [source]

        distances: dict[Node, float] = {source: 0.0}
        previous: dict[Node, Node] = {}

        # Counter avoids comparing arbitrary node objects on equal distances.
        sequence = 0

        priority_queue: MinHeap[tuple[float, int, Node]] = MinHeap()
        priority_queue.push((0.0, sequence, source))

        while not priority_queue.is_empty():
            current_distance, _, current = priority_queue.pop()

            # Ignore outdated heap entries.
            if current_distance > distances.get(current, math.inf):
                continue

            if current == destination:
                path = self._reconstruct_path(
                    previous, source, destination
                )
                return current_distance, path

            for neighbor, weight in self._adjacency[current]:
                new_distance = current_distance + weight

                if new_distance < distances.get(neighbor, math.inf):
                    distances[neighbor] = new_distance
                    previous[neighbor] = current

                    sequence += 1

                    priority_queue.push(
                        (new_distance, sequence, neighbor)
                    )

        return None
