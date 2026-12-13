"""Project audit workflow with ``Send`` fan-out across repositories.

Each repository is audited independently and concurrently. A single failing
repository becomes a warning rather than a failed request; the portfolio node
only fails when *nothing* could be audited.
"""

from __future__ import annotations

from typing import Any

from langgraph.graph import END, START, StateGraph
from langgraph.types import Send

from app.agents import ProjectAuditorAgent
from app.constants import AgentName, ArtifactKind
from app.exceptions import AgentExecutionError, CareerTwinError, ValidationFailure
from app.graph.common import dump, load, require
from app.graph.context import WorkflowContext
from app.graph.state import ProjectState
from app.models.project import PortfolioEvaluation, ProjectAudit


def build_project_graph(ctx: WorkflowContext) -> Any:
    """Fan out repository audits, then synthesise a portfolio evaluation."""

    def fan_out(state: ProjectState) -> list[Send]:
        repositories = state.get("repositories") or []
        if not repositories:
            raise ValidationFailure("At least one repository is required.")
        session_id = require(state, "session_id")
        return [
            Send(
                "audit_repo",
                {
                    "repository": repository,
                    "session_id": session_id,
                    "target_role": state.get("target_role"),
                },
            )
            for repository in repositories
        ]

    async def audit_repo(payload: dict[str, Any]) -> dict[str, Any]:
        repository = str(payload.get("repository") or "").strip()
        session_id = str(payload.get("session_id") or "").strip()
        agent = ctx.agents.get(AgentName.PROJECT_AUDITOR.value)
        if not isinstance(agent, ProjectAuditorAgent):  # pragma: no cover - wiring guard
            raise ValidationFailure("The project auditor agent is not configured correctly.")
        try:
            audit = await agent.audit_repository(
                repository=repository,
                session_id=session_id,
                target_role=payload.get("target_role"),
            )
        except CareerTwinError as exc:
            return {"warnings": [f"{repository}: {exc.message}"]}
        return {"audits": [dump(audit)]}

    async def portfolio(state: ProjectState) -> dict[str, Any]:
        session_id = require(state, "session_id")
        audits = [load(ProjectAudit, payload, what="repository audit") for payload in (state.get("audits") or [])]
        if not audits:
            raise AgentExecutionError(
                "No repositories could be audited.",
                details={"failures": (state.get("warnings") or [])[:6]},
            )
        agent = ctx.agents.get(AgentName.PROJECT_AUDITOR.value)
        if not isinstance(agent, ProjectAuditorAgent):  # pragma: no cover - wiring guard
            raise ValidationFailure("The project auditor agent is not configured correctly.")
        result = await agent.evaluate_portfolio(
            projects=audits,
            session_id=session_id,
            target_role=state.get("target_role"),
        )
        return {"portfolio": dump(result)}

    async def persist(state: ProjectState) -> dict[str, Any]:
        session_id = require(state, "session_id")
        evaluation = load(PortfolioEvaluation, state.get("portfolio"), what="portfolio evaluation")
        await ctx.memory.save_artifact(
            session_id,
            ArtifactKind.PORTFOLIO_EVALUATION,
            evaluation.portfolio_id,
            evaluation,
        )
        return {}

    graph = StateGraph(ProjectState)
    graph.add_node("audit_repo", audit_repo)
    graph.add_node("portfolio", portfolio)
    graph.add_node("persist", persist)
    graph.add_conditional_edges(START, fan_out, ["audit_repo"])
    graph.add_edge("audit_repo", "portfolio")
    graph.add_edge("portfolio", "persist")
    graph.add_edge("persist", END)
    return graph.compile()


__all__ = ["build_project_graph"]
