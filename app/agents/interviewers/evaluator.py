"""Interview evaluator: rubric scoring, grounding and coaching.

The model grades qualitative dimensions; the *overall* score is computed here so
that two answers with the same rubric never produce inconsistent totals and a
single hallucinated "95" cannot leak into the scorecard. Deterministic heuristics
take over only when the model's JSON is unusable — not when the provider is down.
"""

from __future__ import annotations

import re

from pydantic import Field

from app.agents.base import BaseAgent
from app.agents.prompting import prompt_list
from app.constants import AgentName, MemoryKind
from app.exceptions import LLMOutputError
from app.logging import get_logger
from app.models.common import ResponseModel
from app.models.interview import (
    AnswerEvaluation,
    Difficulty,
    EvaluationScores,
    InterviewQuestion,
    InterviewSession,
)
from app.services.text import clamp, truncate

logger = get_logger(__name__)

_RUBRIC_WEIGHTS = {
    "relevance": 0.20,
    "depth": 0.20,
    "structure": 0.15,
    "evidence": 0.20,
    "communication": 0.10,
    "role_fit": 0.15,
}
_METRIC_RE = re.compile(r"\b\d+(?:\.\d+)?\s*(?:%|x|ms|s|k|m|hrs?|hours?|users?|requests?|days?|weeks?)\b", re.I)
_STAR_MARKERS = (
    "situation",
    "task",
    "action",
    "result",
    "because",
    "so that",
    "impact",
    "led",
    "built",
    "migrated",
    "reduced",
    "increased",
    "owned",
)


class _EvaluationDraft(ResponseModel):
    """Schema handed to the model for one answer."""

    scores: EvaluationScores = Field(default_factory=EvaluationScores)
    strengths: list[str] = Field(default_factory=list)
    improvements: list[str] = Field(default_factory=list)
    red_flags: list[str] = Field(default_factory=list)
    missing_signals: list[str] = Field(default_factory=list)
    ideal_outline: list[str] = Field(default_factory=list, description="Bullet skeleton of a 9/10 answer.")
    coaching_tip: str = ""
    should_follow_up: bool = Field(default=False, description="True when a probe would materially improve evidence.")
    follow_up_reason: str | None = None


class EvaluatorAgent(BaseAgent):
    name = AgentName.EVALUATOR.value
    title = "Interview Evaluator Agent"
    description = (
        "Grades every answer against a six-dimension rubric, identifies missing "
        "signals and produces coaching that is specific to the question asked."
    )
    skills = (
        "rubric-based scoring",
        "evidence assessment",
        "coaching feedback",
        "red-flag detection",
    )
    stage = "interview"
    temperature = 0.15
    system_prompt = """
You are a calibrated interview evaluator. You score answers against the rubric,
not against how confident the candidate sounds. You reward concrete evidence,
personal ownership and explicit trade-offs. You penalise generic claims, invented
metrics, blame-shifting and unanswered questions. Feedback must name the exact
missing element and how to supply it.
""".strip()

    async def evaluate(
        self,
        *,
        question: InterviewQuestion,
        answer: str,
        session: InterviewSession,
        difficulty: Difficulty | None = None,
    ) -> AnswerEvaluation:
        level = difficulty or session.difficulty
        prompt = f"""
Evaluate this interview answer.

Role: {session.role} at {session.company or "the company"} ({level.value})
Round: {question.round.value.replace("_", " ")}
Question: {question.question}
Intent: {question.intent}
Expected signals:
{prompt_list(question.expected_signals, empty="None specified.", max_items=8)}

Candidate answer:
{truncate(answer, 6000)}

Scoring rubric (0-10 each):
- relevance: does it answer the question asked?
- depth: technical or situational depth appropriate to {level.value}.
- structure: clarity and organisation (STAR or equivalent).
- evidence: concrete examples, metrics and verifiable outcomes.
- communication: concise, audience-appropriate, no filler.
- role_fit: signals expected at this seniority (scope, ownership, judgement).

Rules:
- Do not reward length. A short, precise answer can score 9.
- Do not invent facts the candidate did not say.
- red_flags only for real problems (contradictions, blame-shifting, unsafe practice,
  fabricated specifics). Empty list is normal.
- missing_signals: expected signals the answer failed to cover.
- ideal_outline: 3-5 bullets, not a full script.
- should_follow_up: true only when a specific probe would change the assessment.
"""
        result = None
        draft: _EvaluationDraft
        try:
            result = await self.think(_EvaluationDraft, user=prompt)
            draft = result.value
        except LLMOutputError as exc:
            logger.warning(
                "evaluator_output_invalid",
                extra={"agent": self.name, "error": exc.message},
            )
            draft = _heuristic_draft(question, answer)

        # Handle case where model returns flat structure instead of nested scores
        draft = _normalize_evaluation_draft(draft)

        scores = _clamp_scores(draft.scores)
        overall = _overall_score(scores, draft.red_flags, draft.missing_signals)
        verdict = _verdict(overall)

        evaluation = AnswerEvaluation(
            question_id=question.id,
            overall_score=overall,
            scores=scores,
            strengths=_clean(draft.strengths)[:6],
            improvements=_clean(draft.improvements)[:6],
            red_flags=_clean(draft.red_flags)[:4],
            missing_signals=_clean(draft.missing_signals)[:6],
            verdict=verdict,
            ideal_outline=_clean(draft.ideal_outline)[:6],
            coaching_tip=draft.coaching_tip.strip() or "Quantify the outcome and state what you personally decided.",
            should_follow_up=draft.should_follow_up or overall < 62,
            follow_up_reason=draft.follow_up_reason,
            model=result.model if result else None,
        )

        await self.remember(
            session.session_id,
            (
                f"Answer graded {overall:.0f}/100 ({verdict}) in the "
                f"{question.round.value} round. Weakest signals: "
                f"{', '.join(evaluation.missing_signals[:3]) or 'none'}."
            ),
            kind=MemoryKind.EVALUATION,
            importance=0.5,
            metadata={
                "interview_id": session.interview_id,
                "question_id": question.id,
                "score": overall,
            },
        )
        return evaluation


def _clamp_scores(scores: EvaluationScores) -> EvaluationScores:
    return EvaluationScores(**{name: round(clamp(getattr(scores, name), 0, 10), 1) for name in _RUBRIC_WEIGHTS})


def _overall_score(scores: EvaluationScores, red_flags: list[str], missing_signals: list[str]) -> float:
    weighted = sum(getattr(scores, name) * weight for name, weight in _RUBRIC_WEIGHTS.items())
    total = weighted * 10
    total -= 4.0 * len(_clean(red_flags))
    total -= 1.5 * len(_clean(missing_signals))
    return round(clamp(total, 0, 100), 1)


def _verdict(score: float) -> str:
    if score >= 80:
        return "strong"
    if score >= 62:
        return "adequate"
    if score >= 45:
        return "weak"
    return "failing"


def _clean(values: list[str]) -> list[str]:
    return [value.strip() for value in values if value and value.strip()]


def _heuristic_draft(question: InterviewQuestion, answer: str) -> _EvaluationDraft:
    """Deterministic rubric used when the model returns unusable JSON."""
    text = answer.strip()
    lowered = text.lower()
    words = text.split()
    word_count = len(words)
    markers = sum(1 for marker in _STAR_MARKERS if marker in lowered)
    metrics = len(_METRIC_RE.findall(text))
    expected_hits = sum(
        1
        for signal in question.expected_signals
        if signal.lower().split()[:1] and signal.lower().split()[0].strip(".,:;") in lowered
    )

    relevance = clamp(4.5 + min(3, expected_hits) + (0.5 if word_count >= 25 else 0), 0, 10)
    depth = clamp(3.5 + min(3, markers) + (1.0 if word_count >= 120 else 0), 0, 10)
    structure = clamp(3.5 + min(3, markers) + (1.0 if 40 <= word_count <= 400 else 0), 0, 10)
    evidence = clamp(3.0 + min(4, metrics) + (1.0 if "result" in lowered else 0), 0, 10)
    communication = clamp(4.5 + (1.0 if 30 <= word_count <= 300 else 0), 0, 10)
    role_fit = clamp(4.0 + min(3, expected_hits) + (1.0 if word_count >= 80 else 0), 0, 10)

    scores = EvaluationScores(
        relevance=round(relevance, 1),
        depth=round(depth, 1),
        structure=round(structure, 1),
        evidence=round(evidence, 1),
        communication=round(communication, 1),
        role_fit=round(role_fit, 1),
    )
    missing = [
        signal
        for signal in question.expected_signals
        if signal.lower().split()[:1] and signal.lower().split()[0].strip(".,:;") not in lowered
    ][:4]
    improvements: list[str] = []
    if not metrics:
        improvements.append("Add a measurable outcome (latency, revenue, adoption, time saved).")
    if word_count < 40:
        improvements.append("Expand the answer with a specific situation and your actions.")
    if markers < 2:
        improvements.append("Use a STAR structure: situation, action, result.")
    if not improvements:
        improvements.append("Tighten the answer to the single decision that mattered most.")

    overall = _overall_score(scores, [], missing)
    return _EvaluationDraft(
        scores=scores,
        strengths=["Direct answer"] if word_count >= 20 else [],
        improvements=improvements,
        red_flags=[],
        missing_signals=missing,
        ideal_outline=[
            "State the situation and the constraint in one sentence.",
            "Describe the decision you personally owned and the alternatives.",
            "Give the measurable result and the trade-off accepted.",
        ],
        coaching_tip="Lead with the outcome, then explain the decision that produced it.",
        should_follow_up=overall < 62,
        follow_up_reason="Answer lacked concrete evidence." if overall < 62 else None,
    )


def _normalize_evaluation_draft(draft: _EvaluationDraft) -> _EvaluationDraft:
    """Normalize evaluation draft to handle both nested and flat model outputs.

    Some models return scores at the top level instead of nested under 'scores'.
    This function normalizes both formats to the expected _EvaluationDraft structure.
    """
    # Check if scores are at the top level (flat format)
    if hasattr(draft, 'relevance') and not hasattr(draft, 'scores'):
        # Convert flat format to nested format
        scores = EvaluationScores(
            relevance=getattr(draft, 'relevance', 5.0),
            depth=getattr(draft, 'depth', 5.0),
            structure=getattr(draft, 'structure', 5.0),
            evidence=getattr(draft, 'evidence', 5.0),
            communication=getattr(draft, 'communication', 5.0),
            role_fit=getattr(draft, 'role_fit', 5.0),
        )
        # Create a new draft with normalized structure
        normalized = _EvaluationDraft(
            scores=scores,
            strengths=getattr(draft, 'strengths', []),
            improvements=getattr(draft, 'improvements', []),
            red_flags=getattr(draft, 'red_flags', []),
            missing_signals=getattr(draft, 'missing_signals', []),
            ideal_outline=getattr(draft, 'ideal_outline', []),
            coaching_tip=getattr(draft, 'coaching_tip', ''),
            should_follow_up=getattr(draft, 'should_follow_up', False),
            follow_up_reason=getattr(draft, 'follow_up_reason', None),
        )
        return normalized

    # Already in correct format
    return draft


__all__ = ["EvaluatorAgent", "_EvaluationDraft"]
