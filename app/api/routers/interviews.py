"""Interview session routes."""

from __future__ import annotations

import time
import uuid
from typing import Annotated

from fastapi import APIRouter, Depends

from app.api.dependencies import get_container, get_graphs, get_request_id, resolve_session_id
from app.api.responses import response_meta
from app.container import Container
from app.exceptions import AgentExecutionError, ConflictError
from app.graph.runtime import GraphRuntime
from app.models.interview import (
    AnswerEvaluation,
    InterviewProgress,
    InterviewQuestion,
    InterviewSession,
    Scorecard,
)
from app.models.requests import (
    EvaluateAnswerRequest,
    EvaluateAnswerResponse,
    StartInterviewRequest,
    StartInterviewResponse,
)

router = APIRouter(tags=["interview"])


@router.post(
    "/start_interview",
    response_model=StartInterviewResponse,
    summary="Start a resumable mock interview loop",
)
async def start_interview(
    payload: StartInterviewRequest,
    container: Annotated[Container, Depends(get_container)],
    graphs: Annotated[GraphRuntime, Depends(get_graphs)],
    request_id: Annotated[str, Depends(get_request_id)],
) -> StartInterviewResponse:
    session_id = resolve_session_id(payload.session_id)
    interview_id = f"int_{uuid.uuid4().hex[:12]}"
    started = time.perf_counter()
    state = await graphs.start_interview(
        session_id=session_id,
        interview_id=interview_id,
        role=payload.role,
        company=payload.company,
        interview_type=payload.interview_type.value,
        mode=payload.mode.value,
        difficulty=payload.difficulty.value,
        rounds=[round_type.value for round_type in payload.rounds] if payload.rounds else None,
        max_questions=payload.max_questions,
        adversarial_enabled=payload.adversarial_enabled,
        focus_areas=payload.focus_areas,
    )
    return _start_response(state, session_id, interview_id, request_id, started)


@router.post(
    "/evaluate_answer",
    response_model=EvaluateAnswerResponse,
    summary="Grade the pending answer and receive the next question or scorecard",
)
async def evaluate_answer(
    payload: EvaluateAnswerRequest,
    container: Annotated[Container, Depends(get_container)],
    graphs: Annotated[GraphRuntime, Depends(get_graphs)],
    request_id: Annotated[str, Depends(get_request_id)],
) -> EvaluateAnswerResponse:
    interview_id = (payload.interview_id or "").strip()
    if not interview_id:
        active = await graphs.find_active_interview(payload.session_id)
        if active is None:
            raise ConflictError(
                "No active interview exists for this session.",
                details={
                    "session_id": payload.session_id,
                    "hint": "Call /start_interview first.",
                },
            )
        interview_id = active.interview_id

    snapshot = await graphs.interview_state(interview_id)
    if snapshot is None:
        raise ConflictError(
            "This interview has no resumable state.",
            details={"interview_id": interview_id, "hint": "Start a new interview."},
        )
    if snapshot.get("session_id") and snapshot["session_id"] != payload.session_id:
        raise ConflictError(
            "The interview belongs to a different session.",
            details={"interview_id": interview_id},
        )

    started = time.perf_counter()
    state = await graphs.answer_interview(
        interview_id=interview_id,
        answer=payload.answer,
        end_interview=payload.end_interview,
    )
    evaluation_payload = state.get("evaluation")
    if not evaluation_payload:
        raise AgentExecutionError("The answer could not be evaluated.")
    evaluation = AnswerEvaluation.model_validate(evaluation_payload)
    session = InterviewSession.model_validate(state["session"])
    progress = InterviewProgress.model_validate(state["progress"])
    next_question = InterviewQuestion.model_validate(state["next_question"]) if state.get("next_question") else None
    scorecard = Scorecard.model_validate(state["scorecard"]) if state.get("scorecard") else None

    return EvaluateAnswerResponse(
        session_id=payload.session_id,
        interview_id=interview_id,
        evaluation=evaluation,
        next_question=next_question,
        progress=progress,
        session=session,
        scorecard=scorecard,
        complete=bool(state.get("complete")),
        meta=response_meta(
            request_id=request_id,
            session_id=payload.session_id,
            started=started,
            model=state.get("model") or evaluation.model,
            warnings=state.get("warnings"),
        ),
    )


def _start_response(
    state: dict,
    session_id: str,
    interview_id: str,
    request_id: str,
    started: float,
) -> StartInterviewResponse:
    question_payload = state.get("next_question")
    if not question_payload:
        raise AgentExecutionError("The interviewer did not produce a question.")
    session_payload = state.get("session")
    if not session_payload:
        raise AgentExecutionError("The interview session was not created.")
    progress_payload = state.get("progress")
    if not progress_payload:
        raise AgentExecutionError("Interview progress is unavailable.")
    return StartInterviewResponse(
        session_id=session_id,
        interview_id=interview_id,
        question=InterviewQuestion.model_validate(question_payload),
        session=InterviewSession.model_validate(session_payload),
        progress=InterviewProgress.model_validate(progress_payload),
        meta=response_meta(
            request_id=request_id,
            session_id=session_id,
            started=started,
            model=state.get("model"),
            warnings=state.get("warnings"),
        ),
    )


__all__ = ["router"]
