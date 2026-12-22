"""Request-scoped dependencies for the versioned API."""

from __future__ import annotations

import uuid
from typing import Annotated

from fastapi import Depends, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.api.dependencies import get_container, get_graphs, get_request_id
from app.config import Settings, get_settings
from app.container import Container
from app.core.security import decode_access_token
from app.db.entities import User
from app.db.repositories import RepositoryBundle, SessionRepository
from app.db.session import RepositoriesDep
from app.exceptions import AuthenticationError, AuthorizationError
from app.graph.runtime import GraphRuntime
from app.providers.router import set_cloud_consent

ContainerDep = Annotated[Container, Depends(get_container)]
GraphsDep = Annotated[GraphRuntime, Depends(get_graphs)]
RequestIdDep = Annotated[str, Depends(get_request_id)]

_bearer = HTTPBearer(auto_error=False, description="JWT access token from /api/v1/auth/login.")


def get_app_settings(request: Request) -> Settings:
    """Return the settings the application was built with.

    Falling back to the process singleton keeps standalone usage (scripts,
    older tests) working while letting ``create_app(settings)`` inject config.
    """
    value = getattr(request.app.state, "settings", None)
    return value if isinstance(value, Settings) else get_settings()


SettingsDep = Annotated[Settings, Depends(get_app_settings)]


async def get_current_user(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(_bearer)],
    repos: RepositoriesDep,
    settings: SettingsDep,
) -> User:
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise AuthenticationError("A bearer access token is required.")
    user_id = decode_access_token(credentials.credentials, settings=settings)
    user = await repos.users.get(user_id)
    if user is None or not user.is_active:
        raise AuthenticationError("The account is missing or inactive.")
    return user


CurrentUser = Annotated[User, Depends(get_current_user)]


def apply_cloud_consent(allow_cloud: bool | None, settings: Settings) -> None:
    """Set the per-request cloud consent flag from the payload or server default."""
    value = settings.cloud_consent_default if allow_cloud is None else allow_cloud
    set_cloud_consent(value)


async def resolve_session(repos: RepositoryBundle, user: User, requested: str | None) -> str:
    """Return a session id owned by the user, creating it if necessary."""
    session_id = (requested or "").strip()
    if session_id:
        if await repos.sessions.get(user.id, session_id) is None:
            raise AuthorizationError("This session does not belong to you.")
        return session_id

    session_id = f"ses_{uuid.uuid4().hex}"
    await repos.sessions.ensure(user_id=user.id, session_id=session_id)
    return session_id


async def ensure_owned_session(sessions: SessionRepository, *, user: User, session_id: str) -> None:
    record = await sessions.get(user.id, session_id)
    if record is None:
        raise AuthorizationError("This session does not belong to you.")


__all__ = [
    "ContainerDep",
    "CurrentUser",
    "GraphsDep",
    "RequestIdDep",
    "SettingsDep",
    "apply_cloud_consent",
    "ensure_owned_session",
    "get_app_settings",
    "get_current_user",
    "resolve_session",
]
