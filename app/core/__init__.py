"""Cross-cutting core concerns.

The canonical implementations live in :mod:`app.config`, :mod:`app.logging` and
:mod:`app.exceptions`; these aliases give the ``app.core`` package a stable
surface without duplicating code.
"""

from app.config import Environment, Settings, get_settings, reset_settings_cache
from app.core.security import (
    create_access_token,
    decode_access_token,
    hash_password,
    verify_password,
)
from app.exceptions import (
    AuthenticationError,
    AuthorizationError,
    CareerTwinError,
)

__all__ = [
    "AuthenticationError",
    "AuthorizationError",
    "CareerTwinError",
    "Environment",
    "Settings",
    "create_access_token",
    "decode_access_token",
    "get_settings",
    "hash_password",
    "reset_settings_cache",
    "verify_password",
]
