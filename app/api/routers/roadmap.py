"""Roadmap generation route."""

from __future__ import annotations

import time
from typing import Annotated

from fastapi import APIRouter, Depends

from app.api.dependencies import get_container, get_graphs, get_request_id
from app.api.responses import response_meta
from app.container import Container
from app.exceptions import AgentExecutionError
from app.graph.runtime import GraphRuntime
from app.models.requests import GenerateRoadmapRequest, GenerateRoadmapResponse
from app.models.roadmap import Roadmap

router = APIRouter(tags=["roadmap"])


@router.post(
    "/generate_roadmap",
    response_model=GenerateRoadmapResponse,
    summary="Generate a validated, time-boxed learning roadmap",
)
async def generate_roadmap(
    payload: GenerateRoadmapRequest,
    container: Annotated[Container, Depends(get_container)],
    graphs: Annotated[GraphRuntime, Depends(get_graphs)],
    request_id: Annotated[str, Depends(get_request_id)],
) -> GenerateRoadmapResponse:
    started = time.perf_counter()
    state = await graphs.generate_roadmap(
        session_id=payload.session_id,
        target_role=payload.target_role,
        horizon_weeks=payload.horizon_weeks,
        hours_per_week=payload.hours_per_week,
        focus_areas=payload.focus_areas,
    )
    roadmap_payload = state.get("roadmap")
    if not roadmap_payload:
        raise AgentExecutionError("The roadmap was not produced.")
    roadmap = Roadmap.model_validate(roadmap_payload)
    return GenerateRoadmapResponse(
        session_id=payload.session_id,
        roadmap=roadmap,
        meta=response_meta(
            request_id=request_id,
            session_id=payload.session_id,
            started=started,
            model=state.get("model") or roadmap.model,
            warnings=state.get("warnings"),
        ),
    )


__all__ = ["router"]
