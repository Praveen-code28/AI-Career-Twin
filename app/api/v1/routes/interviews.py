"""Interview lifecycle: start, answer, history and transcripts."""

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
from app.exceptions import AuthorizationError, ConflictError, ValidationFailure
from app.models.interview import (
    AnswerEvaluation,
    InterviewProgress,
    InterviewQuestion,
    InterviewSession,
    Scorecard,
)
from app.schemas.v1 import (
    EvaluateAnswerRequest,
    EvaluateAnswerResponse,
    InterviewHistoryItem,
    InterviewHistoryResponse,
    StartInterviewRequest,
    StartInterviewResponse,
)

router = APIRouter(tags=["interview"])


async def _owned(repos: RepositoriesDep, user_id: str, interview_id: str):
    record = await repos.interviews.get_session(interview_id)
    if record is None:
        raise ConflictError(
            "No interview exists with that id.",
            details={"interview_id": interview_id},
        )
    if record.user_id != user_id:
        raise AuthorizationError("This interview does not belong to you.")
    return record


@router.post(
    "/start_interview",
    response_model=StartInterviewResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Start an adaptive mock interview and return the first question.",
)
async def start_interview(
    payload: StartInterviewRequest,
    user: CurrentUser,
    repos: RepositoriesDep,
    graphs: GraphsDep,
    request_id: RequestIdDep,
    settings: SettingsDep,
) -> StartInterviewResponse:
    apply_cloud_consent(payload.allow_cloud, settings)
    session = await resolve_session(repos, user, payload.session_id)
    await repos.session.commit()

    state = await graphs.start_interview(
        session_id=session,
        interview_id=f"int_{request_id[:16]}",
        role=payload.role,
        company=payload.company,
        interview_type=payload.interview_type.value,
        mode=payload.mode.value,
        difficulty=payload.difficulty.value,
        rounds=[item.value for item in payload.rounds] if payload.rounds else None,
        max_questions=payload.max_questions,
        adversarial_enabled=payload.adversarial_enabled,
        focus_areas=payload.focus_areas,
    )
    if not state.get("session") or not state.get("current_question"):
        raise ValidationFailure("The interview could not be started.")

    interview_id = str(state.get("interview_id") or f"int_{request_id[:16]}")
    session_model = InterviewSession.model_validate(state["session"])
    question = InterviewQuestion.model_validate(state["current_question"])
    progress = InterviewProgress.model_validate(state["progress"])

    record = await repos.interviews.get_session(interview_id)
    if record is None:
        record = await repos.interviews.create_session(
            user_id=user.id,
            session_id=session,
            interview_id=interview_id,
            role=payload.role,
            interview_type=payload.interview_type.value,
            status="active",
            payload=session_model.model_dump(mode="json"),
        )
    else:
        await repos.interviews.update_session(interview_id, payload=session_model.model_dump(mode="json"))
    await repos.interviews.add_question(
        interview_session_id=record.id,
        ordinal=progress.answered,
        question=question.question,
        interview_type=payload.interview_type.value,
        payload=question.model_dump(mode="json"),
    )

    return StartInterviewResponse(
        session_id=session,
        interview_id=interview_id,
        question=question,
        session=session_model,
        progress=progress,
        meta=response_meta(
            request_id=request_id,
            session_id=session,
            model=state.get("model"),
            warnings=list(state.get("warnings") or []),
        ),
    )


@router.post(
    "/evaluate_answer",
    response_model=EvaluateAnswerResponse,
    summary="Evaluate an answer, return coaching and the next question.",
)
async def evaluate_answer(
    payload: EvaluateAnswerRequest,
    user: CurrentUser,
    repos: RepositoriesDep,
    graphs: GraphsDep,
    request_id: RequestIdDep,
    settings: SettingsDep,
) -> EvaluateAnswerResponse:
    apply_cloud_consent(payload.allow_cloud, settings)
    record = await _owned(repos, user.id, payload.interview_id)
    await repos.session.commit()

    state = await graphs.answer_interview(
        interview_id=payload.interview_id,
        answer=payload.answer,
        end_interview=payload.end_interview,
    )
    if not state.get("evaluation"):
        raise ValidationFailure("The answer could not be evaluated.")

    evaluation = AnswerEvaluation.model_validate(state["evaluation"])
    session_model = InterviewSession.model_validate(state["session"])
    progress = InterviewProgress.model_validate(state["progress"])
    next_question = InterviewQuestion.model_validate(state["next_question"]) if state.get("next_question") else None
    scorecard = Scorecard.model_validate(state["scorecard"]) if state.get("scorecard") else None
    complete = bool(state.get("complete"))

    answer_row = await repos.interviews.add_answer(
        interview_session_id=record.id,
        answer=payload.answer,
    )
    await repos.interviews.add_evaluation(
        interview_answer_id=answer_row.id,
        interview_session_id=record.id,
        score=float(evaluation.overall_score),
        payload=evaluation.model_dump(mode="json"),
    )
    await repos.interviews.update_session(
        payload.interview_id,
        payload=session_model.model_dump(mode="json"),
        status="completed" if complete else "active",
    )
    if next_question is not None:
        await repos.interviews.add_question(
            interview_session_id=record.id,
            ordinal=progress.answered,
            question=next_question.question,
            interview_type=next_question.round.value if next_question.round else None,
            payload=next_question.model_dump(mode="json"),
        )

    return EvaluateAnswerResponse(
        session_id=record.session_id,
        interview_id=payload.interview_id,
        evaluation=evaluation,
        next_question=next_question,
        progress=progress,
        session=session_model,
        scorecard=scorecard,
        complete=complete,
        meta=response_meta(
            request_id=request_id,
            session_id=record.session_id,
            model=state.get("model"),
            warnings=list(state.get("warnings") or []),
        ),
    )


@router.get(
    "/interviews",
    response_model=InterviewHistoryResponse,
    summary="List the current user's interview sessions.",
)
async def list_interviews(user: CurrentUser, repos: RepositoriesDep) -> InterviewHistoryResponse:
    records = await repos.interviews.list_for_user(user.id)
    return InterviewHistoryResponse(
        interviews=[
            InterviewHistoryItem(
                interview_id=record.interview_id,
                session_id=record.session_id,
                role=record.role,
                interview_type=record.interview_type,
                status=record.status,
                created_at=record.created_at,
            )
            for record in records
        ]
    )


@router.get(
    "/interviews/{interview_id}",
    summary="Fetch a persisted interview transcript and evaluations.",
)
async def interview_detail(interview_id: str, user: CurrentUser, repos: RepositoriesDep):
    record = await _owned(repos, user.id, interview_id)
    questions = await repos.interviews.list_questions(record.id)
    evaluations = await repos.interviews.list_evaluations(record.id)
    return {
        "interview_id": record.interview_id,
        "session_id": record.session_id,
        "status": record.status,
        "session": record.payload,
        "questions": [{"ordinal": q.ordinal, "question": q.question, "payload": q.payload} for q in questions],
        "evaluations": [{"score": e.score, "payload": e.payload} for e in evaluations],
    }


__all__ = ["router"]
