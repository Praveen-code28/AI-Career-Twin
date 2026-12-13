"""Request-scoped dependencies."""

from __future__ import annotations

import uuid
from typing import Annotated

from fastapi import Depends, Request

from app.container import Container
from app.exceptions import ConfigurationError
from app.graph.runtime import GraphRuntime


def get_container(request: Request) -> Container:
    container: Container | None = getattr(request.app.state, "container", None)
    if container is None or not container.is_started:
        raise ConfigurationError("The service is still starting. Retry in a moment.")
    return container


def get_graphs(container: Annotated[Container, Depends(get_container)]) -> GraphRuntime:
    return container.graphs_ready


def get_request_id(request: Request) -> str:
    value = getattr(request.state, "request_id", None)
    if isinstance(value, str) and value:
        return value
    return f"req_{uuid.uuid4().hex[:12]}"


def resolve_session_id(value: str | None) -> str:
    """Reuse a supplied session id or mint a new one."""
    cleaned = (value or "").strip()
    return cleaned or f"ses_{uuid.uuid4().hex[:12]}"


__all__ = [
    "get_container",
    "get_graphs",
    "get_request_id",
    "resolve_session_id",
]
