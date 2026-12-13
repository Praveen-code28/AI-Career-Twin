"""Company Intelligence contracts."""

from __future__ import annotations

from pydantic import Field

from app.models.common import ResponseModel, Score10, Score100


class CompanyProfile(ResponseModel):
    name: str
    industry: str = ""
    size_band: str = Field(default="unknown", description="startup, scaleup, enterprise or unknown.")
    product_focus: str = ""
    culture_values: list[str] = Field(default_factory=list)
    tech_stack: list[str] = Field(default_factory=list)
    engineering_style: str = Field(default="", description="e.g. product-led, platform, research.")
    interview_style: str = Field(default="mixed", description="structured, mixed, bar-raiser, case.")
    notes: list[str] = Field(default_factory=list)
    is_grounded: bool = Field(default=False, description="True when sourced from verified data rather than inference.")


class InterviewPattern(ResponseModel):
    """One round in the company's typical interview loop."""

    round_name: str
    order: int = Field(default=1, ge=1, le=12)
    focus: str = ""
    likely_format: str = Field(default="conversation", description="e.g. live coding, take-home, case.")
    duration_minutes: int = Field(default=45, ge=10, le=240)
    topics: list[str] = Field(default_factory=list)
    evaluation_criteria: list[str] = Field(default_factory=list)
    preparation: list[str] = Field(default_factory=list)


class CompanyFit(ResponseModel):
    overall: Score100 = Field(default=50, description="Candidate-to-company fit out of 100.")
    culture: Score10 = Field(default=5.0)
    technical: Score10 = Field(default=5.0)
    domain: Score10 = Field(default=5.0)
    rationale: str = ""


class CompanyAnalysis(ResponseModel):
    """Full output of the Company Intelligence Agent."""

    company: CompanyProfile
    role: str
    fit: CompanyFit = Field(default_factory=CompanyFit)
    interview_patterns: list[InterviewPattern] = Field(default_factory=list)
    role_expectations: list[str] = Field(default_factory=list)
    preparation_plan: list[str] = Field(default_factory=list)
    questions_to_ask: list[str] = Field(default_factory=list)
    red_flags: list[str] = Field(default_factory=list)
    sources: list[str] = Field(default_factory=list)
    summary: str = ""
    model: str | None = None


__all__ = [
    "CompanyAnalysis",
    "CompanyFit",
    "CompanyProfile",
    "InterviewPattern",
]
