"""Password hashing and JWT token helpers.

We use ``bcrypt`` directly rather than ``passlib``: passlib is unmaintained and
incompatible with bcrypt 5.x. Tokens are short-lived HS256 JWTs carrying only a
subject (user id) and token type — never personal data.
"""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import Any

import bcrypt
import jwt

from app.config import Settings
from app.exceptions import AuthenticationError

_BCRYPT_MAX_BYTES = 72


def hash_password(password: str) -> str:
    encoded = password.encode("utf-8")[:_BCRYPT_MAX_BYTES]
    return bcrypt.hashpw(encoded, bcrypt.gensalt()).decode("utf-8")


def verify_password(password: str, hashed_password: str) -> bool:
    try:
        encoded = password.encode("utf-8")[:_BCRYPT_MAX_BYTES]
        return bcrypt.checkpw(encoded, hashed_password.encode("utf-8"))
    except (ValueError, TypeError):
        return False


def create_access_token(
    subject: str,
    *,
    settings: Settings,
    expires_minutes: int | None = None,
    token_type: str = "access",
) -> str:
    now = datetime.now(UTC)
    expires = now + timedelta(minutes=expires_minutes or settings.access_token_expire_minutes)
    payload: dict[str, Any] = {
        "sub": subject,
        "type": token_type,
        "iat": int(now.timestamp()),
        "exp": int(expires.timestamp()),
    }
    return jwt.encode(payload, settings.jwt_secret_key, algorithm=settings.jwt_algorithm)


def decode_access_token(token: str, *, settings: Settings) -> str:
    """Return the subject for a valid access token, or raise AuthenticationError."""
    try:
        payload = jwt.decode(token, settings.jwt_secret_key, algorithms=[settings.jwt_algorithm])
    except jwt.ExpiredSignatureError as exc:
        raise AuthenticationError("The access token has expired.") from exc
    except jwt.PyJWTError as exc:
        raise AuthenticationError("The access token is invalid.") from exc

    if payload.get("type") != "access":
        raise AuthenticationError("The token is not an access token.")
    subject = payload.get("sub")
    if not subject:
        raise AuthenticationError("The access token has no subject.")
    return str(subject)


__all__ = ["create_access_token", "decode_access_token", "hash_password", "verify_password"]
