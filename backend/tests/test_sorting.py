import random

from app.algorithms.sorting import merge_sort, quick_sort


def test_merge_sort_basic():
    values = [5, 2, 8, 1, 9, 3]

    assert merge_sort(values) == [1, 2, 3, 5, 8, 9]


def test_quick_sort_basic():
    values = [5, 2, 8, 1, 9, 3]

    assert quick_sort(values) == [1, 2, 3, 5, 8, 9]


def test_merge_sort_duplicates():
    values = [4, 2, 4, 1, 2, 1]

    assert merge_sort(values) == [1, 1, 2, 2, 4, 4]


def test_quick_sort_duplicates():
    values = [4, 2, 4, 1, 2, 1]

    assert quick_sort(values) == [1, 1, 2, 2, 4, 4]


def test_merge_sort_reverse():
    values = [5, 2, 8, 1, 9, 3]

    assert merge_sort(values, reverse=True) == [9, 8, 5, 3, 2, 1]


def test_quick_sort_reverse():
    values = [5, 2, 8, 1, 9, 3]

    assert quick_sort(values, reverse=True) == [9, 8, 5, 3, 2, 1]


def test_merge_sort_with_key():
    values = [
        {"name": "A", "price": 30},
        {"name": "B", "price": 10},
        {"name": "C", "price": 20},
    ]

    result = merge_sort(values, key=lambda x: x["price"])

    assert [x["price"] for x in result] == [10, 20, 30]


def test_quick_sort_with_key():
    values = [
        {"name": "A", "price": 30},
        {"name": "B", "price": 10},
        {"name": "C", "price": 20},
    ]

    result = quick_sort(values, key=lambda x: x["price"])

    assert [x["price"] for x in result] == [10, 20, 30]


def test_merge_sort_stability():
    values = [(2, "A"), (1, "B"), (2, "C"), (1, "D")]

    result = merge_sort(values, key=lambda x: x[0])

    assert result == [(1, "B"), (1, "D"), (2, "A"), (2, "C")]


def test_empty_and_single_element():
    assert merge_sort([]) == []
    assert quick_sort([]) == []

    assert merge_sort([10]) == [10]
    assert quick_sort([10]) == [10]


def test_already_sorted_and_reverse_sorted():
    values = list(range(100))

    assert merge_sort(values) == values
    assert quick_sort(values) == values

    reversed_values = values[::-1]

    assert merge_sort(reversed_values) == values
    assert quick_sort(reversed_values) == values


def test_randomized_sorting():
    rng = random.Random(42)

    for size in [10, 100, 500, 2000]:
        values = [
            rng.randint(-10000, 10000)
            for _ in range(size)
        ]

        expected = sorted(values)

        assert merge_sort(values) == expected
        assert quick_sort(values) == expected


def test_sorting_does_not_modify_original():
    values = [5, 1, 4, 2, 3]
    original = values.copy()

    merge_sort(values)
    assert values == original

    quick_sort(values)
    assert values == original
