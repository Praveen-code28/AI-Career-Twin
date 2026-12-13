"""Health and capability-discovery routes."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends

from app.api.dependencies import get_container
from app.container import Container
from app.models.common import ModelStatus
from app.models.requests import (
    AgentCatalogResponse,
    ComponentHealth,
    HealthResponse,
)

router = APIRouter(tags=["system"])


@router.get("/", include_in_schema=False)
async def root() -> dict[str, object]:
    return {
        "name": "CareerTwin AI",
        "version": "1.0.0",
        "docs": "/docs",
        "health": "/health",
        "agents": "/agents",
    }


@router.get("/health", response_model=HealthResponse, summary="Provider and storage health")
async def health(container: Annotated[Container, Depends(get_container)]) -> HealthResponse:
    report = await container.health()
    # Provider snapshots may already carry ``base_url``; merge instead of
    # passing it twice so ``ModelStatus`` stays valid for both real and fake
    # model clients.
    model = ModelStatus(
        **{"base_url": container.settings.ollama_base_url, **report.model},
    )
    return HealthResponse(
        status=report.status,
        version=container.settings.app_version,
        environment=container.settings.environment.value,
        uptime_seconds=container.uptime_seconds,
        model=model,
        components=[ComponentHealth(**component) for component in report.components],
    )


@router.get(
    "/agents",
    response_model=AgentCatalogResponse,
    summary="List registered agents and tools",
)
async def agents(
    container: Annotated[Container, Depends(get_container)],
) -> AgentCatalogResponse:
    registry = container.agents
    tools = container.tool_registry
    return AgentCatalogResponse(
        agents=registry.infos() if registry else [],
        tools=tools.specs() if tools else [],
    )


__all__ = ["router"]
