"""Versioned API contracts (``/api/v1``).

These are the stable shapes a separate frontend consumes. Domain models from
``app.models`` are reused as payloads so the API never exposes raw model text,
while these wrappers add transport concerns: session scoping, provider metadata
and the per-request cloud-consent flag.
"""

from __future__ import annotations

from datetime import datetime

from pydantic import Field, field_validator

from app.models.career import CareerTwin, FutureTrends
from app.models.common import RequestModel, ResponseMeta, ResponseModel
from app.models.company import CompanyAnalysis
from app.models.interview import (
    AnswerEvaluation,
    Difficulty,
    InterviewMode,
    InterviewProgress,
    InterviewQuestion,
    InterviewSession,
    InterviewType,
    Scorecard,
)
from app.models.project import PortfolioEvaluation
from app.models.report import FinalReport
from app.models.resume import ResumeAnalysis
from app.models.roadmap import Roadmap


class ConsentMixin(RequestModel):
    """Adds the cloud-processing opt-in to a request."""

    allow_cloud: bool | None = Field(
        default=None,
        description="Allow sending personal data to the cloud provider. Defaults to the server policy.",
    )


# -- authentication ---------------------------------------------------------
class RegisterRequest(RequestModel):
    email: str = Field(min_length=3, max_length=320)
    password: str = Field(min_length=8, max_length=128)
    full_name: str | None = Field(default=None, max_length=200)


class LoginRequest(RequestModel):
    email: str = Field(min_length=3, max_length=320)
    password: str = Field(min_length=1, max_length=128)


class UserOut(ResponseModel):
    id: str
    email: str
    full_name: str | None = None
    is_active: bool = True
    created_at: datetime


class TokenResponse(ResponseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int
    user: UserOut


class ProfileUpdate(RequestModel):
    headline: str | None = Field(default=None, max_length=240)
    location: str | None = Field(default=None, max_length=160)
    target_role: str | None = Field(default=None, max_length=160)
    years_experience: float | None = Field(default=None, ge=0, le=60)
    preferences: dict[str, object] | None = None


class ProfileOut(ResponseModel):
    user_id: str
    headline: str | None = None
    location: str | None = None
    target_role: str | None = None
    years_experience: float | None = None
    preferences: dict[str, object] = Field(default_factory=dict)
    default_session_id: str | None = None


# -- resume -----------------------------------------------------------------
class UploadResumeMeta(ResponseModel):
    filename: str | None = None
    content_type: str | None = None
    size_bytes: int = 0


class UploadResumeResponse(ResponseModel):
    session_id: str
    resume_id: str
    analysis: ResumeAnalysis
    upload: UploadResumeMeta
    meta: ResponseMeta


class AnalyzeResumeRequest(ConsentMixin):
    session_id: str | None = None
    resume_id: str | None = None
    text: str | None = Field(default=None, max_length=60_000, description="Raw resume text, if not stored yet.")
    job_description: str | None = Field(default=None, max_length=20_000)
    target_role: str | None = Field(default=None, max_length=120)


class AnalyzeResumeResponse(ResponseModel):
    session_id: str
    resume_id: str | None = None
    report: dict  # ATSAgentReport, imported lazily to avoid a schema cycle
    meta: ResponseMeta


# -- career twin & future skills -------------------------------------------
class GenerateTwinRequest(ConsentMixin):
    session_id: str | None = None
    resume_id: str | None = None
    target_role: str = Field(min_length=2, max_length=120)
    industry: str | None = Field(default=None, max_length=120)
    job_description: str | None = Field(default=None, max_length=20_000)
    include_trends: bool = True


class GenerateTwinResponse(ResponseModel):
    session_id: str
    career_twin: CareerTwin
    future_trends: FutureTrends | None = None
    meta: ResponseMeta


class FutureSkillsRequest(ConsentMixin):
    session_id: str | None = None
    target_role: str = Field(min_length=2, max_length=120)
    focus_areas: list[str] = Field(default_factory=list, max_length=10)


class FutureSkillsResponse(ResponseModel):
    session_id: str
    trends: FutureTrends
    meta: ResponseMeta


# -- company & projects -----------------------------------------------------
class CompanyMatchRequest(ConsentMixin):
    session_id: str | None = None
    company: str = Field(min_length=1, max_length=160)
    role: str = Field(min_length=2, max_length=160)
    industry: str | None = Field(default=None, max_length=120)
    job_description: str | None = Field(default=None, max_length=20_000)


class CompanyMatchResponse(ResponseModel):
    session_id: str
    analysis: CompanyAnalysis
    meta: ResponseMeta


class ProjectAuditRequest(ConsentMixin):
    session_id: str | None = None
    repositories: list[str] = Field(min_length=1, max_length=8)
    target_role: str | None = Field(default=None, max_length=120)

    @field_validator("repositories")
    @classmethod
    def _dedupe(cls, value: list[str]) -> list[str]:
        import re

        seen: set[str] = set()
        unique: list[str] = []
        for repo in value:
            cleaned = repo.strip()
            key = re.sub(r"^https?://(?:www\.)?github\.com/", "", cleaned.lower()).rstrip("/")
            key = key.removesuffix(".git")
            if key and key not in seen:
                seen.add(key)
                unique.append(cleaned)
        if not unique:
            raise ValueError("At least one repository is required.")
        return unique


class ProjectAuditResponse(ResponseModel):
    session_id: str
    portfolio: PortfolioEvaluation
    meta: ResponseMeta


# -- interviews -------------------------------------------------------------
class StartInterviewRequest(ConsentMixin):
    session_id: str | None = None
    role: str = Field(min_length=2, max_length=160)
    company: str | None = Field(default=None, max_length=160)
    interview_type: InterviewType = InterviewType.TECHNICAL
    mode: InterviewMode = InterviewMode.QUICK
    difficulty: Difficulty = Difficulty.MID
    rounds: list[InterviewType] | None = Field(default=None, max_length=8)
    max_questions: int | None = Field(default=None, ge=3, le=30)
    adversarial_enabled: bool = True
    focus_areas: list[str] = Field(default_factory=list, max_length=10)


class StartInterviewResponse(ResponseModel):
    session_id: str
    interview_id: str
    question: InterviewQuestion
    session: InterviewSession
    progress: InterviewProgress
    meta: ResponseMeta


class EvaluateAnswerRequest(ConsentMixin):
    session_id: str | None = None
    interview_id: str = Field(min_length=3, max_length=120)
    answer: str = Field(min_length=1, max_length=20_000)
    end_interview: bool = False


class EvaluateAnswerResponse(ResponseModel):
    session_id: str
    interview_id: str
    evaluation: AnswerEvaluation
    next_question: InterviewQuestion | None = None
    progress: InterviewProgress
    session: InterviewSession
    scorecard: Scorecard | None = None
    complete: bool = False
    meta: ResponseMeta


class InterviewHistoryItem(ResponseModel):
    interview_id: str
    session_id: str
    role: str | None = None
    interview_type: str | None = None
    status: str
    created_at: datetime


class InterviewHistoryResponse(ResponseModel):
    interviews: list[InterviewHistoryItem] = Field(default_factory=list)


# -- roadmap & report -------------------------------------------------------
class GenerateRoadmapRequest(ConsentMixin):
    session_id: str | None = None
    target_role: str | None = Field(default=None, max_length=120)
    horizon_weeks: int = Field(default=12, ge=2, le=52)
    hours_per_week: int = Field(default=8, ge=1, le=60)
    focus_areas: list[str] = Field(default_factory=list, max_length=10)


class GenerateRoadmapResponse(ResponseModel):
    session_id: str
    roadmap: Roadmap
    meta: ResponseMeta


class GenerateReportRequest(ConsentMixin):
    session_id: str | None = None


class GenerateReportResponse(ResponseModel):
    session_id: str
    report: FinalReport
    meta: ResponseMeta


# -- read models ------------------------------------------------------------
class CareerTwinResponse(ResponseModel):
    session_id: str
    career_twin: CareerTwin | None = None
    updated_at: datetime | None = None


class RoadmapResponse(ResponseModel):
    session_id: str
    roadmap: Roadmap | None = None
    created_at: datetime | None = None


class ReportResponse(ResponseModel):
    session_id: str
    report: FinalReport | None = None
    created_at: datetime | None = None


class SessionDeleteResponse(ResponseModel):
    session_id: str
    deleted: bool = True


class DeleteDataResponse(ResponseModel):
    deleted: bool = True
    detail: str = "All user data has been deleted."


# -- health -----------------------------------------------------------------
class ProviderHealthOut(ResponseModel):
    name: str
    available: bool = False
    detail: str | None = None
    models: list[str] = Field(default_factory=list)
    fallback_used: bool = False


class HealthResponse(ResponseModel):
    status: str
    version: str
    environment: str
    database: str
    providers: dict[str, ProviderHealthOut | None] = Field(default_factory=dict)
    detail: str | None = None


class ReadinessResponse(ResponseModel):
    ready: bool
    database: bool
    local_model: bool
    cloud_provider: str


__all__ = [
    "AnalyzeResumeRequest",
    "AnalyzeResumeResponse",
    "CareerTwinResponse",
    "CompanyMatchRequest",
    "CompanyMatchResponse",
    "DeleteDataResponse",
    "EvaluateAnswerRequest",
    "EvaluateAnswerResponse",
    "FutureSkillsRequest",
    "FutureSkillsResponse",
    "GenerateReportRequest",
    "GenerateReportResponse",
    "GenerateRoadmapRequest",
    "GenerateRoadmapResponse",
    "GenerateTwinRequest",
    "GenerateTwinResponse",
    "HealthResponse",
    "InterviewHistoryItem",
    "InterviewHistoryResponse",
    "LoginRequest",
    "ProfileOut",
    "ProfileUpdate",
    "ProjectAuditRequest",
    "ProjectAuditResponse",
    "ReadinessResponse",
    "RegisterRequest",
    "ReportResponse",
    "RoadmapResponse",
    "SessionDeleteResponse",
    "StartInterviewRequest",
    "StartInterviewResponse",
    "TokenResponse",
    "UploadResumeMeta",
    "UploadResumeResponse",
    "UserOut",
]
