"""Company research and project audit workflows."""

from __future__ import annotations

from fastapi import APIRouter, status

from app.api.responses import response_meta
from app.api.v1.deps import (
    CurrentUser,
    GraphsDep,
    RequestIdDep,
    SettingsDep,
    apply_cloud_consent,
    resolve_session,
)
from app.db.session import RepositoriesDep
from app.exceptions import ValidationFailure
from app.models.company import CompanyAnalysis
from app.models.project import PortfolioEvaluation
from app.schemas.v1 import (
    CompanyMatchRequest,
    CompanyMatchResponse,
    ProjectAuditRequest,
    ProjectAuditResponse,
)

router = APIRouter(tags=["research"])


@router.post(
    "/company_match",
    response_model=CompanyMatchResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Research a company and compare it with the candidate's career twin.",
)
async def company_match(
    payload: CompanyMatchRequest,
    user: CurrentUser,
    repos: RepositoriesDep,
    graphs: GraphsDep,
    request_id: RequestIdDep,
    settings: SettingsDep,
) -> CompanyMatchResponse:
    apply_cloud_consent(payload.allow_cloud, settings)
    session = await resolve_session(repos, user, payload.session_id)
    await repos.session.commit()

    state = await graphs.analyze_company(
        session_id=session,
        company=payload.company,
        role=payload.role,
        industry=payload.industry,
        job_description=payload.job_description,
    )
    if not state.get("analysis"):
        raise ValidationFailure("The company analysis could not be generated.")
    analysis = CompanyAnalysis.model_validate(state["analysis"])

    await repos.research.add_company(
        user_id=user.id,
        session_id=session,
        company=payload.company,
        role=payload.role,
        payload=analysis.model_dump(mode="json"),
        sources=list(analysis.sources),
    )

    return CompanyMatchResponse(
        session_id=session,
        analysis=analysis,
        meta=response_meta(
            request_id=request_id,
            session_id=session,
            model=state.get("model"),
            warnings=list(state.get("warnings") or []),
        ),
    )


@router.post(
    "/project_audit",
    response_model=ProjectAuditResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Audit GitHub repositories and score the portfolio.",
)
async def project_audit(
    payload: ProjectAuditRequest,
    user: CurrentUser,
    repos: RepositoriesDep,
    graphs: GraphsDep,
    request_id: RequestIdDep,
    settings: SettingsDep,
) -> ProjectAuditResponse:
    apply_cloud_consent(payload.allow_cloud, settings)
    session = await resolve_session(repos, user, payload.session_id)
    await repos.session.commit()

    state = await graphs.audit_projects(
        session_id=session,
        repositories=payload.repositories,
        target_role=payload.target_role,
    )
    if not state.get("portfolio"):
        raise ValidationFailure("No repository could be audited.", details={"warnings": state.get("warnings")})
    portfolio = PortfolioEvaluation.model_validate(state["portfolio"])

    if portfolio.projects:
        await repos.research.add_projects(
            [
                {
                    "user_id": user.id,
                    "session_id": session,
                    "repository": project.repo_url or project.repo_name,
                    "payload": project.model_dump(mode="json"),
                }
                for project in portfolio.projects
            ]
        )

    return ProjectAuditResponse(
        session_id=session,
        portfolio=portfolio,
        meta=response_meta(
            request_id=request_id,
            session_id=session,
            model=portfolio.model,
            warnings=list(state.get("warnings") or []),
        ),
    )


__all__ = ["router"]
