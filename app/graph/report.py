"""Final report workflow: aggregate persisted artefacts and persist the report."""

from __future__ import annotations

from typing import Any

from langgraph.graph import END, START, StateGraph

from app.agents import ReportAgent
from app.constants import AgentName, ArtifactKind
from app.exceptions import ValidationFailure
from app.graph.common import dump, load, require
from app.graph.context import WorkflowContext
from app.graph.state import ReportState
from app.models.report import FinalReport


def build_report_graph(ctx: WorkflowContext) -> Any:
    """Generate the report from whatever stages the session actually completed."""

    async def generate(state: ReportState) -> dict[str, Any]:
        session_id = require(state, "session_id")
        agent = ctx.agents.get(AgentName.REPORT.value)
        if not isinstance(agent, ReportAgent):  # pragma: no cover - wiring guard
            raise ValidationFailure("The report agent is not configured correctly.")
        report = await agent.generate(session_id=session_id)
        return {"report": dump(report), "model": report.model}

    async def persist(state: ReportState) -> dict[str, Any]:
        session_id = require(state, "session_id")
        report = load(FinalReport, state.get("report"), what="final report")
        await ctx.memory.save_artifact(session_id, ArtifactKind.FINAL_REPORT, report.report_id, report)
        return {}

    graph = StateGraph(ReportState)
    graph.add_node("generate", generate)
    graph.add_node("persist", persist)
    graph.add_edge(START, "generate")
    graph.add_edge("generate", "persist")
    graph.add_edge("persist", END)
    return graph.compile()


__all__ = ["build_report_graph"]
