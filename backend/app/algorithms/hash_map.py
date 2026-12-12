from typing import Generic, TypeVar, cast


K = TypeVar("K")
V = TypeVar("V")


class HashMap(Generic[K, V]):
    """
    Manually implemented Hash Map using:
    - Open Addressing
    - Linear Probing
    - Tombstones for deletion
    - Dynamic resizing
    """

    _EMPTY = object()
    _DELETED = object()

    def __init__(self, initial_capacity: int = 8) -> None:
        if initial_capacity < 4:
            raise ValueError("Initial capacity must be at least 4")

        capacity = 1
        while capacity < initial_capacity:
            capacity *= 2

        self._buckets: list[object] = [self._EMPTY] * capacity
        self._size = 0
        self._used = 0

    def _find_slot(self, key: K, for_insert: bool = False) -> int | None:
        capacity = len(self._buckets)
        index = hash(key) % capacity
        first_deleted = None

        for _ in range(capacity):
            bucket = self._buckets[index]

            if bucket is self._EMPTY:
                if for_insert:
                    return first_deleted if first_deleted is not None else index
                return None

            if bucket is self._DELETED:
                if for_insert and first_deleted is None:
                    first_deleted = index

            else:
                stored_key, _ = cast(tuple[K, V], bucket)

                if stored_key == key:
                    return index

            index = (index + 1) % capacity

        return first_deleted if for_insert else None

    def _insert_without_resize(self, key: K, value: V) -> None:
        index = self._find_slot(key, for_insert=True)

        if index is None:
            raise RuntimeError("Hash map has no available slots")

        if self._buckets[index] is self._EMPTY:
            self._used += 1

        self._buckets[index] = (key, value)
        self._size += 1

    def _resize(self) -> None:
        old_buckets = self._buckets

        self._buckets = [self._EMPTY] * (len(old_buckets) * 2)
        self._size = 0
        self._used = 0

        for bucket in old_buckets:
            if bucket is not self._EMPTY and bucket is not self._DELETED:
                key, value = cast(tuple[K, V], bucket)
                self._insert_without_resize(key, value)

    def put(self, key: K, value: V) -> None:
        index = self._find_slot(key)

        if index is not None:
            self._buckets[index] = (key, value)
            return

        if (self._used + 1) / len(self._buckets) >= 0.7:
            self._resize()

        self._insert_without_resize(key, value)

    def get(self, key: K, default: V | None = None) -> V | None:
        index = self._find_slot(key)

        if index is None:
            return default

        _, value = cast(tuple[K, V], self._buckets[index])
        return value

    def remove(self, key: K) -> None:
        index = self._find_slot(key)

        if index is None:
            raise KeyError(key)

        self._buckets[index] = self._DELETED
        self._size -= 1

    def contains(self, key: K) -> bool:
        return self._find_slot(key) is not None

    def is_empty(self) -> bool:
        return self._size == 0

    def size(self) -> int:
        return self._size

    def __len__(self) -> int:
        return self._size
