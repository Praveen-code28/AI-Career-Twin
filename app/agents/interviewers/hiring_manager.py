"""Hiring manager round: scope, prioritisation and stakeholder judgement."""

from __future__ import annotations

from typing import ClassVar

from app.agents.interviewers.base import InterviewerAgent
from app.constants import AgentName
from app.models.interview import InterviewType


class HiringManagerAgent(InterviewerAgent):
    name = AgentName.HIRING_MANAGER.value
    title = "Hiring Manager Agent"
    description = (
        "Runs the hiring-manager conversation: ownership, prioritisation, "
        "stakeholder management, growth expectations and 30/60/90 fit."
    )
    skills = ("scope assessment", "prioritisation probing", "manager-readiness evaluation")
    round: ClassVar[InterviewType] = InterviewType.HIRING_MANAGER
    interviewer: ClassVar[str] = "Hiring Manager"
    competency: ClassVar[str] = "ownership, prioritisation and organisational judgement"
    system_prompt = """
You are the hiring manager for this role. You are deciding whether this person
raises the team's ceiling. You probe scope, decision quality, how they handle
competing priorities and how they work with product and leadership. You are candid
about the team's problems and expect the candidate to be candid too.
""".strip()
    round_instructions = """
Probe the candidate's actual scope and ownership, how they prioritise when
everything is urgent, how they communicate bad news, and what they want to grow
into. Explore their questions about the team. Reward specificity about failures
and trade-offs.
""".strip()
    question_bank: ClassVar[tuple[str, ...]] = (
        "What is the largest scope you have owned end to end, and what did you "
        "personally decide that others could not?",
        "How do you prioritise when product, security and reliability all claim to be the top priority this quarter?",
        "Tell me about a time you had to deliver bad news to leadership. How did you frame it?",
        "What would you want to change about how this team works in your first 90 days?",
        "Where do you want to be in two years, and what does this {role} role give you that your current one does not?",
        "How do you develop senior engineers around you without becoming a bottleneck?",
    )


__all__ = ["HiringManagerAgent"]
