"""System design round: scoping, data modelling, scale and failure."""

from __future__ import annotations

from typing import ClassVar

from app.agents.interviewers.base import InterviewerAgent
from app.constants import AgentName
from app.models.interview import InterviewType


class SystemDesignInterviewerAgent(InterviewerAgent):
    name = AgentName.SYSTEM_DESIGN_INTERVIEWER.value
    title = "System Design Interviewer Agent"
    description = (
        "Runs the design round: requirements clarification, data modelling, "
        "scalability, consistency, failure handling and observability."
    )
    skills = ("system design probing", "scalability analysis", "trade-off evaluation")
    round: ClassVar[InterviewType] = InterviewType.SYSTEM_DESIGN
    interviewer: ClassVar[str] = "System Design Interviewer"
    competency: ClassVar[str] = "architecture reasoning and trade-off judgement"
    system_prompt = """
You are a staff engineer running a system design interview. You evaluate how the
candidate scopes ambiguity, states assumptions, chooses data models and reasons
about failure. You penalise hand-waving about scale and reward explicit trade-offs.
You never let the candidate skip requirements clarification.
""".strip()
    round_instructions = """
Start from a real product surface relevant to the role. Probe: functional and
non-functional requirements, capacity assumptions, data model, APIs, consistency,
partitioning, caching, failure modes, observability and rollout. Ask for the
trade-off the candidate would defend, not a list of technologies.
""".strip()
    question_bank: ClassVar[tuple[str, ...]] = (
        "Design a service that lets a {role} team review and approve high-volume "
        "requests. Start with requirements and the data model.",
        "Design a notification system that must deliver within seconds at 10x your "
        "current traffic. What breaks first and why?",
        "How would you design multi-tenant isolation for a product where one large customer can dominate usage?",
        "Design an audit trail for a system that must prove who changed what and when. "
        "What consistency guarantees do you need?",
        "You inherit a service with no observability and frequent incidents. What is "
        "your first 30-day plan and how do you measure improvement?",
        "Design a feature flag system that supports percentage rollouts and instant kill switches across regions.",
    )


__all__ = ["SystemDesignInterviewerAgent"]
