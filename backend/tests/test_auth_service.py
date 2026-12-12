from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest
from sqlalchemy.exc import IntegrityError

from app.models import User
from app.schemas.user import UserCreate
from app.core.security import verify_password
from app.services import auth_service


def make_user_data():
    return UserCreate(
        name="  Test User  ",
        email="  TEST.USER@example.com  ",
        password="ParkEasy@2026",
    )


def make_db():
    return MagicMock()


def make_integrity_error():
    return IntegrityError(
        "INSERT statement",
        {},
        Exception("duplicate email"),
    )


def test_registers_user_successfully_with_normalized_details():
    db = make_db()
    db.scalar.return_value = None

    result = auth_service.register_user(
        db,
        make_user_data(),
    )

    assert isinstance(result, User)
    assert result.name == "Test User"
    assert result.email == "test.user@example.com"

    assert result.password_hash != "ParkEasy@2026"
    assert verify_password(
        "ParkEasy@2026",
        result.password_hash,
    )

    assert result.password_hash.startswith("$argon2")

    db.scalar.assert_called_once()
    db.add.assert_called_once_with(result)
    db.commit.assert_called_once()
    db.refresh.assert_called_once_with(result)
    db.rollback.assert_not_called()


def test_duplicate_email_is_rejected_before_user_creation(monkeypatch):
    db = make_db()
    db.scalar.return_value = SimpleNamespace(id=1)

    hash_mock = MagicMock(
        side_effect=AssertionError(
            "Password should not be hashed for duplicate email"
        )
    )

    monkeypatch.setattr(
        auth_service,
        "hash_password",
        hash_mock,
    )

    with pytest.raises(
        ValueError,
        match="Email is already registered",
    ):
        auth_service.register_user(
            db,
            make_user_data(),
        )

    db.add.assert_not_called()
    db.commit.assert_not_called()
    hash_mock.assert_not_called()


def test_duplicate_email_query_uses_normalized_email():
    db = make_db()
    db.scalar.return_value = None

    auth_service.register_user(
        db,
        make_user_data(),
    )

    statement = db.scalar.call_args.args[0]
    compiled = statement.compile()

    assert "users.email" in str(statement)
    assert "test.user@example.com" in compiled.params.values()


def test_rolls_back_when_database_rejects_duplicate_email():
    db = make_db()
    db.scalar.return_value = None
    db.commit.side_effect = make_integrity_error()

    with pytest.raises(
        ValueError,
        match="Email is already registered",
    ):
        auth_service.register_user(
            db,
            make_user_data(),
        )

    db.add.assert_called_once()
    db.rollback.assert_called_once()
    db.refresh.assert_not_called()


def test_user_password_hashes_are_not_plaintext():
    db = make_db()
    db.scalar.return_value = None

    password = "AnotherSecure@2026"

    data = UserCreate(
        name="Password Test",
        email="password.test@example.com",
        password=password,
    )

    result = auth_service.register_user(db, data)

    assert result.password_hash != password
    assert not result.password_hash.endswith(password)
    assert verify_password(password, result.password_hash)
    assert not verify_password("WrongPassword@2026", result.password_hash)
