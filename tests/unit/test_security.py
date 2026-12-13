"""Password hashing and JWT token behaviour."""

from __future__ import annotations

import pytest
from app.config import Environment, Settings
from app.core.security import (
    create_access_token,
    decode_access_token,
    hash_password,
    verify_password,
)
from app.exceptions import AuthenticationError


@pytest.fixture
def security_settings(tmp_path) -> Settings:
    return Settings(
        environment=Environment.TESTING,
        data_dir=tmp_path,
        jwt_secret_key="unit-test-secret-key-with-enough-entropy",
        access_token_expire_minutes=30,
    )


def test_password_hash_roundtrip() -> None:
    hashed = hash_password("correct horse battery staple")
    assert hashed.startswith("$2")
    assert hashed != "correct horse battery staple"
    assert verify_password("correct horse battery staple", hashed) is True
    assert verify_password("wrong password", hashed) is False


def test_verify_password_rejects_malformed_hash() -> None:
    assert verify_password("anything", "not-a-bcrypt-hash") is False


def test_password_longer_than_bcrypt_limit_is_truncated_consistently() -> None:
    long_password = "a" * 200
    hashed = hash_password(long_password)
    assert verify_password(long_password, hashed) is True


def test_access_token_roundtrip(security_settings: Settings) -> None:
    token = create_access_token("user-123", settings=security_settings)
    assert decode_access_token(token, settings=security_settings) == "user-123"


def test_expired_token_is_rejected(security_settings: Settings) -> None:
    token = create_access_token("user-123", settings=security_settings, expires_minutes=-1)
    with pytest.raises(AuthenticationError):
        decode_access_token(token, settings=security_settings)


def test_non_access_token_is_rejected(security_settings: Settings) -> None:
    token = create_access_token("user-123", settings=security_settings, token_type="refresh")
    with pytest.raises(AuthenticationError):
        decode_access_token(token, settings=security_settings)


def test_tampered_token_is_rejected(security_settings: Settings) -> None:
    token = create_access_token("user-123", settings=security_settings)
    with pytest.raises(AuthenticationError):
        decode_access_token(token + "x", settings=security_settings)


def test_token_signed_with_other_secret_is_rejected(security_settings: Settings, tmp_path) -> None:
    other = Settings(
        environment=Environment.TESTING,
        data_dir=tmp_path,
        jwt_secret_key="another-secret-key-with-enough-entropy",
    )
    token = create_access_token("user-123", settings=other)
    with pytest.raises(AuthenticationError):
        decode_access_token(token, settings=security_settings)
