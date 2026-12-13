"""Career twin and future-skills workflows."""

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
from app.models.career import CareerTwin, FutureTrends
from app.schemas.v1 import (
    CareerTwinResponse,
    FutureSkillsRequest,
    FutureSkillsResponse,
    GenerateTwinRequest,
    GenerateTwinResponse,
)

router = APIRouter(tags=["career"])


async def _persist_twin(repos: RepositoriesDep, user_id: str, session: str, twin: CareerTwin) -> None:
    await repos.twins.upsert(
        user_id=user_id,
        session_id=session,
        target_role=twin.target_role,
        payload=twin.model_dump(mode="json"),
    )
    if twin.gaps:
        await repos.twins.replace_skills(
            user_id,
            [
                {
                    "session_id": session,
                    "skill": gap.skill,
                    "priority": str(gap.priority),
                    "payload": gap.model_dump(mode="json"),
                }
                for gap in twin.gaps
            ],
        )


@router.post(
    "/generate_twin",
    response_model=GenerateTwinResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create or update the candidate's career twin for a target role.",
)
async def generate_twin(
    payload: GenerateTwinRequest,
    user: CurrentUser,
    repos: RepositoriesDep,
    graphs: GraphsDep,
    request_id: RequestIdDep,
    settings: SettingsDep,
) -> GenerateTwinResponse:
    apply_cloud_consent(payload.allow_cloud, settings)
    session = await resolve_session(repos, user, payload.session_id)
    await repos.session.commit()

    state = await graphs.create_career_twin(
        session_id=session,
        target_role=payload.target_role,
        resume_id=payload.resume_id,
        industry=payload.industry,
        job_description=payload.job_description,
        include_trends=payload.include_trends,
    )
    if not state.get("career_twin"):
        raise ValidationFailure("The career twin could not be generated.")
    twin = CareerTwin.model_validate(state["career_twin"])
    trends = FutureTrends.model_validate(state["trends"]) if state.get("trends") else None
    await _persist_twin(repos, user.id, session, twin)

    return GenerateTwinResponse(
        session_id=session,
        career_twin=twin,
        future_trends=trends,
        meta=response_meta(
            request_id=request_id,
            session_id=session,
            model=state.get("model"),
            warnings=list(state.get("warnings") or []),
        ),
    )


@router.post(
    "/future_skills",
    response_model=FutureSkillsResponse,
    summary="Identify emerging skills and gaps for a target role.",
)
async def future_skills(
    payload: FutureSkillsRequest,
    user: CurrentUser,
    repos: RepositoriesDep,
    graphs: GraphsDep,
    request_id: RequestIdDep,
    settings: SettingsDep,
) -> FutureSkillsResponse:
    apply_cloud_consent(payload.allow_cloud, settings)
    session = await resolve_session(repos, user, payload.session_id)
    await repos.session.commit()
    state = await graphs.create_career_twin(
        session_id=session,
        target_role=payload.target_role,
        include_trends=True,
    )
    if not state.get("trends"):
        raise ValidationFailure("Future-skill analysis could not be generated.")
    trends = FutureTrends.model_validate(state["trends"])
    if state.get("career_twin"):
        await _persist_twin(repos, user.id, session, CareerTwin.model_validate(state["career_twin"]))

    return FutureSkillsResponse(
        session_id=session,
        trends=trends,
        meta=response_meta(
            request_id=request_id,
            session_id=session,
            model=state.get("model"),
            warnings=list(state.get("warnings") or []),
        ),
    )


@router.get(
    "/career_twin",
    response_model=CareerTwinResponse,
    summary="Fetch the latest persisted career twin for a session.",
)
async def get_career_twin(
    user: CurrentUser,
    repos: RepositoriesDep,
    session_id: str,
) -> CareerTwinResponse:
    record = await repos.twins.latest(user.id, session_id)
    if record is None:
        raise ArtifactNotFoundError(
            "No career twin exists for this session yet.",
            details={"session_id": session_id},
        )
    return CareerTwinResponse(
        session_id=session_id,
        career_twin=CareerTwin.model_validate(record.payload),
        updated_at=record.updated_at,
    )


__all__ = ["router"]
