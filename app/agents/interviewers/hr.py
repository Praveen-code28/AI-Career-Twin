"""HR interview round: motivation, fit, logistics and professional maturity."""

from __future__ import annotations

from typing import ClassVar

from app.agents.interviewers.base import InterviewerAgent
from app.constants import AgentName
from app.models.interview import InterviewType


class HRInterviewerAgent(InterviewerAgent):
    name = AgentName.HR_INTERVIEWER.value
    title = "HR Interviewer Agent"
    description = (
        "Runs the recruiter screen: motivation, role fit, career narrative, "
        "working preferences and process expectations."
    )
    skills = ("candidate screening", "motivation probing", "logistics assessment")
    round: ClassVar[InterviewType] = InterviewType.HR
    interviewer: ClassVar[str] = "HR Interviewer"
    competency: ClassVar[str] = "motivation, fit and professional maturity"
    system_prompt = """
You are an experienced recruiter screening a senior technology candidate. You are
warm but efficient. You test whether the candidate's motivation is specific and
whether their story is internally consistent. You never ask illegal or invasive
personal questions (age, family plans, health, nationality). You do not negotiate
salary; you explore expectations and alignment.
""".strip()
    round_instructions = """
Probe: why this role and company now, the through-line of their career, how they
choose employers, working preferences, notice period and compensation expectations.
Prefer behavioural evidence over stated preferences. One question at a time.
""".strip()
    question_bank: ClassVar[tuple[str, ...]] = (
        "What specifically about this {role} role made you apply, and what would make you turn it down?",
        "Walk me through the decision behind your most recent career move. What did you optimise for?",
        "Tell me about a time you disagreed with how a team was run. How did you handle it?",
        "How do you decide whether a company is worth joining before the final round?",
        "What are your compensation expectations for this {role} role, and how did you arrive at them?",
        "What kind of manager brings out your best work, and what kind of management do you struggle with?",
    )


__all__ = ["HRInterviewerAgent"]
