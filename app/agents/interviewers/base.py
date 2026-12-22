"""Shared behaviour for the six interviewer agents.

Every interviewer follows the same contract: given the session, the transcript
so far and an optional candidate context, ask exactly one question that probes a
specific competency at the requested seniority. The differences between rounds
live in three class attributes (``round``, ``interviewer`` and
``round_instructions``) plus a small deterministic question bank used when the
model returns unusable output.

Deterministic fallbacks matter here: a local 7B model occasionally emits an
empty or truncated question, and an interview must never stall because of it.
Connection failures still propagate — we degrade on *bad output*, not on a dead
provider.
"""

from __future__ import annotations

import uuid
from collections.abc import Sequence
from typing import ClassVar

from pydantic import Field

from app.agents.base import BaseAgent
from app.agents.digest import interview_digest
from app.agents.prompting import prompt_list
from app.exceptions import LLMOutputError
from app.logging import get_logger
from app.models.common import ResponseModel
from app.models.interview import (
    Difficulty,
    InterviewQuestion,
    InterviewSession,
    InterviewTurn,
    InterviewType,
)
from app.services.text import truncate

logger = get_logger(__name__)


class _QuestionDraft(ResponseModel):
    """Schema handed to the model — deliberately smaller than InterviewQuestion."""

    question: str = Field(description="One interview question, no preamble.")
    intent: str = Field(default="", description="Competency the question probes.")
    expected_signals: list[str] = Field(
        default_factory=list,
        description="Three to five concrete things a strong answer contains.",
    )
    follow_ups: list[str] = Field(default_factory=list, description="Natural probes if the answer is thin.")
    time_budget_minutes: int = Field(default=5, ge=1, le=60)
    context: str | None = Field(default=None, description="Why this question now.")


class InterviewerAgent(BaseAgent):
    """Base class for HR, technical, design, behavioural, HM and adversarial rounds."""

    round: ClassVar[InterviewType] = InterviewType.TECHNICAL
    interviewer: ClassVar[str] = "Interviewer"
    competency: ClassVar[str] = "general engineering judgement"
    round_instructions: ClassVar[str] = ""
    question_bank: ClassVar[tuple[str, ...]] = ()
    stage: ClassVar[str] = "interview"
    tool_names: ClassVar[tuple[str, ...]] = ()
    temperature: ClassVar[float] = 0.45

    # -- question generation -------------------------------------------------
    async def ask(
        self,
        *,
        session: InterviewSession,
        turns: Sequence[InterviewTurn],
        difficulty: Difficulty | None = None,
        focus_areas: Sequence[str] = (),
        candidate_context: str = "",
        sequence: int | None = None,
    ) -> InterviewQuestion:
        """Ask the next question for this round."""
        level = difficulty or session.difficulty
        asked = {turn.question.question.strip().lower() for turn in turns}
        prompt = self._build_prompt(
            session=session,
            turns=turns,
            difficulty=level,
            focus_areas=focus_areas,
            candidate_context=candidate_context,
        )

        draft: _QuestionDraft | None = None
        try:
            result = await self.think(_QuestionDraft, user=prompt)
            draft = result.value
        except LLMOutputError as exc:
            logger.warning(
                "interviewer_output_invalid",
                extra={"agent": self.name, "error": exc.message},
            )

        question_text = draft.question.strip() if draft is not None else ""
        if draft is None or not question_text or question_text.lower() in asked:
            draft = self._fallback_draft(session, turns, focus_areas)
            question_text = draft.question

        return InterviewQuestion(
            id=f"{self.round.value[:3]}_{uuid.uuid4().hex[:10]}",
            sequence=sequence or (len(turns) + 1),
            round=self.round,
            interviewer=self.interviewer,
            question=question_text,
            intent=draft.intent or self.competency,
            difficulty=level,
            expected_signals=draft.expected_signals or self._default_signals(),
            follow_ups=draft.follow_ups,
            time_budget_minutes=max(1, min(45, draft.time_budget_minutes)),
            context=draft.context,
        )

    # -- prompt --------------------------------------------------------------
    def _build_prompt(
        self,
        *,
        session: InterviewSession,
        turns: Sequence[InterviewTurn],
        difficulty: Difficulty,
        focus_areas: Sequence[str],
        candidate_context: str,
    ) -> str:
        previous = [turn.question.question for turn in turns[-10:]]
        focus = prompt_list(focus_areas, empty="None specified.")
        context = truncate(candidate_context or "", 3200) or "No candidate profile supplied."

        return f"""
Conduct the {self.round.value.replace("_", " ")} round of a realistic job interview.

Role: {session.role}
Company: {session.company or "not specified"}
Seniority: {difficulty.value}
Mode: {session.mode.value}

Candidate context:
{context}

Transcript so far:
{interview_digest(list(turns), session) if turns else "This is the first question."}

Questions already asked (never repeat or paraphrase these):
{prompt_list(previous, empty="None yet.", max_items=12)}

Focus areas requested by the candidate:
{focus}

Round instructions:
{self.round_instructions}

Rules:
- Ask exactly ONE question. No preamble, no greeting, no multi-part questions.
- Calibrate to {difficulty.value} seniority: probe scope, trade-offs and evidence,
  not textbook definitions.
- Ground the question in the role and the candidate's background where possible.
- expected_signals: 3-5 concrete, observable things a strong answer contains.
- follow_ups: 0-2 short probes for a thin answer.
- time_budget_minutes: a realistic answer window between 3 and 15.
"""

    # -- deterministic fallback ---------------------------------------------
    def _fallback_draft(
        self,
        session: InterviewSession,
        turns: Sequence[InterviewTurn],
        focus_areas: Sequence[str],
    ) -> _QuestionDraft:
        asked = {turn.question.question.strip().lower() for turn in turns}
        focus = next((area.strip() for area in focus_areas if area.strip()), "")

        for template in self.question_bank:
            candidate = template.format(
                role=session.role,
                company=session.company or "your current company",
                focus=focus or self.competency,
            )
            if candidate.strip().lower() not in asked:
                return _QuestionDraft(
                    question=candidate,
                    intent=self.competency,
                    expected_signals=self._default_signals(),
                    time_budget_minutes=6,
                    context="Fallback question selected after the model returned invalid output.",
                )

        # Bank exhausted: ask for depth on the most recent topic.
        last = turns[-1].question.question if turns else f"your work as a {session.role}"
        return _QuestionDraft(
            question=(
                f"Go deeper on {truncate(last, 120)}. What trade-off did you personally "
                "own, and what would you do differently with hindsight?"
            ),
            intent=self.competency,
            expected_signals=self._default_signals(),
            time_budget_minutes=6,
        )

    def _default_signals(self) -> list[str]:
        return [
            "A concrete situation, not a hypothetical",
            "The candidate's specific actions and ownership",
            "A measurable outcome or explicit trade-off",
            "Awareness of what they would change",
        ]

    def _level_signal(self) -> str:
        return self.round.value


__all__ = ["InterviewerAgent", "_QuestionDraft"]
