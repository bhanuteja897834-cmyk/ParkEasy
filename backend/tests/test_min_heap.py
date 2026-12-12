import random
import pytest

from app.algorithms.min_heap import MinHeap


def test_push_and_pop():
    heap = MinHeap()

    for value in [30, 10, 20, 5]:
        heap.push(value)

    assert heap.pop() == 5
    assert heap.pop() == 10
    assert heap.pop() == 20
    assert heap.pop() == 30


def test_heap_ordering():
    heap = MinHeap()

    values = [45, 12, 78, 3, 19, 56, 1]

    for value in values:
        heap.push(value)

    result = [heap.pop() for _ in range(len(values))]

    assert result == sorted(values)


def test_duplicate_values():
    heap = MinHeap()

    for value in [5, 2, 5, 1, 2]:
        heap.push(value)

    result = [heap.pop() for _ in range(5)]

    assert result == [1, 2, 2, 5, 5]


def test_peek():
    heap = MinHeap()

    heap.push(40)
    heap.push(10)
    heap.push(30)

    assert heap.peek() == 10
    assert heap.size() == 3


def test_empty_heap():
    heap = MinHeap()

    assert heap.is_empty()
    assert heap.size() == 0
    assert len(heap) == 0


def test_pop_empty_heap():
    heap = MinHeap()

    with pytest.raises(IndexError):
        heap.pop()


def test_peek_empty_heap():
    heap = MinHeap()

    with pytest.raises(IndexError):
        heap.peek()


def test_randomized_values():
    rng = random.Random(42)
    values = [rng.randint(-1000, 1000) for _ in range(2000)]

    heap = MinHeap()

    for value in values:
        heap.push(value)

    result = [heap.pop() for _ in range(len(values))]

    assert result == sorted(values)
    assert heap.is_empty()


def test_heap_reuse():
    heap = MinHeap()

    heap.push(50)
    assert heap.pop() == 50

    heap.push(20)
    heap.push(10)

    assert heap.pop() == 10
    assert heap.pop() == 20
    assert heap.is_empty()
