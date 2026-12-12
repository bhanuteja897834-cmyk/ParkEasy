from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest
from sqlalchemy.exc import IntegrityError

from app.schemas.navigation import (
    NavigationNodeCreate,
    NavigationEdgeCreate,
)
from app.services.navigation_management_service import (
    create_navigation_node,
    create_navigation_edge,
)


def make_db(lot_exists=True, node_ids=None):
    db = MagicMock()

    db.get.return_value = (
        SimpleNamespace(id=1) if lot_exists else None
    )

    db.scalars.return_value.all.return_value = (
        [101, 102] if node_ids is None else node_ids
    )

    return db


def make_node_data():
    return NavigationNodeCreate(
        lot_id=1,
        name="  Main Entrance  ",
        node_type="entrance",
    )


def make_edge_data():
    return NavigationEdgeCreate(
        lot_id=1,
        source_node_id=101,
        destination_node_id=102,
        distance_meters=12.5,
        bidirectional=True,
    )


def make_integrity_error():
    return IntegrityError(
        "INSERT statement",
        {},
        Exception("duplicate or constraint violation"),
    )


def test_creates_navigation_node_successfully():
    db = make_db()

    result = create_navigation_node(db, make_node_data())

    assert result.lot_id == 1
    assert result.name == "Main Entrance"
    assert result.node_type == "entrance"

    db.add.assert_called_once_with(result)
    db.commit.assert_called_once()
    db.refresh.assert_called_once_with(result)
    db.rollback.assert_not_called()


def test_rejects_navigation_node_for_missing_lot():
    db = make_db(lot_exists=False)

    with pytest.raises(LookupError, match="Parking lot not found"):
        create_navigation_node(db, make_node_data())

    db.add.assert_not_called()
    db.commit.assert_not_called()


def test_rolls_back_duplicate_navigation_node():
    db = make_db()
    db.commit.side_effect = make_integrity_error()

    with pytest.raises(
        ValueError,
        match="A navigation node with this name already exists in the lot",
    ):
        create_navigation_node(db, make_node_data())

    db.add.assert_called_once()
    db.rollback.assert_called_once()
    db.refresh.assert_not_called()


def test_creates_navigation_edge_successfully():
    db = make_db(node_ids=[101, 102])

    result = create_navigation_edge(db, make_edge_data())

    assert result.lot_id == 1
    assert result.source_node_id == 101
    assert result.destination_node_id == 102
    assert float(result.distance_meters) == 12.5
    assert result.bidirectional is True

    db.add.assert_called_once_with(result)
    db.commit.assert_called_once()
    db.refresh.assert_called_once_with(result)
    db.rollback.assert_not_called()
    db.scalars.assert_called_once()


def test_rejects_navigation_edge_for_missing_lot():
    db = make_db(lot_exists=False)

    with pytest.raises(LookupError, match="Parking lot not found"):
        create_navigation_edge(db, make_edge_data())

    db.scalars.assert_not_called()
    db.add.assert_not_called()
    db.commit.assert_not_called()


@pytest.mark.parametrize(
    "existing_node_ids",
    [
        [],
        [101],
        [102],
    ],
)
def test_rejects_edge_when_both_nodes_are_not_in_selected_lot(
    existing_node_ids,
):
    db = make_db(node_ids=existing_node_ids)

    with pytest.raises(
        LookupError,
        match="Both navigation nodes must exist in the selected parking lot",
    ):
        create_navigation_edge(db, make_edge_data())

    db.add.assert_not_called()
    db.commit.assert_not_called()


def test_rolls_back_duplicate_navigation_edge():
    db = make_db(node_ids=[101, 102])
    db.commit.side_effect = make_integrity_error()

    with pytest.raises(
        ValueError,
        match="This navigation connection already exists",
    ):
        create_navigation_edge(db, make_edge_data())

    db.add.assert_called_once()
    db.rollback.assert_called_once()
    db.refresh.assert_not_called()
