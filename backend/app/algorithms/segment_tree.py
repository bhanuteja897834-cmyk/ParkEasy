class SegmentTree:
    """
    Manually implemented Segment Tree for range-sum queries.

    Supports:
        - O(n) construction
        - O(log n) point updates
        - O(log n) range-sum queries

    Range queries use half-open intervals [left, right).
    """

    def __init__(self, values: list[int]) -> None:
        if any(not isinstance(value, int) for value in values):
            raise TypeError("Segment Tree values must be integers")

        self.n = len(values)
        self.tree = [0] * (4 * self.n if self.n else 1)

        if self.n:
            self._build(values, 1, 0, self.n - 1)

    def _build(
        self,
        values: list[int],
        node: int,
        start: int,
        end: int,
    ) -> None:
        if start == end:
            self.tree[node] = values[start]
            return

        mid = (start + end) // 2

        self._build(values, 2 * node, start, mid)
        self._build(values, 2 * node + 1, mid + 1, end)

        self.tree[node] = (
            self.tree[2 * node] + self.tree[2 * node + 1]
        )

    def update(self, index: int, value: int) -> None:
        """Set the value at a particular index."""

        if not 0 <= index < self.n:
            raise IndexError("Segment Tree index out of range")

        if not isinstance(value, int):
            raise TypeError("Updated value must be an integer")

        self._update(1, 0, self.n - 1, index, value)

    def _update(
        self,
        node: int,
        start: int,
        end: int,
        index: int,
        value: int,
    ) -> None:
        if start == end:
            self.tree[node] = value
            return

        mid = (start + end) // 2

        if index <= mid:
            self._update(2 * node, start, mid, index, value)
        else:
            self._update(2 * node + 1, mid + 1, end, index, value)

        self.tree[node] = (
            self.tree[2 * node] + self.tree[2 * node + 1]
        )

    def query(self, left: int, right: int) -> int:
        """Return the sum over the half-open interval [left, right)."""

        if not 0 <= left <= right <= self.n:
            raise IndexError("Invalid query range")

        if left == right:
            return 0

        return self._query(
            1, 0, self.n - 1, left, right - 1
        )

    def _query(
        self,
        node: int,
        start: int,
        end: int,
        left: int,
        right: int,
    ) -> int:
        # No overlap
        if right < start or end < left:
            return 0

        # Complete overlap
        if left <= start and end <= right:
            return self.tree[node]

        mid = (start + end) // 2

        left_sum = self._query(
            2 * node, start, mid, left, right
        )

        right_sum = self._query(
            2 * node + 1, mid + 1, end, left, right
        )

        return left_sum + right_sum

    def __len__(self) -> int:
        return self.n
