"""Career planning: roadmaps and comprehensive reports."""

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
from app.exceptions import ArtifactNotFoundError, ValidationFailure
from app.models.report import FinalReport
from app.models.roadmap import Roadmap
from app.schemas.v1 import (
    GenerateReportRequest,
    GenerateReportResponse,
    GenerateRoadmapRequest,
    GenerateRoadmapResponse,
    ReportResponse,
    RoadmapResponse,
)

router = APIRouter(tags=["planning"])


@router.post(
    "/generate_roadmap",
    response_model=GenerateRoadmapResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Generate a time-boxed, prerequisite-aware learning roadmap.",
)
async def generate_roadmap(
    payload: GenerateRoadmapRequest,
    user: CurrentUser,
    repos: RepositoriesDep,
    graphs: GraphsDep,
    request_id: RequestIdDep,
    settings: SettingsDep,
) -> GenerateRoadmapResponse:
    apply_cloud_consent(payload.allow_cloud, settings)
    session = await resolve_session(repos, user, payload.session_id)
    await repos.session.commit()

    state = await graphs.generate_roadmap(
        session_id=session,
        target_role=payload.target_role,
        horizon_weeks=payload.horizon_weeks,
        hours_per_week=payload.hours_per_week,
        focus_areas=payload.focus_areas,
    )
    if not state.get("roadmap"):
        raise ValidationFailure("The roadmap could not be generated.")
    roadmap = Roadmap.model_validate(state["roadmap"])
    await repos.roadmaps.add(
        user_id=user.id,
        session_id=session,
        payload=roadmap.model_dump(mode="json"),
        target_role=payload.target_role,
        horizon_weeks=payload.horizon_weeks,
    )

    return GenerateRoadmapResponse(
        session_id=session,
        roadmap=roadmap,
        meta=response_meta(
            request_id=request_id,
            session_id=session,
            model=state.get("model"),
            warnings=list(state.get("warnings") or []),
        ),
    )


@router.post(
    "/generate_report",
    response_model=GenerateReportResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Aggregate completed stages into an executive readiness report.",
)
async def generate_report(
    payload: GenerateReportRequest,
    user: CurrentUser,
    repos: RepositoriesDep,
    graphs: GraphsDep,
    request_id: RequestIdDep,
    settings: SettingsDep,
) -> GenerateReportResponse:
    apply_cloud_consent(payload.allow_cloud, settings)
    session = await resolve_session(repos, user, payload.session_id)
    await repos.session.commit()

    state = await graphs.generate_report(session_id=session)
    if not state.get("report"):
        raise ValidationFailure("The report could not be generated.")
    report = FinalReport.model_validate(state["report"])
    await repos.reports.add(
        user_id=user.id,
        session_id=session,
        payload=report.model_dump(mode="json"),
    )

    return GenerateReportResponse(
        session_id=session,
        report=report,
        meta=response_meta(
            request_id=request_id,
            session_id=session,
            model=state.get("model"),
            warnings=list(state.get("warnings") or []),
        ),
    )


@router.get("/roadmaps", response_model=RoadmapResponse, summary="Fetch the latest roadmap.")
async def get_roadmap(user: CurrentUser, repos: RepositoriesDep, session_id: str | None = None) -> RoadmapResponse:
    record = await repos.roadmaps.latest(user.id, session_id)
    if record is None:
        raise ArtifactNotFoundError("No roadmap has been generated yet.")
    return RoadmapResponse(
        session_id=record.session_id,
        roadmap=Roadmap.model_validate(record.payload),
        created_at=record.created_at,
    )


@router.get("/reports", response_model=ReportResponse, summary="Fetch the latest report.")
async def get_report(user: CurrentUser, repos: RepositoriesDep, session_id: str | None = None) -> ReportResponse:
    record = await repos.reports.latest(user.id, session_id)
    if record is None:
        raise ArtifactNotFoundError("No report has been generated yet.")
    return ReportResponse(
        session_id=record.session_id,
        report=FinalReport.model_validate(record.payload),
        created_at=record.created_at,
    )


__all__ = ["router"]
