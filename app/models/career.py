"""Career Twin and Future Trends contracts."""

from __future__ import annotations

from datetime import datetime

from pydantic import Field

from app.models.common import (
    Evidence,
    Priority,
    ReadinessLevel,
    ResponseModel,
    Score10,
    Score100,
    Severity,
)
from app.models.resume import SkillLevel


class SkillGap(ResponseModel):
    """Difference between the candidate's level and the role requirement."""

    skill: str
    category: str = Field(default="general")
    current_level: SkillLevel = SkillLevel.BEGINNER
    required_level: SkillLevel = SkillLevel.ADVANCED
    gap: float = Field(default=1.0, ge=0, le=3, description="Level difference from 0 to 3.")
    priority: Priority = Priority.MEDIUM
    market_demand: Score10 = Field(default=5.0, description="How in-demand the skill is.")
    rationale: str = ""
    evidence: str | None = Field(default=None, description="Resume evidence for the current level.")


class TrajectoryPoint(ResponseModel):
    """Predicted role and compensation trajectory at a horizon."""

    horizon_months: int = Field(ge=1, le=120)
    titles: list[str] = Field(default_factory=list)
    scope: str = Field(default="", description="Expected ownership and scope at this stage.")
    rationale: str = ""
    confidence: float = Field(default=0.6, ge=0, le=1)


class CareerTrajectory(ResponseModel):
    points: list[TrajectoryPoint] = Field(default_factory=list)
    summary: str = ""
    alternative_paths: list[str] = Field(default_factory=list)


class SkillRecommendation(ResponseModel):
    skill: str
    priority: Priority = Priority.MEDIUM
    why: str = ""
    quick_win: bool = Field(default=False)
    estimated_hours: int = Field(default=20, ge=0, le=1000)
    target_level: SkillLevel = SkillLevel.ADVANCED


class CareerTwin(ResponseModel):
    """The candidate's simulated professional double against a target role."""

    career_twin_id: str
    target_role: str
    industry: str | None = None
    match_score: Score100 = Field(default=50, description="Overall role fit out of 100.")
    readiness: ReadinessLevel = ReadinessLevel.EXPLORING
    experience_years: float = Field(default=0.0, ge=0, le=60)
    strengths: list[str] = Field(default_factory=list)
    gaps: list[SkillGap] = Field(default_factory=list)
    recommendations: list[SkillRecommendation] = Field(default_factory=list)
    trajectory: CareerTrajectory = Field(default_factory=CareerTrajectory)
    differentiators: list[str] = Field(default_factory=list)
    risks: list[str] = Field(default_factory=list)
    summary: str = ""
    evidence: list[Evidence] = Field(default_factory=list)
    generated_at: datetime | None = None
    model: str | None = None


class TrendInsight(ResponseModel):
    """A forward-looking technology or industry signal."""

    technology: str
    category: str = Field(default="technology", description="technology, practice or market.")
    horizon: str = Field(default="12-24 months", description="Expected time to mainstream impact.")
    adoption_stage: str = Field(default="early", description="emerging, early, growing or mainstream.")
    impact_on_role: str = Field(default="", description="Concrete effect on the target role.")
    impact_score: Score10 = Field(default=7.0, description="Magnitude of impact out of 10.")
    confidence: float = Field(default=0.65, ge=0, le=1)
    evidence: list[str] = Field(default_factory=list, description="Signals supporting the trend.")


class FutureTrends(ResponseModel):
    domain: str
    trends: list[TrendInsight] = Field(default_factory=list)
    emerging_skills: list[str] = Field(default_factory=list)
    declining_skills: list[str] = Field(default_factory=list)
    risks: list[str] = Field(default_factory=list)
    opportunities: list[str] = Field(default_factory=list)
    summary: str = ""
    confidence: float = Field(default=0.6, ge=0, le=1)
    model: str | None = None


class GapAnalysis(ResponseModel):
    """Deterministic gap computation before the LLM adds judgement."""

    target_role: str
    required_skills: list[str] = Field(default_factory=list)
    matched_skills: list[str] = Field(default_factory=list)
    missing_skills: list[str] = Field(default_factory=list)
    gaps: list[SkillGap] = Field(default_factory=list)
    coverage_ratio: float = Field(default=0.0, ge=0, le=1)
    base_match_score: Score100 = 0
    seniority_gap: str | None = None
    notes: list[str] = Field(default_factory=list)


class MarketSignal(ResponseModel):
    """Deterministic market context for the target role."""

    role: str
    demand_outlook: Severity = Severity.MEDIUM
    salary_band: str | None = None
    hiring_bar: str = ""
    notes: list[str] = Field(default_factory=list)


__all__ = [
    "CareerTrajectory",
    "CareerTwin",
    "FutureTrends",
    "GapAnalysis",
    "MarketSignal",
    "SkillGap",
    "SkillRecommendation",
    "TrajectoryPoint",
    "TrendInsight",
]
