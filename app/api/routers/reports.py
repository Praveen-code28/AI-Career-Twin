"""Final report route."""

from __future__ import annotations

import time
from typing import Annotated

from fastapi import APIRouter, Depends

from app.api.dependencies import get_container, get_graphs, get_request_id
from app.api.responses import response_meta
from app.container import Container
from app.exceptions import AgentExecutionError
from app.graph.runtime import GraphRuntime
from app.models.report import FinalReport
from app.models.requests import GenerateReportRequest, GenerateReportResponse

router = APIRouter(tags=["report"])


@router.post(
    "/generate_report",
    response_model=GenerateReportResponse,
    summary="Aggregate completed stages into an executive readiness report",
)
async def generate_report(
    payload: GenerateReportRequest,
    container: Annotated[Container, Depends(get_container)],
    graphs: Annotated[GraphRuntime, Depends(get_graphs)],
    request_id: Annotated[str, Depends(get_request_id)],
) -> GenerateReportResponse:
    started = time.perf_counter()
    state = await graphs.generate_report(session_id=payload.session_id)
    report_payload = state.get("report")
    if not report_payload:
        raise AgentExecutionError("The report was not produced.")
    report = FinalReport.model_validate(report_payload)
    return GenerateReportResponse(
        session_id=payload.session_id,
        report=report,
        meta=response_meta(
            request_id=request_id,
            session_id=payload.session_id,
            started=started,
            model=state.get("model") or report.model,
            warnings=state.get("warnings"),
        ),
    )


__all__ = ["router"]
