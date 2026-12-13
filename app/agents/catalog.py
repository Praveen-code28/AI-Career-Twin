"""Agent composition root.

One registry holds every agent instance, constructed with the same dependency
bundle. Graphs resolve agents by canonical name (or by interview round), which
keeps orchestration declarative and makes it trivial to swap an agent in tests.
"""

from __future__ import annotations

from app.agents.ats_agent import ATSAgent
from app.agents.base import AgentDeps, AgentRegistry
from app.agents.career_twin import CareerTwinAgent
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
from app.agents.roadmap import RoadmapAgent
from app.constants import AgentName
from app.exceptions import ConfigurationError
from app.models.interview import InterviewType

#: Canonical interviewer per interview round.
INTERVIEW_ROUND_AGENTS: dict[InterviewType, str] = {
    InterviewType.HR: AgentName.HR_INTERVIEWER.value,
    InterviewType.TECHNICAL: AgentName.TECHNICAL_INTERVIEWER.value,
    InterviewType.SYSTEM_DESIGN: AgentName.SYSTEM_DESIGN_INTERVIEWER.value,
    InterviewType.BEHAVIORAL: AgentName.BEHAVIORAL_INTERVIEWER.value,
    InterviewType.HIRING_MANAGER: AgentName.HIRING_MANAGER.value,
    InterviewType.ADVERSARIAL: AgentName.ADVERSARIAL.value,
}


def build_agent_registry(deps: AgentDeps) -> AgentRegistry:
    """Instantiate every agent once and index it by canonical name."""
    registry = AgentRegistry()
    registry.register_all(
        [
            ResumeIntelligenceAgent(deps),
            ATSAgent(deps),
            CareerTwinAgent(deps),
            FutureTrendsAgent(deps),
            CompanyIntelligenceAgent(deps),
            ProjectAuditorAgent(deps),
            HRInterviewerAgent(deps),
            TechnicalInterviewerAgent(deps),
            SystemDesignInterviewerAgent(deps),
            BehavioralInterviewerAgent(deps),
            HiringManagerAgent(deps),
            AdversarialAgent(deps),
            EvaluatorAgent(deps),
            RoadmapAgent(deps),
            ReportAgent(deps),
        ]
    )
    return registry


def interviewer_for(registry: AgentRegistry, round_type: InterviewType) -> InterviewerAgent:
    """Return the interviewer agent responsible for a round."""
    name = INTERVIEW_ROUND_AGENTS.get(round_type)
    if name is None:
        raise ConfigurationError(f"No interviewer is registered for round '{round_type}'.")
    agent = registry.get(name)
    if not isinstance(agent, InterviewerAgent):
        raise ConfigurationError(f"Agent '{name}' is not an interviewer.")
    return agent


def adversarial_agent(registry: AgentRegistry) -> AdversarialAgent:
    agent = registry.get(AgentName.ADVERSARIAL.value)
    if not isinstance(agent, AdversarialAgent):
        raise ConfigurationError("The adversarial agent is not registered correctly.")
    return agent


def evaluator_agent(registry: AgentRegistry) -> EvaluatorAgent:
    agent = registry.get(AgentName.EVALUATOR.value)
    if not isinstance(agent, EvaluatorAgent):
        raise ConfigurationError("The evaluator agent is not registered correctly.")
    return agent


__all__ = [
    "INTERVIEW_ROUND_AGENTS",
    "adversarial_agent",
    "build_agent_registry",
    "evaluator_agent",
    "interviewer_for",
]
