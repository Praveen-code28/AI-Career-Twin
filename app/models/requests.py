"""HTTP request/response DTOs.

Keeping transport contracts separate from domain models means internal agent
schemas can evolve without breaking the public API (and vice versa).
"""

from __future__ import annotations

import re
from datetime import datetime

from pydantic import Field, field_validator

from app.models.career import CareerTwin, FutureTrends
from app.models.common import AgentInfo, ModelStatus, RequestModel, ResponseMeta, ResponseModel, ToolInfo
from app.models.company import CompanyAnalysis
from app.models.interview import (
    AnswerEvaluation,
    Difficulty,
    InterviewMode,
    InterviewProgress,
    InterviewQuestion,
    InterviewSession,
    InterviewTurn,
    InterviewType,
    Scorecard,
)
from app.models.project import PortfolioEvaluation
from app.models.report import FinalReport
from app.models.resume import ResumeAnalysis
from app.models.roadmap import Roadmap


class UploadResumeResponse(ResponseModel):
    session_id: str
    resume_id: str
    analysis: ResumeAnalysis
    meta: ResponseMeta


class CreateCareerTwinRequest(RequestModel):
    session_id: str | None = Field(default=None, description="Existing session; omit to start a new one.")
    resume_id: str | None = Field(default=None, description="Specific resume; defaults to the session's latest.")
    target_role: str = Field(min_length=2, max_length=120, description="Role being targeted.")
    industry: str | None = Field(default=None, max_length=120)
    job_description: str | None = Field(default=None, max_length=20000, description="Optional JD for grounding.")
    include_trends: bool = Field(default=True, description="Run the Future Trends agent too.")


class CreateCareerTwinResponse(ResponseModel):
    session_id: str
    career_twin: CareerTwin
    future_trends: FutureTrends | None = None
    meta: ResponseMeta


class CompanyAnalysisRequest(RequestModel):
    session_id: str | None = None
    company: str = Field(min_length=1, max_length=160)
    role: str = Field(min_length=2, max_length=160)
    job_description: str | None = Field(default=None, max_length=20000)
    industry: str | None = Field(default=None, max_length=120)


class CompanyAnalysisResponse(ResponseModel):
    session_id: str
    analysis: CompanyAnalysis
    meta: ResponseMeta


class ProjectAuditRequest(RequestModel):
    session_id: str | None = None
    repositories: list[str] = Field(
        min_length=1,
        max_length=8,
        description="GitHub URLs or 'owner/repo' identifiers.",
    )
    target_role: str | None = Field(default=None, max_length=120)

    @field_validator("repositories")
    @classmethod
    def _dedupe(cls, value: list[str]) -> list[str]:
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


class StartInterviewRequest(RequestModel):
    session_id: str | None = None
    role: str = Field(min_length=2, max_length=160)
    company: str | None = Field(default=None, max_length=160)
    interview_type: InterviewType = InterviewType.TECHNICAL
    mode: InterviewMode = InterviewMode.QUICK
    difficulty: Difficulty = Difficulty.MID
    rounds: list[InterviewType] | None = Field(
        default=None,
        max_length=8,
        description="Explicit loop; ignored unless mode='custom'.",
    )
    max_questions: int | None = Field(default=None, ge=3, le=30)
    adversarial_enabled: bool = Field(default=True, description="Allow the Adversarial agent to probe weak answers.")
    focus_areas: list[str] = Field(default_factory=list, max_length=10)


class StartInterviewResponse(ResponseModel):
    session_id: str
    interview_id: str
    question: InterviewQuestion
    session: InterviewSession
    progress: InterviewProgress
    meta: ResponseMeta


class EvaluateAnswerRequest(RequestModel):
    session_id: str
    interview_id: str | None = None
    answer: str = Field(min_length=1, max_length=20000)
    end_interview: bool = Field(default=False, description="Stop after grading this answer and produce a scorecard.")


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


class GenerateRoadmapRequest(RequestModel):
    session_id: str
    target_role: str | None = Field(default=None, max_length=120)
    horizon_weeks: int = Field(default=12, ge=2, le=52)
    hours_per_week: int = Field(default=8, ge=1, le=60)
    focus_areas: list[str] = Field(default_factory=list, max_length=10)


class GenerateRoadmapResponse(ResponseModel):
    session_id: str
    roadmap: Roadmap
    meta: ResponseMeta


class GenerateReportRequest(RequestModel):
    session_id: str


class GenerateReportResponse(ResponseModel):
    session_id: str
    report: FinalReport
    meta: ResponseMeta


class ArtifactSummary(ResponseModel):
    kind: str
    artifact_id: str
    created_at: datetime
    updated_at: datetime


class ArtifactCount(ResponseModel):
    kind: str
    count: int


class SessionStateResponse(ResponseModel):
    session_id: str
    created_at: datetime
    updated_at: datetime
    artifacts: list[ArtifactSummary] = Field(default_factory=list)
    counts: list[ArtifactCount] = Field(default_factory=list)
    active_interview_id: str | None = None
    completed_stages: list[str] = Field(default_factory=list)
    meta: ResponseMeta


class DeleteSessionResponse(ResponseModel):
    session_id: str
    deleted: bool = True


class ComponentHealth(ResponseModel):
    name: str
    status: str
    detail: str | None = None


class HealthResponse(ResponseModel):
    status: str
    version: str
    environment: str
    uptime_seconds: float
    model: ModelStatus
    components: list[ComponentHealth] = Field(default_factory=list)


class AgentCatalogResponse(ResponseModel):
    agents: list[AgentInfo] = Field(default_factory=list)
    tools: list[ToolInfo] = Field(default_factory=list)


class InterviewTranscriptResponse(ResponseModel):
    session_id: str
    interview_id: str
    session: InterviewSession
    turns: list[InterviewTurn] = Field(default_factory=list)
    scorecard: Scorecard | None = None


class ErrorDetail(ResponseModel):
    code: str
    message: str
    details: dict[str, object] = Field(default_factory=dict)


class ErrorEnvelope(ResponseModel):
    error: ErrorDetail


__all__ = [
    "AgentCatalogResponse",
    "ArtifactCount",
    "ArtifactSummary",
    "CompanyAnalysisRequest",
    "CompanyAnalysisResponse",
    "CreateCareerTwinRequest",
    "CreateCareerTwinResponse",
    "DeleteSessionResponse",
    "ErrorEnvelope",
    "EvaluateAnswerRequest",
    "EvaluateAnswerResponse",
    "GenerateReportRequest",
    "GenerateReportResponse",
    "GenerateRoadmapRequest",
    "GenerateRoadmapResponse",
    "HealthResponse",
    "InterviewTranscriptResponse",
    "ProjectAuditRequest",
    "ProjectAuditResponse",
    "SessionStateResponse",
    "StartInterviewRequest",
    "StartInterviewResponse",
    "UploadResumeResponse",
]
