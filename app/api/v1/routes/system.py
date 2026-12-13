"""System endpoints: health, readiness, provider catalogue and session deletion."""

from __future__ import annotations

from contextlib import suppress

from fastapi import APIRouter, status

from app.api.v1.deps import ContainerDep, CurrentUser, GraphsDep, SettingsDep, ensure_owned_session
from app.db.session import RepositoriesDep
from app.exceptions import SessionNotFoundError
from app.schemas.v1 import (
    HealthResponse,
    ProviderHealthOut,
    ReadinessResponse,
    SessionDeleteResponse,
)

router = APIRouter(tags=["system"])


@router.get("/health", response_model=HealthResponse, summary="Liveness and provider health.")
async def health(container: ContainerDep, settings: SettingsDep) -> HealthResponse:
    db_ok, db_detail = await container.database.health()
    snapshot = await container.llm.health()
    providers_raw = snapshot.get("providers") or {}
    providers: dict[str, ProviderHealthOut | None] = {}
    for name, payload in providers_raw.items():
        providers[name] = ProviderHealthOut(**payload) if payload else None

    local_ok = bool(providers_raw.get("local", {}).get("available")) if providers_raw.get("local") else False
    healthy = db_ok and (local_ok or snapshot.get("available"))
    return HealthResponse(
        status="ok" if healthy else "degraded",
        version=settings.app_version,
        environment=settings.environment.value,
        database="ok" if db_ok else "error",
        providers=providers,
        detail=db_detail or snapshot.get("detail"),
    )


@router.get("/ready", response_model=ReadinessResponse, summary="Readiness for serving traffic.")
async def ready(container: ContainerDep, settings: SettingsDep) -> ReadinessResponse:
    db_ok, _ = await container.database.health()
    snapshot = await container.llm.health()
    local_ok = bool((snapshot.get("providers") or {}).get("local", {}).get("available"))
    cloud = (snapshot.get("providers") or {}).get("cloud")
    cloud_state = "configured" if cloud and cloud.get("available") else ("disabled" if cloud is None else "unavailable")
    return ReadinessResponse(
        ready=db_ok and local_ok,
        database=db_ok,
        local_model=local_ok,
        cloud_provider=cloud_state or settings.adaption_model,
    )


@router.get("/providers", summary="Report provider configuration and availability.")
async def providers(container: ContainerDep, settings: SettingsDep):
    snapshot = await container.llm.health()
    return {
        "routing": "hybrid",
        "local": snapshot.get("providers", {}).get("local"),
        "cloud": snapshot.get("providers", {}).get("cloud"),
        "cloud_preferred_tasks": sorted(settings.cloud_routing_tasks),
        "consent_default": settings.cloud_consent_default,
        "redaction_enabled": settings.cloud_redaction_enabled,
        "ollama_model": settings.ollama_model,
        "adaption_model": settings.adaption_model,
        "adaption_configured": settings.adaption_configured,
    }


@router.delete(
    "/sessions/{session_id}",
    response_model=SessionDeleteResponse,
    status_code=status.HTTP_200_OK,
    summary="Delete one session and all of its persisted artefacts.",
)
async def delete_session(
    session_id: str,
    user: CurrentUser,
    repos: RepositoriesDep,
    graphs: GraphsDep,
) -> SessionDeleteResponse:
    await ensure_owned_session(repos.sessions, user=user, session_id=session_id)
    # Removes LangGraph memory artefacts and checkpoint threads too.
    with suppress(SessionNotFoundError):
        await graphs.delete_session(session_id)
    await repos.sessions.purge(user.id, session_id)
    return SessionDeleteResponse(session_id=session_id, deleted=True)


__all__ = ["router"]
