"""Learning roadmap contracts."""

from __future__ import annotations

from datetime import datetime

from pydantic import Field

from app.models.common import Resource, ResponseModel


class RoadmapPhase(ResponseModel):
    """A time-boxed block of focused work."""

    order: int = Field(default=1, ge=1, le=12)
    name: str
    focus: str = Field(default="", description="The capability being built.")
    duration_weeks: int = Field(default=2, ge=1, le=52)
    objectives: list[str] = Field(default_factory=list, description="Outcome-oriented goals.")
    skills: list[str] = Field(default_factory=list)
    projects: list[str] = Field(default_factory=list, description="Portfolio artefacts to produce.")
    resources: list[Resource] = Field(default_factory=list)
    success_metrics: list[str] = Field(default_factory=list)
    estimated_hours: int = Field(default=0, ge=0)


class Milestone(ResponseModel):
    week: int = Field(ge=1, le=104)
    title: str
    outcome: str = Field(default="", description="What is demonstrably true once reached.")


class Roadmap(ResponseModel):
    roadmap_id: str
    target_role: str
    horizon_weeks: int = Field(default=12, ge=1, le=104)
    hours_per_week: int = Field(default=8, ge=1, le=60)
    phases: list[RoadmapPhase] = Field(default_factory=list)
    milestones: list[Milestone] = Field(default_factory=list)
    quick_wins: list[str] = Field(default_factory=list, description="High-leverage tasks for week one.")
    total_hours: int = Field(default=0, ge=0)
    assumptions: list[str] = Field(default_factory=list)
    rationale: str = ""
    generated_at: datetime | None = None
    model: str | None = None


__all__ = ["Milestone", "Roadmap", "RoadmapPhase"]
