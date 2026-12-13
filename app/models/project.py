"""Project Auditor contracts (GitHub portfolio intelligence)."""

from __future__ import annotations

from datetime import datetime

from pydantic import Field

from app.models.common import Issue, ResponseModel, Score10, Score100


class RepoMetrics(ResponseModel):
    """Deterministic measurements extracted from the GitHub API."""

    stars: int = Field(default=0, ge=0)
    forks: int = Field(default=0, ge=0)
    open_issues: int = Field(default=0, ge=0)
    watchers: int = Field(default=0, ge=0)
    size_kb: int = Field(default=0, ge=0)
    commit_count_recent: int = Field(default=0, ge=0, description="Commits in the last 90 days.")
    contributor_count: int = Field(default=0, ge=0)
    file_count: int = Field(default=0, ge=0)
    source_file_count: int = Field(default=0, ge=0)
    test_file_count: int = Field(default=0, ge=0)
    doc_file_count: int = Field(default=0, ge=0)
    readme_words: int = Field(default=0, ge=0)
    test_to_source_ratio: float = Field(default=0.0, ge=0, le=5)
    has_tests: bool = False
    has_ci: bool = False
    has_docker: bool = False
    has_readme: bool = False
    has_license: bool = False
    has_typed_code: bool = False


class LanguageShare(ResponseModel):
    language: str
    percentage: float = Field(default=0.0, ge=0, le=100)


class RepoSnapshot(ResponseModel):
    """Raw repository facts returned by the GitHub tool."""

    url: str
    owner: str
    name: str
    full_name: str = ""
    description: str | None = None
    default_branch: str = "main"
    primary_language: str | None = None
    languages: list[LanguageShare] = Field(default_factory=list)
    topics: list[str] = Field(default_factory=list)
    license: str | None = None
    created_at: datetime | None = None
    pushed_at: datetime | None = None
    archived: bool = False
    homepage: str | None = None
    notes: list[str] = Field(default_factory=list)
    metrics: RepoMetrics = Field(default_factory=RepoMetrics)


class CodeQuality(ResponseModel):
    """Quality dimensions scored 0-100 with justifications."""

    overall: Score100 = 0
    documentation: Score100 = 0
    testing: Score100 = 0
    architecture: Score100 = 0
    activity: Score100 = 0
    hygiene: Score100 = 0
    security: Score100 = 0
    rationale: list[str] = Field(default_factory=list)
    issues: list[Issue] = Field(default_factory=list)


class ProjectAudit(ResponseModel):
    """Audit of a single repository."""

    repo_url: str
    repo_name: str
    snapshot: RepoSnapshot
    quality: CodeQuality = Field(default_factory=CodeQuality)
    strengths: list[str] = Field(default_factory=list)
    weaknesses: list[str] = Field(default_factory=list)
    portfolio_value: Score10 = Field(default=5.0, description="How much this project helps hiring.")
    skill_signals: list[str] = Field(default_factory=list)
    recommendations: list[str] = Field(default_factory=list)
    narrative: str = ""


class PortfolioEvaluation(ResponseModel):
    """Aggregate portfolio assessment produced by the Project Auditor Agent."""

    portfolio_id: str
    projects: list[ProjectAudit] = Field(default_factory=list)
    overall_score: Score100 = Field(default=0, description="Portfolio strength out of 100.")
    standout_project: str | None = None
    narrative: str = ""
    skill_signals: list[str] = Field(default_factory=list)
    gaps: list[str] = Field(default_factory=list)
    recommendations: list[str] = Field(default_factory=list)
    model: str | None = None


__all__ = [
    "CodeQuality",
    "LanguageShare",
    "PortfolioEvaluation",
    "ProjectAudit",
    "RepoMetrics",
    "RepoSnapshot",
]
