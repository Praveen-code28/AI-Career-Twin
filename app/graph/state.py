"""Graph workflow state definitions.

Every state value is JSON-native. LangGraph checkpoints each value with msgpack,
and keeping plain dicts/lists avoids serialisation surprises across library
versions. Pydantic models are validated only at node boundaries.
"""

from __future__ import annotations

import operator
from typing import Annotated, Any, TypedDict

Json = dict[str, Any]


class ResumeState(TypedDict, total=False):
    session_id: str
    resume_id: str
    text: str | None
    content_base64: str | None
    filename: str | None
    content_type: str | None
    target_role: str | None
    parsed: Json | None
    analysis: Json | None
    warnings: Annotated[list[str], operator.add]
    model: str | None


class CareerState(TypedDict, total=False):
    session_id: str
    resume_id: str | None
    target_role: str
    industry: str | None
    job_description: str | None
    include_trends: bool
    resume: Json | None
    trends: Json | None
    career_twin: Json | None
    warnings: Annotated[list[str], operator.add]
    model: str | None


class CompanyState(TypedDict, total=False):
    session_id: str
    company: str
    role: str
    industry: str | None
    job_description: str | None
    resume: Json | None
    analysis: Json | None
    warnings: Annotated[list[str], operator.add]
    model: str | None


class ProjectState(TypedDict, total=False):
    session_id: str
    repositories: list[str]
    repository: str
    target_role: str | None
    audits: Annotated[list[Json], operator.add]
    warnings: Annotated[list[str], operator.add]
    models: Annotated[list[str], operator.add]
    portfolio: Json | None


class RoadmapState(TypedDict, total=False):
    session_id: str
    target_role: str | None
    horizon_weeks: int
    hours_per_week: int
    focus_areas: list[str]
    career_twin: Json | None
    scorecard: Json | None
    trends: Json | None
    roadmap: Json | None
    feedback: list[str]
    attempts: int
    warnings: list[str]
    model: str | None


class ReportState(TypedDict, total=False):
    session_id: str
    report: Json | None
    warnings: list[str]
    model: str | None


class InterviewState(TypedDict, total=False):
    # Inputs supplied per request.
    session_id: str
    interview_id: str
    action: str
    answer: str
    end_interview: bool
    role: str
    company: str | None
    interview_type: str
    mode: str
    difficulty: str
    requested_rounds: list[str]
    max_questions: int
    adversarial_enabled: bool
    focus_areas: list[str]
    candidate_context: str

    # Durable session state.
    session: Json | None
    rounds_plan: list[Json]
    turns: list[Json]
    current_question: Json | None
    current_round: str | None
    forced_question: Json | None
    evaluation: Json | None
    next_question: Json | None
    scorecard: Json | None
    progress: Json | None
    next_step: str
    complete: bool
    warnings: list[str]
    model: str | None


__all__ = [
    "CareerState",
    "CompanyState",
    "InterviewState",
    "Json",
    "ProjectState",
    "ReportState",
    "ResumeState",
    "RoadmapState",
]
