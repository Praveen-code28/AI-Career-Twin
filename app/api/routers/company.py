"""Company intelligence route."""

from __future__ import annotations

import time
from typing import Annotated

from fastapi import APIRouter, Depends

from app.api.dependencies import get_container, get_graphs, get_request_id, resolve_session_id
from app.api.responses import response_meta
from app.container import Container
from app.exceptions import AgentExecutionError
from app.graph.runtime import GraphRuntime
from app.models.company import CompanyAnalysis
from app.models.requests import CompanyAnalysisRequest, CompanyAnalysisResponse

router = APIRouter(tags=["company"])


@router.post(
    "/company_analysis",
    response_model=CompanyAnalysisResponse,
    summary="Analyse a company, its interview loop and candidate fit",
)
async def company_analysis(
    payload: CompanyAnalysisRequest,
    container: Annotated[Container, Depends(get_container)],
    graphs: Annotated[GraphRuntime, Depends(get_graphs)],
    request_id: Annotated[str, Depends(get_request_id)],
) -> CompanyAnalysisResponse:
    session_id = resolve_session_id(payload.session_id)
    started = time.perf_counter()
    state = await graphs.analyze_company(
        session_id=session_id,
        company=payload.company,
        role=payload.role,
        industry=payload.industry,
        job_description=payload.job_description,
    )
    analysis_payload = state.get("analysis")
    if not analysis_payload:
        raise AgentExecutionError("The company analysis was not produced.")
    analysis = CompanyAnalysis.model_validate(analysis_payload)
    return CompanyAnalysisResponse(
        session_id=session_id,
        analysis=analysis,
        meta=response_meta(
            request_id=request_id,
            session_id=session_id,
            started=started,
            model=state.get("model") or analysis.model,
            warnings=state.get("warnings"),
        ),
    )


__all__ = ["router"]
