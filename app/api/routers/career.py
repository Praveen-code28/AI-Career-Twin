"""Career twin route."""

from __future__ import annotations

import time
from typing import Annotated

from fastapi import APIRouter, Depends

from app.api.dependencies import get_container, get_graphs, get_request_id, resolve_session_id
from app.api.responses import response_meta
from app.container import Container
from app.exceptions import AgentExecutionError
from app.graph.runtime import GraphRuntime
from app.models.career import CareerTwin, FutureTrends
from app.models.requests import CreateCareerTwinRequest, CreateCareerTwinResponse

router = APIRouter(tags=["career"])


@router.post(
    "/create_career_twin",
    response_model=CreateCareerTwinResponse,
    summary="Simulate the candidate against a target role",
)
async def create_career_twin(
    payload: CreateCareerTwinRequest,
    container: Annotated[Container, Depends(get_container)],
    graphs: Annotated[GraphRuntime, Depends(get_graphs)],
    request_id: Annotated[str, Depends(get_request_id)],
) -> CreateCareerTwinResponse:
    session_id = resolve_session_id(payload.session_id)
    started = time.perf_counter()
    state = await graphs.create_career_twin(
        session_id=session_id,
        target_role=payload.target_role,
        resume_id=payload.resume_id,
        industry=payload.industry,
        job_description=payload.job_description,
        include_trends=payload.include_trends,
    )
    twin_payload = state.get("career_twin")
    if not twin_payload:
        raise AgentExecutionError("The career twin was not produced.")
    twin = CareerTwin.model_validate(twin_payload)
    trends = FutureTrends.model_validate(state["trends"]) if state.get("trends") else None
    return CreateCareerTwinResponse(
        session_id=session_id,
        career_twin=twin,
        future_trends=trends,
        meta=response_meta(
            request_id=request_id,
            session_id=session_id,
            started=started,
            model=state.get("model") or twin.model,
            warnings=state.get("warnings"),
        ),
    )


__all__ = ["router"]
