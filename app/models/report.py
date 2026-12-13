"""Final report contracts.

The report is a *view* over persisted session artefacts; it never fabricates
data for stages the candidate did not run. Missing stages are reported as
``status="missing"`` rather than silently omitted.
"""

from __future__ import annotations

from datetime import datetime

from pydantic import Field

from app.models.common import (
    HireRecommendation,
    ReadinessLevel,
    ResponseModel,
    Score100,
)


class ReportSection(ResponseModel):
    id: str
    title: str
    status: str = Field(default="available", description="available or missing.")
    score: Score100 | None = None
    summary: str = ""
    highlights: list[str] = Field(default_factory=list)
    missing_reason: str | None = None


class ScoreSummary(ResponseModel):
    name: str
    score: Score100


class FinalReport(ResponseModel):
    report_id: str
    session_id: str
    candidate_name: str = "Candidate"
    target_role: str | None = None
    generated_at: datetime
    executive_summary: str = ""
    overall_readiness: Score100 = 0
    readiness_level: ReadinessLevel = ReadinessLevel.EXPLORING
    scores: list[ScoreSummary] = Field(default_factory=list)
    sections: list[ReportSection] = Field(default_factory=list)
    strengths: list[str] = Field(default_factory=list)
    gaps: list[str] = Field(default_factory=list)
    top_actions: list[str] = Field(default_factory=list)
    hire_recommendation: HireRecommendation | None = None
    model: str | None = None


__all__ = ["FinalReport", "ReportSection", "ScoreSummary"]
