"""Company intelligence workflow."""

from __future__ import annotations

import uuid
from typing import Any

from langgraph.graph import END, START, StateGraph

from app.agents import CompanyIntelligenceAgent
from app.constants import AgentName, ArtifactKind
from app.exceptions import ValidationFailure
from app.graph.common import dump, load, require
from app.graph.context import WorkflowContext
from app.graph.state import CompanyState
from app.models.company import CompanyAnalysis
from app.models.resume import ResumeAnalysis, ResumeProfile


def build_company_graph(ctx: WorkflowContext) -> Any:
    """Combine a grounded company prior with the candidate's latest resume."""

    async def load_resume(state: CompanyState) -> dict[str, Any]:
        latest = await ctx.memory.get_latest_artifact(require(state, "session_id"), ArtifactKind.RESUME_ANALYSIS)
        if latest is None:
            return {"resume": None}
        try:
            analysis = ResumeAnalysis.model_validate(latest[1])
        except Exception:
            return {"resume": None}
        return {"resume": dump(analysis.resume)}

    async def analyze(state: CompanyState) -> dict[str, Any]:
        session_id = require(state, "session_id")
        company = require(state, "company")
        role = require(state, "role")
        resume_payload = state.get("resume")
        resume = load(ResumeProfile, resume_payload, what="resume profile") if resume_payload else None
        agent = ctx.agents.get(AgentName.COMPANY_INTELLIGENCE.value)
        if not isinstance(agent, CompanyIntelligenceAgent):  # pragma: no cover - wiring guard
            raise ValidationFailure("The company intelligence agent is not configured correctly.")
        result = await agent.analyze(
            company=company,
            role=role,
            session_id=session_id,
            resume=resume,
            industry=state.get("industry"),
            job_description=state.get("job_description"),
        )
        return {"analysis": dump(result), "model": result.model}

    async def persist(state: CompanyState) -> dict[str, Any]:
        session_id = require(state, "session_id")
        analysis = load(CompanyAnalysis, state.get("analysis"), what="company analysis")
        await ctx.memory.save_artifact(
            session_id,
            ArtifactKind.COMPANY_ANALYSIS,
            f"company_{uuid.uuid4().hex[:12]}",
            analysis,
        )
        return {}

    graph = StateGraph(CompanyState)
    graph.add_node("load_resume", load_resume)
    graph.add_node("analyze", analyze)
    graph.add_node("persist", persist)
    graph.add_edge(START, "load_resume")
    graph.add_edge("load_resume", "analyze")
    graph.add_edge("analyze", "persist")
    graph.add_edge("persist", END)
    return graph.compile()


__all__ = ["build_company_graph"]
