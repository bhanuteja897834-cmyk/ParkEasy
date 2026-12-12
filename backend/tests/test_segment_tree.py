import random
import pytest

from app.algorithms.segment_tree import SegmentTree


def test_build_and_full_range_query():
    tree = SegmentTree([2, 4, 6, 8])

    assert tree.query(0, 4) == 20


def test_partial_range_query():
    tree = SegmentTree([2, 4, 6, 8, 10])

    assert tree.query(1, 4) == 18
    assert tree.query(2, 5) == 24


def test_single_element_query():
    tree = SegmentTree([5, 10, 15])

    assert tree.query(1, 2) == 10


def test_empty_range_query():
    tree = SegmentTree([5, 10, 15])

    assert tree.query(1, 1) == 0


def test_point_update():
    tree = SegmentTree([2, 4, 6, 8])

    tree.update(1, 20)

    assert tree.query(0, 4) == 36
    assert tree.query(1, 2) == 20


def test_multiple_updates():
    tree = SegmentTree([1, 2, 3, 4, 5])

    tree.update(0, 10)
    tree.update(4, 50)

    assert tree.query(0, 5) == 69


def test_negative_values():
    tree = SegmentTree([-5, 10, -3, 8])

    assert tree.query(0, 4) == 10
    assert tree.query(1, 3) == 7


def test_empty_segment_tree():
    tree = SegmentTree([])

    assert len(tree) == 0
    assert tree.query(0, 0) == 0


def test_invalid_query_range():
    tree = SegmentTree([1, 2, 3])

    with pytest.raises(IndexError):
        tree.query(-1, 2)

    with pytest.raises(IndexError):
        tree.query(0, 4)

    with pytest.raises(IndexError):
        tree.query(3, 2)


def test_invalid_update_index():
    tree = SegmentTree([1, 2, 3])

    with pytest.raises(IndexError):
        tree.update(3, 10)

    with pytest.raises(IndexError):
        tree.update(-1, 10)


def test_randomized_queries_and_updates():
    rng = random.Random(42)
    values = [rng.randint(-100, 100) for _ in range(500)]

    tree = SegmentTree(values)

    for _ in range(200):
        if rng.random() < 0.3:
            index = rng.randrange(len(values))
            value = rng.randint(-100, 100)

            values[index] = value
            tree.update(index, value)

        else:
            left = rng.randint(0, len(values))
            right = rng.randint(left, len(values))

            assert tree.query(left, right) == sum(values[left:right])


def test_type_validation():
    with pytest.raises(TypeError):
        SegmentTree([1, 2, 3.5])

    tree = SegmentTree([1, 2, 3])

    with pytest.raises(TypeError):
        tree.update(1, 2.5)


def test_tree_length():
    tree = SegmentTree([1, 2, 3, 4, 5])

    assert len(tree) == 5
