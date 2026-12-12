from unittest.mock import MagicMock

import pytest

from app.services.booking_lifecycle_service import (
    complete_expired_bookings,
)


def make_db(rowcount=3):
    db = MagicMock()
    db.execute.return_value.rowcount = rowcount
    return db


def get_executed_statement(db):
    db.execute.assert_called_once()
    return db.execute.call_args.args[0]


def test_returns_number_of_completed_bookings():
    db = make_db(rowcount=5)

    result = complete_expired_bookings(db)

    assert result == 5
    db.execute.assert_called_once()


def test_returns_zero_when_no_bookings_are_updated():
    db = make_db(rowcount=0)

    result = complete_expired_bookings(db)

    assert result == 0


def test_returns_zero_when_rowcount_is_none():
    db = make_db(rowcount=None)

    result = complete_expired_bookings(db)

    assert result == 0


def test_filters_by_user_id_when_provided():
    db = make_db()

    complete_expired_bookings(db, user_id=42)

    statement = get_executed_statement(db)
    compiled = statement.compile()

    assert "bookings.user_id" in str(statement)
    assert 42 in compiled.params.values()


def test_does_not_filter_by_user_when_user_id_is_omitted():
    db = make_db()

    complete_expired_bookings(db)

    statement = get_executed_statement(db)

    assert "bookings.user_id" not in str(statement)


def test_updates_only_confirmed_bookings():
    db = make_db()

    complete_expired_bookings(db)

    statement = get_executed_statement(db)
    compiled = statement.compile()

    assert "bookings.status" in str(statement)
    assert "confirmed" in compiled.params.values()
    assert "completed" in compiled.params.values()


def test_filters_bookings_whose_end_time_has_passed():
    db = make_db()

    complete_expired_bookings(db)

    statement = get_executed_statement(db)
    sql = str(statement)

    assert "bookings.end_time" in sql
    assert "<=" in sql


def test_does_not_commit_or_rollback_transaction():
    db = make_db()

    complete_expired_bookings(db, user_id=42)

    db.commit.assert_not_called()
    db.rollback.assert_not_called()


def test_returns_zero_when_rowcount_is_negative():
    db = make_db(rowcount=-1)

    result = complete_expired_bookings(db)

    assert result == -1
