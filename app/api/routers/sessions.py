"""Session inspection, deletion and interview transcript routes."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends

from app.api.dependencies import get_container, get_graphs, get_request_id
from app.api.responses import response_meta
from app.api.v1.deps import CurrentUser, ensure_owned_session
from app.constants import STAGE_LABELS
from app.container import Container
from app.db.session import RepositoriesDep
from app.graph.runtime import GraphRuntime
from app.models.requests import (
    ArtifactCount,
    ArtifactSummary,
    DeleteSessionResponse,
    InterviewTranscriptResponse,
    SessionStateResponse,
)

router = APIRouter(tags=["session"])


@router.get(
    "/sessions/{session_id}",
    response_model=SessionStateResponse,
    summary="Inspect a session: artefacts, completed stages and active interview",
)
async def get_session(
    session_id: str,
    container: Annotated[Container, Depends(get_container)],
    graphs: Annotated[GraphRuntime, Depends(get_graphs)],
    request_id: Annotated[str, Depends(get_request_id)],
    user: CurrentUser,
    repos: RepositoriesDep,
) -> SessionStateResponse:
    await ensure_owned_session(repos.sessions, user=user, session_id=session_id)
    record = await container.memory.get_session(session_id)
    artifacts = await container.memory.list_artifacts(session_id)
    counts = await container.memory.artifact_counts(session_id)
    active = await graphs.find_active_interview(session_id)

    completed = [label for kind, label in STAGE_LABELS.items() if counts.get(str(kind), 0) > 0]

    return SessionStateResponse(
        session_id=record.session_id,
        created_at=record.created_at,
        updated_at=record.updated_at,
        artifacts=[
            ArtifactSummary(
                kind=artifact.kind,
                artifact_id=artifact.artifact_id,
                created_at=artifact.created_at,
                updated_at=artifact.updated_at,
            )
            for artifact in artifacts
        ],
        counts=[ArtifactCount(kind=kind, count=count) for kind, count in sorted(counts.items())],
        active_interview_id=active.interview_id if active else None,
        completed_stages=completed,
        meta=response_meta(request_id=request_id, session_id=session_id),
    )


@router.delete(
    "/sessions/{session_id}",
    response_model=DeleteSessionResponse,
    summary="Delete a session, its artefacts, memories and checkpoint history",
)
async def delete_session(
    session_id: str,
    user: CurrentUser,
    repos: RepositoriesDep,
    graphs: Annotated[GraphRuntime, Depends(get_graphs)],
) -> DeleteSessionResponse:
    await ensure_owned_session(repos.sessions, user=user, session_id=session_id)
    deleted = await graphs.delete_session(session_id)
    return DeleteSessionResponse(session_id=session_id, deleted=deleted)


@router.get(
    "/sessions/{session_id}/interviews/{interview_id}",
    response_model=InterviewTranscriptResponse,
    summary="Fetch an interview transcript and its scorecard",
)
async def interview_transcript(
    session_id: str,
    interview_id: str,
    user: CurrentUser,
    repos: RepositoriesDep,
    graphs: Annotated[GraphRuntime, Depends(get_graphs)],
) -> InterviewTranscriptResponse:
    await ensure_owned_session(repos.sessions, user=user, session_id=session_id)
    session, turns, scorecard = await graphs.interview_transcript(session_id=session_id, interview_id=interview_id)
    return InterviewTranscriptResponse(
        session_id=session_id,
        interview_id=interview_id,
        session=session,
        turns=turns,
        scorecard=scorecard,
    )


__all__ = ["router"]
