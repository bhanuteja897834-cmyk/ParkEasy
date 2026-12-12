from datetime import timedelta

import jwt
import pytest

from app.core.security import (
    hash_password,
    verify_password,
    create_access_token,
    decode_access_token,
)


def test_creates_and_decodes_access_token():
    token = create_access_token(subject=123)

    payload = decode_access_token(token)

    assert payload["sub"] == "123"
    assert "iat" in payload
    assert "exp" in payload


def test_token_contains_correct_custom_expiration():
    token = create_access_token(
        subject="user-10",
        expires_delta=timedelta(minutes=60),
    )

    payload = decode_access_token(token)

    assert payload["sub"] == "user-10"
    assert payload["exp"] - payload["iat"] == 3600


def test_token_contains_default_expiration():
    token = create_access_token(subject=10)

    payload = decode_access_token(token)

    assert payload["exp"] > payload["iat"]


def test_rejects_expired_token():
    token = create_access_token(
        subject=10,
        expires_delta=timedelta(seconds=-1),
    )

    with pytest.raises(jwt.ExpiredSignatureError):
        decode_access_token(token)


def test_rejects_malformed_token():
    with pytest.raises(jwt.InvalidTokenError):
        decode_access_token("not-a-valid-token")


def test_rejects_invalid_signature():
    token = create_access_token(subject=10)
    payload_part = token.rsplit(".", 1)[0]

    tampered_token = payload_part + ".invalidsignature"

    with pytest.raises(jwt.InvalidTokenError):
        decode_access_token(tampered_token)


def test_hash_password_and_verify_correct_password():
    password = "ParkEasy@2026"

    hashed = hash_password(password)

    assert hashed != password
    assert verify_password(password, hashed)


def test_verify_password_rejects_wrong_password():
    hashed = hash_password("CorrectPassword@2026")

    assert not verify_password(
        "WrongPassword@2026",
        hashed,
    )
