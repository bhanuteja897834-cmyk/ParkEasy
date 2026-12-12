import pytest

from app.algorithms.hash_map import HashMap


def test_put_and_get():
    mapping = HashMap[int, str]()

    mapping.put(1, "A")
    mapping.put(2, "B")

    assert mapping.get(1) == "A"
    assert mapping.get(2) == "B"


def test_update_existing_key():
    mapping = HashMap[int, str]()

    mapping.put(1, "Old")
    mapping.put(1, "New")

    assert mapping.get(1) == "New"
    assert mapping.size() == 1


def test_collision_handling():
    mapping = HashMap[int, str](8)

    # These integer keys collide under the initial capacity of 8.
    mapping.put(1, "A")
    mapping.put(9, "B")
    mapping.put(17, "C")

    assert mapping.get(1) == "A"
    assert mapping.get(9) == "B"
    assert mapping.get(17) == "C"


def test_delete():
    mapping = HashMap[int, str]()

    mapping.put(1, "A")
    mapping.remove(1)

    assert not mapping.contains(1)
    assert mapping.size() == 0


def test_tombstone_preserves_collision_chain():
    mapping = HashMap[int, str](8)

    mapping.put(1, "A")
    mapping.put(9, "B")
    mapping.put(17, "C")

    mapping.remove(9)

    assert mapping.get(17) == "C"

    mapping.put(25, "D")

    assert mapping.get(1) == "A"
    assert mapping.get(17) == "C"
    assert mapping.get(25) == "D"


def test_dynamic_resizing():
    mapping = HashMap[int, int](4)

    for key in range(1000):
        mapping.put(key, key * 10)

    for key in range(1000):
        assert mapping.get(key) == key * 10

    assert mapping.size() == 1000


def test_missing_key_default():
    mapping = HashMap[int, str]()

    assert mapping.get(99) is None
    assert mapping.get(99, "Not Found") == "Not Found"


def test_contains():
    mapping = HashMap[int, str]()

    mapping.put(10, "ParkEasy")

    assert mapping.contains(10)
    assert not mapping.contains(20)


def test_remove_missing_key():
    mapping = HashMap[int, str]()

    with pytest.raises(KeyError):
        mapping.remove(99)


def test_empty_hash_map():
    mapping = HashMap[int, str]()

    assert mapping.is_empty()
    assert mapping.size() == 0
    assert len(mapping) == 0
