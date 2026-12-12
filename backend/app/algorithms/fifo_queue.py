from typing import Generic, TypeVar


T = TypeVar("T")


class FIFOQueue(Generic[T]):
    """Manually implemented First-In, First-Out queue."""

    def __init__(self) -> None:
        self._items: list[T] = []
        self._head = 0

    def enqueue(self, item: T) -> None:
        """Add an item to the back of the queue."""
        self._items.append(item)

    def dequeue(self) -> T:
        """Remove and return the oldest item."""
        if self.is_empty():
            raise IndexError("Cannot dequeue from an empty queue")

        item = self._items[self._head]
        self._head += 1

        # Periodically release consumed elements.
        if self._head > 64 and self._head * 2 >= len(self._items):
            self._items = self._items[self._head:]
            self._head = 0

        if self._head == len(self._items):
            self._items.clear()
            self._head = 0

        return item

    def peek(self) -> T:
        """Return the oldest item without removing it."""
        if self.is_empty():
            raise IndexError("Cannot peek into an empty queue")

        return self._items[self._head]

    def is_empty(self) -> bool:
        return self._head >= len(self._items)

    def size(self) -> int:
        return len(self._items) - self._head

    def __len__(self) -> int:
        return self.size()
