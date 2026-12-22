"""Resumable interview workflow.

The graph is designed for one invocation per HTTP request:

``start``  → plan rounds → ask the first question → END
``answer`` → grade the pending question → optional adversarial probe → ask the
             next question → END (or finalise when the budget is exhausted)

LangGraph's checkpointer stores the durable state per ``thread_id`` (the
interview id), so each request is stateless at the transport layer while the
conversation remains continuous.
"""

from __future__ import annotations

from collections.abc import Sequence
from datetime import UTC, datetime
from typing import Any

from langgraph.graph import END, START, StateGraph

from app.agents.catalog import adversarial_agent, evaluator_agent, interviewer_for
from app.constants import AgentName, ArtifactKind, MemoryKind
from app.exceptions import ConflictError, ValidationFailure
from app.graph.common import dump, load, require
from app.graph.context import WorkflowContext
from app.graph.state import InterviewState
from app.models.common import HireRecommendation
from app.models.interview import (
    AnswerEvaluation,
    Difficulty,
    DimensionAverage,
    InterviewMode,
    InterviewProgress,
    InterviewQuestion,
    InterviewSession,
    InterviewTurn,
    InterviewType,
    RoundScore,
    Scorecard,
    SessionStatus,
)

_RUBRIC_NAMES = ("relevance", "depth", "structure", "evidence", "communication", "role_fit")
_FULL_LOOP = (
    InterviewType.HR,
    InterviewType.TECHNICAL,
    InterviewType.SYSTEM_DESIGN,
    InterviewType.BEHAVIORAL,
    InterviewType.HIRING_MANAGER,
)


def build_interview_graph(ctx: WorkflowContext, *, checkpointer: Any = None) -> Any:
    """Compile the interview graph with an optional durable checkpointer."""

    # -- nodes ---------------------------------------------------------------
    async def plan(state: InterviewState) -> dict[str, Any]:
        session_id = require(state, "session_id")
        interview_id = require(state, "interview_id")
        role = require(state, "role")

        mode = _as_mode(state.get("mode"))
        interview_type = _as_round(state.get("interview_type"), InterviewType.TECHNICAL)
        difficulty = _as_difficulty(state.get("difficulty"))
        rounds = _resolve_rounds(mode, interview_type, state.get("requested_rounds") or [])

        requested = int(state.get("max_questions") or ctx.settings.default_interview_questions)
        max_questions = max(len(rounds), min(requested, ctx.settings.max_interview_questions))
        plan_entries = _plan_rounds(rounds, max_questions)

        now = datetime.now(UTC)
        session = InterviewSession(
            interview_id=interview_id,
            session_id=session_id,
            role=role,
            company=(state.get("company") or None),
            difficulty=difficulty,
            mode=mode,
            rounds=rounds,
            status=SessionStatus.ACTIVE,
            questions_asked=0,
            max_questions=max_questions,
            current_round=rounds[0] if rounds else None,
            adversarial_enabled=bool(state.get("adversarial_enabled", True)),
            created_at=now,
            updated_at=now,
        )
        return {
            "session": dump(session),
            "rounds_plan": plan_entries,
            "turns": [],
            "current_question": None,
            "forced_question": None,
            "evaluation": None,
            "next_question": None,
            "scorecard": None,
            "next_step": "ask",
            "complete": False,
            "warnings": [],
        }

    async def ask(state: InterviewState) -> dict[str, Any]:
        session = _session(state)
        turns = _turns(state)
        plan_entries = _plan(state)
        if not plan_entries:
            raise ConflictError("The interview has no round plan.")

        forced = state.get("forced_question")
        if forced:
            question = load(InterviewQuestion, forced, what="follow-up question")
            question = question.model_copy(update={"sequence": len(turns) + 1})
            round_type = question.round
            current = session.current_round
            entry = next(
                (
                    item
                    for item in plan_entries
                    if current is not None and item["type"] == current.value and item["asked"] < item["target"]
                ),
                None,
            )
            if entry is None:
                entry = next(
                    (item for item in plan_entries if item["asked"] < item["target"]),
                    None,
                )
        else:
            entry = next(
                (item for item in plan_entries if item["asked"] < item["target"]),
                None,
            )
            if entry is None or session.questions_asked >= session.max_questions:
                return {"next_step": "finalize"}
            round_type = _as_round(entry.get("type"), InterviewType.TECHNICAL)
            interviewer = interviewer_for(ctx.agents, round_type)
            question = await interviewer.ask(
                session=session,
                turns=_turn_models(turns),
                difficulty=session.difficulty,
                focus_areas=state.get("focus_areas") or [],
                candidate_context=state.get("candidate_context") or "",
                sequence=len(turns) + 1,
            )

        if entry is None:
            return {"next_step": "finalize"}

        entry["asked"] = int(entry.get("asked", 0)) + 1
        now = datetime.now(UTC)
        session.questions_asked += 1
        session.current_round = round_type
        session.updated_at = now
        turns.append(
            dump(
                InterviewTurn(
                    index=len(turns) + 1,
                    round=round_type,
                    interviewer=question.interviewer,
                    question=question,
                    asked_at=now,
                )
            )
        )
        await _save_session(ctx, session)
        return {
            "session": dump(session),
            "rounds_plan": plan_entries,
            "turns": turns,
            "current_question": dump(question),
            "current_round": round_type.value,
            "next_question": dump(question),
            "forced_question": None,
            "scorecard": None,
            "next_step": "asked",
            "complete": False,
            "progress": _progress(session, turns, plan_entries),
        }

    async def evaluate(state: InterviewState) -> dict[str, Any]:
        session = _session(state)
        turns = _turns(state)
        plan_entries = _plan(state)
        question_payload = state.get("current_question")
        if not question_payload:
            raise ConflictError(
                "No question is awaiting an answer.",
                details={"hint": "Call /start_interview before /evaluate_answer."},
            )
        question = load(InterviewQuestion, question_payload, what="current question")
        answer = (state.get("answer") or "").strip()
        if not answer:
            raise ValidationFailure("An answer is required.")

        index = next(
            (position for position, turn in enumerate(turns) if (turn.get("question") or {}).get("id") == question.id),
            None,
        )
        if index is not None and turns[index].get("answer") is not None:
            raise ConflictError(
                "This question has already been answered.",
                details={"question_id": question.id, "interview_id": session.interview_id},
            )

        evaluation = await evaluator_agent(ctx.agents).evaluate(
            question=question,
            answer=answer,
            session=session,
            difficulty=session.difficulty,
        )
        now = datetime.now(UTC)
        if index is None:
            turns.append(
                {
                    "index": len(turns) + 1,
                    "round": question.round.value,
                    "interviewer": question.interviewer,
                    "question": dump(question),
                    "answer": answer,
                    "evaluation": dump(evaluation),
                    "asked_at": now.isoformat(),
                    "answered_at": now.isoformat(),
                }
            )
        else:
            turns[index] = {
                **turns[index],
                "answer": answer,
                "evaluation": dump(evaluation),
                "answered_at": now.isoformat(),
            }

        session.updated_at = now
        forced: dict[str, Any] | None = None
        if state.get("end_interview") or session.questions_asked >= session.max_questions:
            next_step = "finalize"
        else:
            next_step = "ask"
            should_probe = evaluation.overall_score < 70 or evaluation.should_follow_up
            if session.adversarial_enabled and should_probe:
                challenge = await adversarial_agent(ctx.agents).challenge(
                    session=session,
                    question=question,
                    answer=answer,
                    evaluation=evaluation,
                    turns=_turn_models(turns),
                    difficulty=session.difficulty,
                    sequence=len(turns) + 1,
                    candidate_context=state.get("candidate_context") or "",
                )
                if challenge is not None:
                    forced = dump(challenge)

        await _save_session(ctx, session)
        return {
            "session": dump(session),
            "turns": turns,
            "evaluation": dump(evaluation),
            "forced_question": forced,
            "next_question": None,
            "current_question": None,
            "scorecard": None,
            "next_step": next_step,
            "complete": False,
            "progress": _progress(session, turns, plan_entries),
            "model": evaluation.model,
        }

    async def finalize(state: InterviewState) -> dict[str, Any]:
        session = _session(state)
        turns = _turns(state)
        plan_entries = _plan(state)
        scorecard = _build_scorecard(turns, session)
        now = datetime.now(UTC)
        session.status = SessionStatus.COMPLETED
        session.scorecard = scorecard
        session.updated_at = now
        await _save_session(ctx, session)
        await ctx.memory.save_artifact(
            session.session_id,
            ArtifactKind.INTERVIEW_SCORECARD,
            session.interview_id,
            scorecard,
        )
        await ctx.memory.remember(
            session.session_id,
            agent=AgentName.EVALUATOR.value,
            kind=MemoryKind.MILESTONE,
            content=(
                f"Interview completed for {session.role}: score "
                f"{scorecard.overall_score:.0f}/100, recommendation "
                f"{scorecard.recommendation.value}, "
                f"{scorecard.questions_answered} answer(s) graded."
            ),
            importance=0.9,
            metadata={
                "interview_id": session.interview_id,
                "score": scorecard.overall_score,
            },
        )
        return {
            "session": dump(session),
            "scorecard": dump(scorecard),
            "next_question": None,
            "current_question": None,
            "next_step": "done",
            "complete": True,
            "progress": _progress(session, turns, plan_entries),
            "model": scorecard.model,
        }

    # -- routing -------------------------------------------------------------
    def route_entry(state: InterviewState) -> str:
        action = (state.get("action") or "").lower()
        if action == "start":
            return "plan"
        if action == "answer":
            return "evaluate"
        if action == "end":
            return "finalize"
        if state.get("session"):
            return "evaluate" if state.get("current_question") else "finalize"
        return "plan"

    def after_evaluate(state: InterviewState) -> str:
        return "ask" if state.get("next_step") == "ask" else "finalize"

    def after_ask(state: InterviewState) -> str:
        return "finalize" if state.get("next_step") == "finalize" else "end"

    graph = StateGraph(InterviewState)
    graph.add_node("plan", plan)
    graph.add_node("ask", ask)
    graph.add_node("evaluate", evaluate)
    graph.add_node("finalize", finalize)

    graph.add_conditional_edges(
        START,
        route_entry,
        {"plan": "plan", "evaluate": "evaluate", "finalize": "finalize"},
    )
    graph.add_edge("plan", "ask")
    graph.add_conditional_edges("evaluate", after_evaluate, {"ask": "ask", "finalize": "finalize"})
    graph.add_conditional_edges("ask", after_ask, {"finalize": "finalize", "end": END})
    graph.add_edge("finalize", END)
    return graph.compile(checkpointer=checkpointer)


# -- helpers -----------------------------------------------------------------
def _as_mode(value: Any) -> InterviewMode:
    try:
        return InterviewMode(str(value))
    except ValueError:
        return InterviewMode.QUICK


def _as_round(value: Any, default: InterviewType) -> InterviewType:
    try:
        return InterviewType(str(value))
    except ValueError:
        return default


def _as_difficulty(value: Any) -> Difficulty:
    try:
        return Difficulty(str(value))
    except ValueError:
        return Difficulty.MID


def _resolve_rounds(
    mode: InterviewMode,
    interview_type: InterviewType,
    requested: Sequence[str],
) -> list[InterviewType]:
    if mode is InterviewMode.FULL_LOOP:
        return list(_FULL_LOOP)
    if mode is InterviewMode.CUSTOM:
        rounds: list[InterviewType] = []
        for value in requested:
            try:
                round_type = InterviewType(str(value))
            except ValueError:
                continue
            if round_type not in rounds:
                rounds.append(round_type)
        return rounds[:8] or [interview_type]
    return [interview_type]


def _plan_rounds(rounds: Sequence[InterviewType], max_questions: int) -> list[dict[str, Any]]:
    base, extra = divmod(max_questions, len(rounds))
    return [
        {
            "type": round_type.value,
            "asked": 0,
            "target": base + (1 if index < extra else 0),
        }
        for index, round_type in enumerate(rounds)
    ]


def _session(state: InterviewState) -> InterviewSession:
    payload = state.get("session")
    if not payload:
        raise ConflictError(
            "No interview session is active on this thread.",
            details={"hint": "Call /start_interview first."},
        )
    return InterviewSession.model_validate(payload)


def _turns(state: InterviewState) -> list[dict[str, Any]]:
    return [dict(turn) for turn in (state.get("turns") or [])]


def _plan(state: InterviewState) -> list[dict[str, Any]]:
    return [dict(entry) for entry in (state.get("rounds_plan") or [])]


def _turn_models(turns: Sequence[dict[str, Any]]) -> list[InterviewTurn]:
    models: list[InterviewTurn] = []
    for turn in turns:
        try:
            models.append(InterviewTurn.model_validate(turn))
        except Exception:
            continue
    return models


def _progress(
    session: InterviewSession,
    turns: Sequence[dict[str, Any]],
    plan_entries: Sequence[dict[str, Any]],
) -> dict[str, Any]:
    answered = sum(1 for turn in turns if turn.get("answer"))
    total = max(1, session.max_questions)
    completion = 100.0 if session.status is SessionStatus.COMPLETED else round(min(100.0, answered / total * 100), 1)
    remaining: list[InterviewType] = []
    for entry in plan_entries:
        if entry.get("asked", 0) >= entry.get("target", 0):
            continue
        round_type = _as_round(entry.get("type"), InterviewType.TECHNICAL)
        if round_type not in remaining:
            remaining.append(round_type)
    return dump(
        InterviewProgress(
            asked=len(turns),
            answered=answered,
            total=session.max_questions,
            completion_pct=completion,
            rounds_remaining=remaining,
        )
    )


def _build_scorecard(turns: Sequence[dict[str, Any]], session: InterviewSession) -> Scorecard:
    scored = [turn for turn in turns if turn.get("evaluation")]
    if not scored:
        return Scorecard(
            overall_score=0,
            dimensions=[],
            rounds=[],
            recommendation=HireRecommendation.LEAN_HIRE,
            strengths=[],
            weaknesses=["No answers were graded, so evidence is insufficient."],
            next_steps=[
                "Run a full-loop interview and answer at least three questions.",
                "End the interview only after the final answer has been graded.",
            ],
            summary=(
                "The interview ended before any answer was graded. No readiness judgement is supported by evidence."
            ),
            questions_answered=0,
        )

    evaluations = [AnswerEvaluation.model_validate(turn["evaluation"]) for turn in scored]
    overall = round(sum(item.overall_score for item in evaluations) / len(evaluations), 1)

    dimensions: list[DimensionAverage] = []
    for name in _RUBRIC_NAMES:
        mean = sum(getattr(item.scores, name) for item in evaluations) / len(evaluations)
        dimensions.append(DimensionAverage(name=name.replace("_", " "), score=round(mean, 1)))

    round_scores: list[RoundScore] = []
    for round_type in InterviewType:
        group = [
            item
            for turn, item in zip(scored, evaluations, strict=True)
            if (turn.get("round") or "") == round_type.value
        ]
        if not group:
            continue
        round_scores.append(
            RoundScore(
                round=round_type,
                score=round(sum(item.overall_score for item in group) / len(group), 1),
                questions=len(group),
            )
        )

    strengths = _unique(item for evaluation in evaluations for item in evaluation.strengths)[:6]
    weaknesses = _unique(
        item
        for evaluation in evaluations
        for item in [*evaluation.improvements, *evaluation.missing_signals, *evaluation.red_flags]
    )[:6]
    next_steps = _unique(evaluation.coaching_tip for evaluation in evaluations if evaluation.coaching_tip.strip())[:4]
    weakest = min(dimensions, key=lambda dimension: dimension.score)
    if weakest.score < 7:
        next_steps.append(f"Rebuild {weakest.name} evidence with a quantified STAR story.")

    best_round = max(round_scores, key=lambda item: item.score) if round_scores else None
    best_round_label = (
        f"{best_round.round.value.replace('_', ' ')} ({best_round.score:.0f}/100)" if best_round is not None else "n/a"
    )
    recommendation = _recommendation(overall)
    summary = (
        f"{len(scored)} answer(s) graded across {len(round_scores)} round(s). "
        f"Overall {overall:.0f}/100; strongest round "
        f"{best_round_label}. Weakest rubric dimension: "
        f"{weakest.name} ({weakest.score:.1f}/10)."
    )

    return Scorecard(
        overall_score=overall,
        dimensions=dimensions,
        rounds=round_scores,
        recommendation=recommendation,
        strengths=strengths or ["Completed the interview loop."],
        weaknesses=weaknesses or ["No material weaknesses detected in graded answers."],
        next_steps=next_steps or ["Run a full-loop interview to validate readiness."],
        summary=summary,
        questions_answered=len(scored),
        model=next((item.model for item in evaluations if item.model), None),
    )


def _recommendation(score: float) -> HireRecommendation:
    if score >= 85:
        return HireRecommendation.STRONG_HIRE
    if score >= 72:
        return HireRecommendation.HIRE
    if score >= 58:
        return HireRecommendation.LEAN_HIRE
    return HireRecommendation.NO_HIRE


def _unique(values: Any) -> list[str]:
    seen: set[str] = set()
    result: list[str] = []
    for value in values:
        text = str(value).strip()
        key = text.lower()
        if text and key not in seen:
            seen.add(key)
            result.append(text)
    return result


async def _save_session(ctx: WorkflowContext, session: InterviewSession) -> None:
    await ctx.memory.save_artifact(
        session.session_id,
        ArtifactKind.INTERVIEW_SESSION,
        session.interview_id,
        session,
    )


__all__ = ["build_interview_graph"]
