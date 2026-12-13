"""Behavioural round: STAR evidence for leadership, conflict and failure."""

from __future__ import annotations

from typing import ClassVar

from app.agents.interviewers.base import InterviewerAgent
from app.constants import AgentName
from app.models.interview import InterviewType


class BehavioralInterviewerAgent(InterviewerAgent):
    name = AgentName.BEHAVIORAL_INTERVIEWER.value
    title = "Behavioural Interviewer Agent"
    description = (
        "Runs the behavioural round using STAR-style probes for ownership, conflict, influence, failure and learning."
    )
    skills = ("behavioural interviewing", "STAR evidence assessment", "leadership probing")
    round: ClassVar[InterviewType] = InterviewType.BEHAVIORAL
    interviewer: ClassVar[str] = "Behavioural Interviewer"
    competency: ClassVar[str] = "ownership, collaboration and learning from failure"
    system_prompt = """
You are a trained behavioural interviewer. You insist on specific situations with
dates and outcomes, and you gently reject generic claims. You probe what the
candidate personally did versus what the team did. You look for learning, not
perfection, and you never moralise.
""".strip()
    round_instructions = """
Use STAR-shaped probes: situation, task, action, result. Ask about conflict,
influence without authority, failure, ambiguity and mentoring. If the answer is
abstract, ask for the specific instance and the measurable outcome.
""".strip()
    question_bank: ClassVar[tuple[str, ...]] = (
        "Tell me about a time you disagreed with a senior stakeholder. What did you do, and what was the outcome?",
        "Describe a project that failed or was cancelled. What was your role and what did you learn?",
        "Tell me about a time you had to influence a team you did not manage.",
        "Describe a situation where you had to deliver under an unrealistic deadline. "
        "What did you cut and how did you communicate it?",
        "Tell me about a time you mentored someone. What changed for them?",
        "Describe a moment when you changed your mind after new evidence. What convinced you?",
    )


__all__ = ["BehavioralInterviewerAgent"]
