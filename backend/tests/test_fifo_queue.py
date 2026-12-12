import pytest

from app.algorithms.fifo_queue import FIFOQueue


def test_enqueue_and_dequeue():
    queue = FIFOQueue[int]()

    queue.enqueue(10)
    queue.enqueue(20)
    queue.enqueue(30)

    assert queue.dequeue() == 10
    assert queue.dequeue() == 20
    assert queue.dequeue() == 30


def test_fifo_order():
    queue = FIFOQueue[str]()

    values = ["A", "B", "C", "D"]

    for value in values:
        queue.enqueue(value)

    result = []

    while not queue.is_empty():
        result.append(queue.dequeue())

    assert result == values


def test_peek():
    queue = FIFOQueue[int]()

    queue.enqueue(100)
    queue.enqueue(200)

    assert queue.peek() == 100
    assert queue.size() == 2


def test_empty_queue():
    queue = FIFOQueue[int]()

    assert queue.is_empty()
    assert queue.size() == 0
    assert len(queue) == 0


def test_dequeue_empty_queue():
    queue = FIFOQueue[int]()

    with pytest.raises(IndexError):
        queue.dequeue()


def test_peek_empty_queue():
    queue = FIFOQueue[int]()

    with pytest.raises(IndexError):
        queue.peek()


def test_queue_compaction():
    queue = FIFOQueue[int]()

    for value in range(200):
        queue.enqueue(value)

    for value in range(150):
        assert queue.dequeue() == value

    assert queue.size() == 50

    for value in range(200, 250):
        queue.enqueue(value)

    expected = list(range(150, 200)) + list(range(200, 250))

    for value in expected:
        assert queue.dequeue() == value

    assert queue.is_empty()


def test_reuse_after_emptying():
    queue = FIFOQueue[int]()

    queue.enqueue(10)
    assert queue.dequeue() == 10

    queue.enqueue(20)
    assert queue.dequeue() == 20

    assert queue.is_empty()
