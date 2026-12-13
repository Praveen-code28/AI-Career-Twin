"""Resume Intelligence contracts.

``ResumeAnalysis`` is produced by the Resume Intelligence Agent and persisted
as a session artefact. Every downstream agent reads it, so the schema is
intentionally explicit rather than free-form.
"""

from __future__ import annotations

from datetime import datetime
from enum import StrEnum

from pydantic import Field

from app.models.common import (
    Evidence,
    Issue,
    Recommendation,
    ResponseModel,
    Score100,
)


class SkillCategory(StrEnum):
    LANGUAGE = "language"
    FRAMEWORK = "framework"
    DATA = "data"
    DATABASE = "database"
    CLOUD = "cloud"
    DEVOPS = "devops"
    ML = "machine_learning"
    TOOLING = "tooling"
    ARCHITECTURE = "architecture"
    SOFT = "soft_skill"
    DOMAIN = "domain"


class SkillLevel(StrEnum):
    BEGINNER = "beginner"
    INTERMEDIATE = "intermediate"
    ADVANCED = "advanced"
    EXPERT = "expert"


class ContactInfo(ResponseModel):
    name: str | None = None
    email: str | None = None
    phone: str | None = None
    location: str | None = None
    linkedin: str | None = None
    github: str | None = None
    website: str | None = None


class Skill(ResponseModel):
    name: str = Field(description="Canonical skill name, e.g. 'Python' or 'Kubernetes'.")
    category: SkillCategory = Field(default=SkillCategory.TOOLING)
    level: SkillLevel = Field(default=SkillLevel.INTERMEDIATE)
    years: float | None = Field(default=None, ge=0, le=50, description="Years of hands-on use.")
    evidence: str = Field(default="", description="Resume sentence that proves the skill.")
    confidence: float = Field(default=0.7, ge=0, le=1)


class ExperienceEntry(ResponseModel):
    company: str
    title: str
    start_date: str | None = Field(default=None, description="ISO-ish date or year.")
    end_date: str | None = Field(default=None, description="ISO-ish date, year or 'Present'.")
    duration_months: int | None = Field(default=None, ge=0, le=600)
    location: str | None = None
    highlights: list[str] = Field(default_factory=list, description="Impact-oriented bullet points.")
    technologies: list[str] = Field(default_factory=list)
    is_leadership: bool = Field(default=False, description="Managed people or owned a function.")


class EducationEntry(ResponseModel):
    institution: str
    degree: str | None = None
    field_of_study: str | None = None
    start_date: str | None = None
    end_date: str | None = None
    grade: str | None = None


class ProjectEntry(ResponseModel):
    name: str
    role: str | None = None
    description: str = ""
    technologies: list[str] = Field(default_factory=list)
    url: str | None = None
    highlights: list[str] = Field(default_factory=list)
    impact: str | None = Field(default=None, description="Measurable outcome if stated.")


class Certification(ResponseModel):
    name: str
    issuer: str | None = None
    year: int | None = Field(default=None, ge=1970, le=2100)


class ResumeProfile(ResponseModel):
    """Structured, machine-readable view of a candidate's resume."""

    resume_id: str
    candidate_name: str = "Candidate"
    headline: str | None = Field(default=None, description="Professional headline or current title.")
    summary: str = Field(default="", description="Two-sentence professional summary.")
    contact: ContactInfo = Field(default_factory=ContactInfo)
    total_years_experience: float = Field(default=0.0, ge=0, le=60)
    seniority: str = Field(default="mid", description="junior, mid, senior, staff or principal.")
    skills: list[Skill] = Field(default_factory=list)
    experiences: list[ExperienceEntry] = Field(default_factory=list)
    education: list[EducationEntry] = Field(default_factory=list)
    projects: list[ProjectEntry] = Field(default_factory=list)
    certifications: list[Certification] = Field(default_factory=list)
    languages: list[str] = Field(default_factory=list)
    word_count: int = Field(default=0, ge=0)
    source_filename: str | None = None
    source_type: str = Field(default="text", description="pdf, docx, text or markdown.")
    parsed_at: datetime | None = None


class ATSSubscores(ResponseModel):
    keyword_coverage: Score100 = 0
    structure: Score100 = 0
    impact: Score100 = 0
    formatting: Score100 = 0
    readability: Score100 = 0


class ATSAnalysis(ResponseModel):
    """Deterministic Applicant Tracking System evaluation."""

    overall: Score100 = Field(default=0, description="Weighted ATS score out of 100.")
    subscores: ATSSubscores = Field(default_factory=ATSSubscores)
    matched_keywords: list[str] = Field(default_factory=list)
    missing_keywords: list[str] = Field(default_factory=list)
    issues: list[Issue] = Field(default_factory=list)
    verdict: str = Field(default="needs_work", description="pass, borderline or needs_work.")
    keyword_source: str = Field(default="generic", description="role, job_description or generic.")


class CategoryGroup(ResponseModel):
    """Skills grouped under one category (list form keeps JSON Schema simple)."""

    category: SkillCategory
    skills: list[str] = Field(default_factory=list)


class SkillInventory(ResponseModel):
    """Consolidated, de-duplicated skill view with leadership signals."""

    core_skills: list[Skill] = Field(default_factory=list)
    secondary_skills: list[Skill] = Field(default_factory=list)
    categories: list[CategoryGroup] = Field(default_factory=list)
    top_strengths: list[str] = Field(default_factory=list)
    leadership_signals: list[str] = Field(default_factory=list)
    domain_expertise: list[str] = Field(default_factory=list)


class ResumeAnalysis(ResponseModel):
    """Full output of the Resume Intelligence Agent."""

    resume: ResumeProfile
    ats: ATSAnalysis
    inventory: SkillInventory = Field(default_factory=SkillInventory)
    strengths: list[str] = Field(default_factory=list)
    risks: list[Recommendation] = Field(default_factory=list)
    recommended_roles: list[str] = Field(default_factory=list)
    evidence: list[Evidence] = Field(default_factory=list)
    summary: str = ""
    model: str | None = None


__all__ = [
    "ATSAnalysis",
    "ATSSubscores",
    "CategoryGroup",
    "Certification",
    "ContactInfo",
    "EducationEntry",
    "ExperienceEntry",
    "ProjectEntry",
    "ResumeAnalysis",
    "ResumeProfile",
    "Skill",
    "SkillCategory",
    "SkillInventory",
    "SkillLevel",
]
