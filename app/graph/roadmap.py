"""Roadmap workflow with a bounded validate-and-retry loop."""

from __future__ import annotations

from typing import Any

from langgraph.graph import END, START, StateGraph

from app.agents import RoadmapAgent, validate_roadmap
from app.constants import AgentName, ArtifactKind
from app.exceptions import ArtifactNotFoundError, ValidationFailure
from app.graph.common import dump, load, require
from app.graph.context import WorkflowContext
from app.graph.state import RoadmapState
from app.models.career import CareerTwin, FutureTrends, SkillGap
from app.models.common import Priority
from app.models.interview import Scorecard
from app.models.roadmap import Roadmap

_PRIORITY_RANK = {
    Priority.LOW: 1,
    Priority.MEDIUM: 2,
    Priority.HIGH: 3,
    Priority.CRITICAL: 4,
}
_MAX_RETRIES = 2


def build_roadmap_graph(ctx: WorkflowContext) -> Any:
    """Draft a plan, validate feasibility, and retry at most twice."""

    async def load_context(state: RoadmapState) -> dict[str, Any]:
        session_id = require(state, "session_id")
        latest = await ctx.memory.get_latest_artifact(session_id, ArtifactKind.CAREER_TWIN)
        if latest is None:
            raise ArtifactNotFoundError(
                "No career twin exists for this session.",
                details={
                    "session_id": session_id,
                    "hint": "Call /create_career_twin before generating a roadmap.",
                },
            )
        twin = load(CareerTwin, latest[1], what="career twin")

        scorecard_payload = await ctx.memory.get_latest_artifact(session_id, ArtifactKind.INTERVIEW_SCORECARD)
        trends_payload = await ctx.memory.get_latest_artifact(session_id, ArtifactKind.FUTURE_TRENDS)
        scorecard = _optional(Scorecard, scorecard_payload)
        trends = _optional(FutureTrends, trends_payload)
        return {
            "career_twin": dump(twin),
            "scorecard": dump(scorecard) if scorecard else None,
            "trends": dump(trends) if trends else None,
            "target_role": state.get("target_role") or twin.target_role,
            "attempts": 0,
            "feedback": [],
            "warnings": [],
        }

    async def draft(state: RoadmapState) -> dict[str, Any]:
        session_id = require(state, "session_id")
        twin = load(CareerTwin, state.get("career_twin"), what="career twin")
        scorecard_payload = state.get("scorecard")
        trends_payload = state.get("trends")
        scorecard = load(Scorecard, scorecard_payload, what="scorecard") if scorecard_payload else None
        trends = load(FutureTrends, trends_payload, what="future trends") if trends_payload else None
        target_role = state.get("target_role") or twin.target_role
        agent = ctx.agents.get(AgentName.ROADMAP.value)
        if not isinstance(agent, RoadmapAgent):  # pragma: no cover - wiring guard
            raise ValidationFailure("The roadmap agent is not configured correctly.")
        roadmap = await agent.draft(
            target_role=target_role,
            gaps=twin.gaps,
            session_id=session_id,
            horizon_weeks=int(state.get("horizon_weeks") or 12),
            hours_per_week=int(state.get("hours_per_week") or 8),
            trends=trends,
            weaknesses=scorecard.weaknesses if scorecard else None,
            focus_areas=state.get("focus_areas") or None,
            feedback=state.get("feedback") or None,
        )
        return {"roadmap": dump(roadmap), "model": roadmap.model, "feedback": []}

    async def review(state: RoadmapState) -> dict[str, Any]:
        roadmap = load(Roadmap, state.get("roadmap"), what="roadmap draft")
        twin = load(CareerTwin, state.get("career_twin"), what="career twin")
        problems = validate_roadmap(
            roadmap,
            horizon_weeks=int(state.get("horizon_weeks") or roadmap.horizon_weeks),
            hours_per_week=int(state.get("hours_per_week") or roadmap.hours_per_week),
            priority_skills=_priority_skills(twin.gaps),
        )
        attempts = int(state.get("attempts") or 0)
        if problems and attempts < _MAX_RETRIES:
            return {"feedback": problems, "attempts": attempts + 1}

        agent = ctx.agents.get(AgentName.ROADMAP.value)
        if not isinstance(agent, RoadmapAgent):  # pragma: no cover - wiring guard
            raise ValidationFailure("The roadmap agent is not configured correctly.")
        final = agent.finalise(roadmap)
        warnings = list(state.get("warnings") or [])
        for problem in problems:
            if problem not in warnings:
                warnings.append(problem)
        return {
            "roadmap": dump(final),
            "feedback": [],
            "warnings": warnings,
            "model": final.model or roadmap.model,
        }

    async def persist(state: RoadmapState) -> dict[str, Any]:
        session_id = require(state, "session_id")
        roadmap = load(Roadmap, state.get("roadmap"), what="roadmap")
        await ctx.memory.save_artifact(session_id, ArtifactKind.ROADMAP, roadmap.roadmap_id, roadmap)
        return {}

    def after_review(state: RoadmapState) -> str:
        return "draft" if state.get("feedback") else "persist"

    graph = StateGraph(RoadmapState)
    graph.add_node("load_context", load_context)
    graph.add_node("draft", draft)
    graph.add_node("review", review)
    graph.add_node("persist", persist)
    graph.add_edge(START, "load_context")
    graph.add_edge("load_context", "draft")
    graph.add_edge("draft", "review")
    graph.add_conditional_edges("review", after_review, {"draft": "draft", "persist": "persist"})
    graph.add_edge("persist", END)
    return graph.compile()


def _priority_skills(gaps: list[SkillGap]) -> list[str]:
    ranked = sorted(
        gaps,
        key=lambda gap: (_PRIORITY_RANK[gap.priority], gap.gap, gap.market_demand),
        reverse=True,
    )
    return [gap.skill for gap in ranked[:5]]


def _optional(model: type[Any], latest: tuple[str, dict[str, Any]] | None) -> Any:
    if latest is None:
        return None
    try:
        return model.model_validate(latest[1])
    except Exception:
        return None


__all__ = ["build_roadmap_graph"]
