from datetime import datetime, timedelta, timezone

import jwt
import pytest

from app.config import DEFAULT_SECRET_KEY, Settings, get_settings
from app.security import (
    InvalidTokenError,
    PasswordTooLongError,
    create_access_token,
    decode_access_token,
    hash_password,
    verify_password,
)

OTHER_KEY = "x" * 40


def test_hash_differs_from_plain_password():
    hashed = hash_password("Password1")
    assert hashed != "Password1"
    assert hashed.startswith("$2b$")


def test_same_password_gives_different_hashes():
    assert hash_password("Password1") != hash_password("Password1")


def test_verify_accepts_correct_password():
    assert verify_password("Password1", hash_password("Password1")) is True


def test_verify_rejects_wrong_password():
    assert verify_password("Wrong123", hash_password("Password1")) is False


def test_verify_returns_false_for_malformed_hash():
    assert verify_password("Password1", "not-a-hash") is False


def test_too_long_password_is_refused_not_truncated():
    with pytest.raises(PasswordTooLongError):
        hash_password("a" * 73)
    with pytest.raises(PasswordTooLongError):
        hash_password("é" * 37)  # 74 bytes
    assert verify_password("a" * 73, hash_password("a" * 72)) is False


def test_token_round_trip():
    assert decode_access_token(create_access_token(5)) == 5


def test_expired_token_is_rejected():
    with pytest.raises(InvalidTokenError):
        decode_access_token(create_access_token(5, expires_minutes=-1))


def test_token_signed_with_other_key_is_rejected():
    now = datetime.now(timezone.utc)
    forged = jwt.encode(
        {"sub": "5", "iat": now, "exp": now + timedelta(hours=1)}, OTHER_KEY, algorithm="HS256"
    )
    with pytest.raises(InvalidTokenError):
        decode_access_token(forged)


def test_garbage_and_tampered_tokens_are_rejected():
    token = create_access_token(5)
    tampered = token[:-1] + ("A" if token[-1] != "A" else "B")
    for bad in ["abc", "", "a.b.c", tampered]:
        with pytest.raises(InvalidTokenError):
            decode_access_token(bad)


def test_missing_or_malformed_claims_are_rejected():
    key = get_settings().secret_key
    now = datetime.now(timezone.utc)
    no_exp = jwt.encode({"sub": "1"}, key, algorithm="HS256")
    non_numeric = jwt.encode(
        {"sub": "abc", "iat": now, "exp": now + timedelta(hours=1)}, key, algorithm="HS256"
    )
    for bad in [no_exp, non_numeric]:
        with pytest.raises(InvalidTokenError):
            decode_access_token(bad)


def test_token_contains_expected_claims():
    token = create_access_token(7)
    payload = jwt.decode(token, get_settings().secret_key, algorithms=["HS256"])
    assert payload["sub"] == "7"  # a string
    assert payload["exp"] > payload["iat"]


def test_production_refuses_default_or_short_secret():
    with pytest.raises(ValueError):
        Settings(_env_file=None, environment="production", secret_key=DEFAULT_SECRET_KEY)
    with pytest.raises(ValueError):
        Settings(_env_file=None, environment="production", secret_key="short")
    ok = Settings(_env_file=None, environment="production", secret_key=OTHER_KEY)
    assert ok.environment == "production"