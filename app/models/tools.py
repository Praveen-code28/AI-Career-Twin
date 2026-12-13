"""Contracts produced by tools (kept separate from agent output models)."""

from __future__ import annotations

from datetime import datetime

from pydantic import Field

from app.models.common import ResponseModel, Score10
from app.models.resume import SkillCategory, SkillLevel


class ParsedDocument(ResponseModel):
    """Normalised text extracted from an uploaded resume."""

    text: str
    source_type: str = Field(default="text", description="pdf, docx, text or markdown.")
    filename: str | None = None
    word_count: int = Field(default=0, ge=0)
    page_count: int | None = Field(default=None, ge=0)
    warnings: list[str] = Field(default_factory=list)


class DetectedSkill(ResponseModel):
    name: str
    category: SkillCategory = SkillCategory.TOOLING
    mentions: int = Field(default=1, ge=1)
    demand: Score10 = Field(default=5.0)
    evidence: str = ""


class SkillDetection(ResponseModel):
    skills: list[DetectedSkill] = Field(default_factory=list)
    unknown_terms: list[str] = Field(default_factory=list)
    text_length: int = Field(default=0, ge=0)


class RoleSkillRequirement(ResponseModel):
    skill: str
    required_level: SkillLevel = SkillLevel.ADVANCED
    weight: float = Field(default=1.0, ge=0.5, le=3.0)
    alternatives: list[str] = Field(
        default_factory=list,
        description="Equivalent skills that satisfy this requirement (e.g. Java for Python).",
    )
    rationale: str = ""


class RoleRequirements(ResponseModel):
    """Normalised role expectations used for deterministic gap analysis."""

    role: str
    canonical_role: str
    seniority: str = "mid"
    min_years: float = Field(default=0.0, ge=0)
    required: list[RoleSkillRequirement] = Field(default_factory=list)
    keywords: list[str] = Field(default_factory=list)
    confidence: float = Field(default=0.6, ge=0, le=1)
    alternatives: list[str] = Field(default_factory=list)
    notes: list[str] = Field(default_factory=list)


class MarketOutlook(ResponseModel):
    role: str
    demand: str = Field(default="moderate", description="low, moderate, high or very_high.")
    salary_band: str | None = None
    hiring_bar: str = ""
    notes: list[str] = Field(default_factory=list)
    is_heuristic: bool = True


class TrendSignal(ResponseModel):
    """A curated, external signal used to ground trend reasoning."""

    name: str
    category: str = Field(default="technology")
    horizon: str = Field(default="12-24 months")
    adoption: str = Field(default="early")
    impact_score: Score10 = Field(default=6.0)
    relevance: float = Field(default=0.5, ge=0, le=1)
    role_impact: str = ""
    evidence: list[str] = Field(default_factory=list)


class TrendSignalSet(ResponseModel):
    domain: str
    signals: list[TrendSignal] = Field(default_factory=list)
    notes: list[str] = Field(default_factory=list)


class CompanyPatternHint(ResponseModel):
    round_name: str
    focus: str
    likely_format: str = "conversation"
    duration_minutes: int = Field(default=45, ge=10, le=240)


class CompanyResearch(ResponseModel):
    """Prior knowledge about a company, explicitly marked as grounded or inferred."""

    name: str
    industry: str = ""
    size_band: str = Field(default="unknown", description="startup, scaleup, enterprise or unknown.")
    product_focus: str = ""
    culture_values: list[str] = Field(default_factory=list)
    tech_stack: list[str] = Field(default_factory=list)
    interview_style: str = "mixed"
    patterns: list[CompanyPatternHint] = Field(default_factory=list)
    signals: list[str] = Field(default_factory=list)
    is_grounded: bool = False
    confidence: float = Field(default=0.4, ge=0, le=1)
    notes: list[str] = Field(default_factory=list)


class MemoryHit(ResponseModel):
    agent: str
    kind: str
    content: str
    importance: float = Field(default=0.5, ge=0, le=1)
    created_at: datetime


class MemoryRecall(ResponseModel):
    query: str
    hits: list[MemoryHit] = Field(default_factory=list)


__all__ = [
    "CompanyPatternHint",
    "CompanyResearch",
    "DetectedSkill",
    "MarketOutlook",
    "MemoryHit",
    "MemoryRecall",
    "ParsedDocument",
    "RoleRequirements",
    "RoleSkillRequirement",
    "SkillDetection",
    "TrendSignal",
    "TrendSignalSet",
]
