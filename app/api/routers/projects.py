"""Project audit route."""

from __future__ import annotations

import time
from typing import Annotated

from fastapi import APIRouter, Depends

from app.api.dependencies import get_container, get_graphs, get_request_id, resolve_session_id
from app.api.responses import response_meta
from app.container import Container
from app.exceptions import AgentExecutionError
from app.graph.runtime import GraphRuntime
from app.models.project import PortfolioEvaluation
from app.models.requests import ProjectAuditRequest, ProjectAuditResponse

router = APIRouter(tags=["portfolio"])


@router.post(
    "/project_audit",
    response_model=ProjectAuditResponse,
    summary="Audit GitHub repositories and score the portfolio",
)
async def project_audit(
    payload: ProjectAuditRequest,
    container: Annotated[Container, Depends(get_container)],
    graphs: Annotated[GraphRuntime, Depends(get_graphs)],
    request_id: Annotated[str, Depends(get_request_id)],
) -> ProjectAuditResponse:
    session_id = resolve_session_id(payload.session_id)
    started = time.perf_counter()
    state = await graphs.audit_projects(
        session_id=session_id,
        repositories=payload.repositories,
        target_role=payload.target_role,
    )
    portfolio_payload = state.get("portfolio")
    if not portfolio_payload:
        raise AgentExecutionError("The portfolio evaluation was not produced.")
    portfolio = PortfolioEvaluation.model_validate(portfolio_payload)
    return ProjectAuditResponse(
        session_id=session_id,
        portfolio=portfolio,
        meta=response_meta(
            request_id=request_id,
            session_id=session_id,
            started=started,
            model=portfolio.model,
            warnings=state.get("warnings"),
        ),
    )


__all__ = ["router"]
