"""Career twin workflow: resume → optional trends → deterministic gaps → synthesis."""

from __future__ import annotations

import uuid
from typing import Any

from langgraph.graph import END, START, StateGraph

from app.agents import CareerTwinAgent, FutureTrendsAgent
from app.constants import AgentName, ArtifactKind
from app.exceptions import ArtifactNotFoundError, ValidationFailure
from app.graph.common import dump, load, require
from app.graph.context import WorkflowContext
from app.graph.state import CareerState
from app.models.career import CareerTwin, FutureTrends
from app.models.resume import ResumeAnalysis, ResumeProfile


def build_career_graph(ctx: WorkflowContext) -> Any:
    """Build a career twin, with an optional future-trends branch."""

    async def load_resume(state: CareerState) -> dict[str, Any]:
        session_id = require(state, "session_id")
        resume_id = state.get("resume_id")
        payload: dict[str, Any] | None = None
        if resume_id:
            try:
                payload = await ctx.memory.get_artifact(session_id, ArtifactKind.RESUME_ANALYSIS, resume_id)
            except ArtifactNotFoundError:
                payload = None
        if payload is None:
            latest = await ctx.memory.get_latest_artifact(session_id, ArtifactKind.RESUME_ANALYSIS)
            if latest is None:
                raise ArtifactNotFoundError(
                    "No resume analysis exists for this session.",
                    details={
                        "session_id": session_id,
                        "hint": "Call /upload_resume before creating a career twin.",
                    },
                )
            payload = latest[1]
        analysis = load(ResumeAnalysis, payload, what="resume analysis")
        return {"resume": dump(analysis.resume)}

    async def trends(state: CareerState) -> dict[str, Any]:
        session_id = require(state, "session_id")
        role = require(state, "target_role")
        agent = ctx.agents.get(AgentName.FUTURE_TRENDS.value)
        if not isinstance(agent, FutureTrendsAgent):  # pragma: no cover - wiring guard
            raise ValidationFailure("The future trends agent is not configured correctly.")
        result = await agent.analyze(
            role=role,
            session_id=session_id,
            industry=state.get("industry"),
        )
        return {"trends": dump(result), "model": result.model}

    async def career(state: CareerState) -> dict[str, Any]:
        session_id = require(state, "session_id")
        role = require(state, "target_role")
        resume = load(ResumeProfile, state.get("resume"), what="resume profile")
        trend_payload = state.get("trends")
        trend_model = load(FutureTrends, trend_payload, what="future trends") if trend_payload else None
        agent = ctx.agents.get(AgentName.CAREER_TWIN.value)
        if not isinstance(agent, CareerTwinAgent):  # pragma: no cover - wiring guard
            raise ValidationFailure("The career twin agent is not configured correctly.")
        result = await agent.build(
            resume=resume,
            target_role=role,
            session_id=session_id,
            industry=state.get("industry"),
            job_description=state.get("job_description"),
            trends=trend_model,
        )
        return {"career_twin": dump(result), "model": result.model}

    async def persist(state: CareerState) -> dict[str, Any]:
        session_id = require(state, "session_id")
        twin = load(CareerTwin, state.get("career_twin"), what="career twin")
        await ctx.memory.save_artifact(session_id, ArtifactKind.CAREER_TWIN, twin.career_twin_id, twin)
        if state.get("trends"):
            trends_model = load(FutureTrends, state.get("trends"), what="future trends")
            await ctx.memory.save_artifact(
                session_id,
                ArtifactKind.FUTURE_TRENDS,
                f"trends_{uuid.uuid4().hex[:12]}",
                trends_model,
            )
        return {}

    def route(state: CareerState) -> str:
        return "trends" if state.get("include_trends") else "career"

    graph = StateGraph(CareerState)
    graph.add_node("load_resume", load_resume)
    graph.add_node("trends", trends)
    graph.add_node("career", career)
    graph.add_node("persist", persist)
    graph.add_edge(START, "load_resume")
    graph.add_conditional_edges("load_resume", route, {"trends": "trends", "career": "career"})
    graph.add_edge("trends", "career")
    graph.add_edge("career", "persist")
    graph.add_edge("persist", END)
    return graph.compile()


__all__ = ["build_career_graph"]
