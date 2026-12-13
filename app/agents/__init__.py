"""Public agent surface.

Graphs import agents from here; individual modules remain available for tests
that need an internal schema.
"""

from app.agents.ats_agent import ATSAgent, ATSAgentReport
from app.agents.base import AgentDeps, AgentRegistry, BaseAgent
from app.agents.career_twin import CareerTwinAgent, compute_gap_analysis, readiness_for
from app.agents.catalog import (
    INTERVIEW_ROUND_AGENTS,
    adversarial_agent,
    build_agent_registry,
    evaluator_agent,
    interviewer_for,
)
from app.agents.company_intelligence import CompanyIntelligenceAgent
from app.agents.future_trends import FutureTrendsAgent
from app.agents.interviewers import (
    AdversarialAgent,
    BehavioralInterviewerAgent,
    EvaluatorAgent,
    HiringManagerAgent,
    HRInterviewerAgent,
    InterviewerAgent,
    SystemDesignInterviewerAgent,
    TechnicalInterviewerAgent,
)
from app.agents.project_auditor import ProjectAuditorAgent
from app.agents.report import ReportAgent
from app.agents.resume_intelligence import ResumeIntelligenceAgent
from app.agents.roadmap import RoadmapAgent, validate_roadmap

# -- Canonical names from the product specification -------------------------
# The implementation classes above are grouped by concern; these aliases expose
# the 13 named specialist agents so callers and docs can refer to them directly.
ResumeAgent = ResumeIntelligenceAgent
FutureSkillsAgent = FutureTrendsAgent
CompanyResearchAgent = CompanyIntelligenceAgent
ProjectAuditAgent = ProjectAuditorAgent
HRInterviewAgent = HRInterviewerAgent
TechnicalInterviewAgent = TechnicalInterviewerAgent
BehavioralInterviewAgent = BehavioralInterviewerAgent
SystemDesignAgent = SystemDesignInterviewerAgent
AdversarialInterviewerAgent = AdversarialAgent
ReportGeneratorAgent = ReportAgent

__all__ = [
    "INTERVIEW_ROUND_AGENTS",
    "ATSAgent",
    "ATSAgentReport",
    "AdversarialAgent",
    "AdversarialInterviewerAgent",
    "AgentDeps",
    "AgentRegistry",
    "BaseAgent",
    "BehavioralInterviewAgent",
    "BehavioralInterviewerAgent",
    "CareerTwinAgent",
    "CompanyIntelligenceAgent",
    "CompanyResearchAgent",
    "EvaluatorAgent",
    "FutureSkillsAgent",
    "FutureTrendsAgent",
    "HRInterviewAgent",
    "HRInterviewerAgent",
    "HiringManagerAgent",
    "InterviewerAgent",
    "ProjectAuditAgent",
    "ProjectAuditorAgent",
    "ReportAgent",
    "ReportGeneratorAgent",
    "ResumeAgent",
    "ResumeIntelligenceAgent",
    "RoadmapAgent",
    "SystemDesignAgent",
    "SystemDesignInterviewerAgent",
    "TechnicalInterviewAgent",
    "TechnicalInterviewerAgent",
    "adversarial_agent",
    "build_agent_registry",
    "compute_gap_analysis",
    "evaluator_agent",
    "interviewer_for",
    "readiness_for",
    "validate_roadmap",
]
