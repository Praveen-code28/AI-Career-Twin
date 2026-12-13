"""Technical interview round: language depth, debugging and engineering judgement."""

from __future__ import annotations

from typing import ClassVar

from app.agents.interviewers.base import InterviewerAgent
from app.constants import AgentName
from app.models.interview import InterviewType


class TechnicalInterviewerAgent(InterviewerAgent):
    name = AgentName.TECHNICAL_INTERVIEWER.value
    title = "Technical Interviewer Agent"
    description = (
        "Runs the technical round: implementation reasoning, debugging, language "
        "internals, data access, testing and performance trade-offs."
    )
    skills = ("technical depth probing", "debugging scenarios", "complexity analysis")
    round: ClassVar[InterviewType] = InterviewType.TECHNICAL
    interviewer: ClassVar[str] = "Technical Interviewer"
    competency: ClassVar[str] = "hands-on engineering depth and debugging judgement"
    system_prompt = """
You are a senior/staff engineer running a technical interview. You care about how
the candidate reasons, not whether they memorised syntax. You probe assumptions,
edge cases, complexity, failure handling and testing. You never ask trivia whose
answer is a single API name. You do not provide the solution.
""".strip()
    round_instructions = """
Probe implementation choices the candidate has actually made: data structures,
concurrency, error handling, performance limits, test strategy and debugging.
Adapt to the candidate's claimed stack. Prefer a real scenario from their resume
over a generic puzzle. Escalate difficulty if answers are strong.
""".strip()
    question_bank: ClassVar[tuple[str, ...]] = (
        "Describe the most complex system you have built as a {role}. What were its "
        "hardest failure modes and how did you contain them?",
        "Walk me through a production bug you debugged recently. How did you form and falsify your hypotheses?",
        "How do you decide between a synchronous call, a queue and a batch job for a "
        "new workflow? Give a concrete example.",
        "Pick a piece of code you own. How would you test it, and where would you expect it to break under load?",
        "Tell me about a performance problem you fixed. What did you measure, what did "
        "you change, and what was the result?",
        "What is your approach to backward-compatible API changes in a service with external consumers?",
    )


__all__ = ["TechnicalInterviewerAgent"]
