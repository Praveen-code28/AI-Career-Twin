"""Adversarial agent: pressure-tests weak or vague answers.

This is not an insult generator. It behaves like a rigorous interviewer who has
found a hole in the answer and asks the candidate to defend or repair it. It is
invoked only when the evaluator flags a weakness, and it consumes one question
from the interview budget.
"""

from __future__ import annotations

import uuid
from collections.abc import Sequence
from typing import ClassVar

from pydantic import Field

from app.agents.interviewers.base import InterviewerAgent
from app.agents.prompting import prompt_list
from app.constants import AgentName, MemoryKind
from app.exceptions import LLMOutputError
from app.logging import get_logger
from app.models.common import ResponseModel
from app.models.interview import (
    AnswerEvaluation,
    Difficulty,
    InterviewQuestion,
    InterviewSession,
    InterviewTurn,
    InterviewType,
)
from app.services.text import truncate

logger = get_logger(__name__)


class _Challenge(ResponseModel):
    """Schema handed to the model for a pressure follow-up."""

    question: str = Field(description="A single, pointed follow-up question.")
    pressure_point: str = Field(default="", description="The weakness being tested: evidence, depth, clarity or logic.")
    expected_signals: list[str] = Field(default_factory=list, description="What a repaired answer must contain.")
    rationale: str = Field(default="", description="Why this probe is fair and relevant.")


class AdversarialAgent(InterviewerAgent):
    name = AgentName.ADVERSARIAL.value
    title = "Adversarial Interviewer Agent"
    description = (
        "Stress-tests weak answers with fair, specific follow-ups that expose "
        "unsupported claims, missing evidence or shallow reasoning."
    )
    skills = ("pressure interviewing", "claim verification", "reasoning gap detection")
    round: ClassVar[InterviewType] = InterviewType.ADVERSARIAL
    interviewer: ClassVar[str] = "Adversarial Interviewer"
    competency: ClassVar[str] = "evidence quality under pressure"
    system_prompt = """
You are a rigorous interviewer who has spotted a weakness in an answer. You ask
one fair but demanding follow-up that forces the candidate to supply evidence,
clarify ownership or defend a trade-off. You never insult, never ask multiple
questions, and never introduce unrelated topics. If the answer was strong, you
would not be invoked.
""".strip()
    round_instructions = """
Follow up on the weakest part of the previous answer: unsupported metrics, vague
ownership, missing trade-offs or logical gaps. Stay on the same topic.
""".strip()
    question_bank: ClassVar[tuple[str, ...]] = (
        "You described the outcome but not your personal contribution. What exactly "
        "did you decide, and what would have failed without you?",
        "That answer stayed abstract. Give me one specific instance with a measurable "
        "result and the trade-off you accepted.",
        "You claimed the system scaled well. What was the actual bottleneck, at what "
        "load did it appear, and how did you measure it?",
        "What is the strongest argument against the approach you just described, and why did you still choose it?",
    )

    async def challenge(
        self,
        *,
        session: InterviewSession,
        question: InterviewQuestion,
        answer: str,
        evaluation: AnswerEvaluation,
        turns: Sequence[InterviewTurn] = (),
        difficulty: Difficulty | None = None,
        sequence: int | None = None,
        candidate_context: str = "",
    ) -> InterviewQuestion | None:
        """Return a pressure follow-up, or ``None`` if the answer needs no probe."""
        if evaluation.overall_score >= 80 and not evaluation.should_follow_up and not evaluation.missing_signals:
            return None

        level = difficulty or session.difficulty
        dimensions = {
            "relevance": evaluation.scores.relevance,
            "depth": evaluation.scores.depth,
            "structure": evaluation.scores.structure,
            "evidence": evaluation.scores.evidence,
            "communication": evaluation.scores.communication,
            "role_fit": evaluation.scores.role_fit,
        }
        weakest = min(dimensions, key=lambda name: dimensions[name])
        prompt = f"""
The candidate answered a {question.round.value.replace("_", " ")} question.
Write ONE fair pressure follow-up that tests the weakest part of the answer.

Role: {session.role} at {session.company or "the company"} ({level.value})
Original question: {question.question}
Expected signals: {prompt_list(question.expected_signals, max_items=6)}
Candidate answer: {truncate(answer, 1400)}
Evaluator score: {evaluation.overall_score:.0f}/100
Weakest rubric dimension: {weakest} ({dimensions[weakest]:.1f}/10)
Missing signals: {prompt_list(evaluation.missing_signals, empty="None recorded.", max_items=5)}
Evaluator improvement notes: {prompt_list(evaluation.improvements, max_items=4)}
Candidate context: {truncate(candidate_context or "None.", 1200)}

Rules:
- Stay on the same topic; do not introduce a new competency.
- Target the weakest dimension explicitly but do not mention rubric scores.
- One question only. It must be answerable in a few minutes.
- expected_signals: what a repaired answer must contain.
"""
        draft: _Challenge | None = None
        try:
            result = await self.think(_Challenge, user=prompt)
            draft = result.value
        except LLMOutputError as exc:
            logger.warning(
                "adversarial_output_invalid",
                extra={"agent": self.name, "error": exc.message},
            )

        text = draft.question.strip() if draft is not None else ""
        if draft is None or not text or text.lower() == question.question.strip().lower():
            draft = self._fallback_challenge(question, answer, evaluation, weakest)
            text = draft.question

        await self.remember(
            session.session_id,
            (
                f"Adversarial probe on '{weakest}' after a {evaluation.overall_score:.0f}/100 answer "
                f"in the {question.round.value} round."
            ),
            kind=MemoryKind.EVALUATION,
            importance=0.45,
            metadata={"interview_id": session.interview_id, "weakest": weakest},
        )

        return InterviewQuestion(
            id=f"adv_{uuid.uuid4().hex[:10]}",
            sequence=sequence or (len(turns) + 1),
            round=InterviewType.ADVERSARIAL,
            interviewer=self.interviewer,
            question=text,
            intent=f"Pressure-test {weakest} and evidence quality.",
            difficulty=level,
            expected_signals=draft.expected_signals
            or ["Specific personal action", "Verifiable evidence", "Explicit trade-off"],
            follow_ups=[],
            time_budget_minutes=5,
            is_follow_up=True,
            context=draft.rationale or f"Probe triggered by a weak {weakest} signal.",
        )

    def _fallback_challenge(
        self,
        question: InterviewQuestion,
        answer: str,
        evaluation: AnswerEvaluation,
        weakest: str,
    ) -> _Challenge:
        missing = evaluation.missing_signals[0] if evaluation.missing_signals else ""
        if missing:
            text = (
                f"Your answer did not address '{missing}'. Give the specific example, "
                "what you personally did, and the measurable result."
            )
        elif weakest == "evidence":
            text = (
                "That answer needs evidence. What did you measure before and after, and "
                "what trade-off did you accept to get there?"
            )
        elif weakest == "depth":
            text = (
                "Go one level deeper: what was the hardest technical or organisational "
                "constraint, and how did you resolve it?"
            )
        elif weakest == "structure":
            text = (
                "Restate that answer as situation, action and result. Keep it to the "
                "single decision that mattered most."
            )
        else:
            text = (
                f"Be more specific about {weakest}. What exactly was your contribution, "
                "and how would a sceptical reviewer verify it?"
            )
        return _Challenge(
            question=text,
            pressure_point=weakest,
            expected_signals=[
                "A concrete instance rather than a generalisation",
                "Personal ownership separated from team effort",
                "Evidence or a measurable outcome",
            ],
            rationale=f"Fallback probe on {weakest} after: {truncate(answer, 80)}",
        )


__all__ = ["AdversarialAgent"]
