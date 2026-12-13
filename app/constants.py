"""Stable identifiers shared across storage, graphs and the API."""

from __future__ import annotations

from enum import StrEnum


class ArtifactKind(StrEnum):
    """Kinds of long-lived artefacts stored per session."""

    RESUME_ANALYSIS = "resume_analysis"
    CAREER_TWIN = "career_twin"
    FUTURE_TRENDS = "future_trends"
    COMPANY_ANALYSIS = "company_analysis"
    PORTFOLIO_EVALUATION = "portfolio_evaluation"
    INTERVIEW_SESSION = "interview_session"
    INTERVIEW_SCORECARD = "interview_scorecard"
    ROADMAP = "roadmap"
    FINAL_REPORT = "final_report"


class MemoryKind(StrEnum):
    """Categories of episodic agent memory."""

    OBSERVATION = "observation"
    DECISION = "decision"
    EVALUATION = "evaluation"
    PROFILE = "profile"
    PREFERENCE = "preference"
    MILESTONE = "milestone"


#: Human-readable stage labels used by the session summary and report.
STAGE_LABELS: dict[str, str] = {
    ArtifactKind.RESUME_ANALYSIS: "Resume intelligence",
    ArtifactKind.CAREER_TWIN: "Career twin",
    ArtifactKind.FUTURE_TRENDS: "Future trends",
    ArtifactKind.COMPANY_ANALYSIS: "Company intelligence",
    ArtifactKind.PORTFOLIO_EVALUATION: "Project audit",
    ArtifactKind.INTERVIEW_SCORECARD: "Interview simulation",
    ArtifactKind.ROADMAP: "Learning roadmap",
    ArtifactKind.FINAL_REPORT: "Final report",
}


class AgentName(StrEnum):
    """Canonical agent identifiers (used for routing and memory attribution)."""

    RESUME_INTELLIGENCE = "resume_intelligence"
    ATS = "ats"
    CAREER_TWIN = "career_twin"
    FUTURE_TRENDS = "future_trends"
    COMPANY_INTELLIGENCE = "company_intelligence"
    PROJECT_AUDITOR = "project_auditor"
    HR_INTERVIEWER = "hr_interviewer"
    TECHNICAL_INTERVIEWER = "technical_interviewer"
    SYSTEM_DESIGN_INTERVIEWER = "system_design_interviewer"
    BEHAVIORAL_INTERVIEWER = "behavioral_interviewer"
    HIRING_MANAGER = "hiring_manager"
    ADVERSARIAL = "adversarial"
    ROADMAP = "roadmap"
    REPORT = "report"
    EVALUATOR = "interview_evaluator"


__all__ = ["STAGE_LABELS", "AgentName", "ArtifactKind", "MemoryKind"]
