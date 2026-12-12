from typing import Generic, TypeVar


T = TypeVar("T")


class MinHeap(Generic[T]):
    """Manually implemented Min Heap using an array."""

    def __init__(self) -> None:
        self._items: list[T] = []

    def push(self, item: T) -> None:
        """Insert an element and restore the heap property."""
        self._items.append(item)
        self._sift_up(len(self._items) - 1)

    def pop(self) -> T:
        """Remove and return the minimum element."""
        if self.is_empty():
            raise IndexError("Cannot pop from an empty heap")

        minimum = self._items[0]
        last_item = self._items.pop()

        if self._items:
            self._items[0] = last_item
            self._sift_down(0)

        return minimum

    def peek(self) -> T:
        """Return the minimum element without removing it."""
        if self.is_empty():
            raise IndexError("Cannot peek into an empty heap")

        return self._items[0]

    def is_empty(self) -> bool:
        return len(self._items) == 0

    def size(self) -> int:
        return len(self._items)

    def __len__(self) -> int:
        return self.size()

    def _sift_up(self, index: int) -> None:
        """Move an element upwards until heap order is restored."""
        while index > 0:
            parent = (index - 1) // 2

            if not self._items[index] < self._items[parent]:
                break

            self._items[index], self._items[parent] = (
                self._items[parent],
                self._items[index],
            )

            index = parent

    def _sift_down(self, index: int) -> None:
        """Move an element downwards until heap order is restored."""
        size = len(self._items)

        while True:
            smallest = index
            left = 2 * index + 1
            right = 2 * index + 2

            if left < size and self._items[left] < self._items[smallest]:
                smallest = left

            if right < size and self._items[right] < self._items[smallest]:
                smallest = right

            if smallest == index:
                break

            self._items[index], self._items[smallest] = (
                self._items[smallest],
                self._items[index],
            )

            index = smallest
