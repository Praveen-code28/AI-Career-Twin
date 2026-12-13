"""Resume ingestion and analysis workflow."""

from __future__ import annotations

from typing import Any

from langgraph.graph import END, START, StateGraph

from app.agents import ResumeIntelligenceAgent
from app.constants import AgentName, ArtifactKind
from app.exceptions import ValidationFailure
from app.graph.common import dump, load, new_id, require
from app.graph.context import WorkflowContext
from app.graph.state import ResumeState
from app.models.resume import ResumeAnalysis
from app.models.tools import ParsedDocument
from app.tools.base import ToolContext


def build_resume_graph(ctx: WorkflowContext) -> Any:
    """Parse a document, extract the profile, score ATS and persist the artefact."""

    async def ingest(state: ResumeState) -> dict[str, Any]:
        session_id = require(state, "session_id")
        payload = {
            "text": state.get("text"),
            "content_base64": state.get("content_base64"),
            "filename": state.get("filename"),
            "content_type": state.get("content_type"),
        }
        bundle = await ctx.tools.run(
            ToolContext(agent=AgentName.RESUME_INTELLIGENCE.value, session_id=session_id, payload=payload),
            names=["resume_parser"],
            timeout=45,
        )
        parsed: ParsedDocument | None = bundle.get("resume_parser")
        if parsed is None:
            reason = next(
                (
                    result.error or result.skipped_reason
                    for result in bundle.results
                    if result.error or result.skipped_reason
                ),
                "The resume could not be parsed.",
            )
            raise ValidationFailure(
                reason or "The resume could not be parsed.",
                details={"filename": state.get("filename")},
            )
        return {
            "parsed": dump(parsed),
            "warnings": list(parsed.warnings),
            "resume_id": state.get("resume_id") or new_id("res"),
        }

    async def analyze(state: ResumeState) -> dict[str, Any]:
        session_id = require(state, "session_id")
        parsed = load(ParsedDocument, state.get("parsed"), what="parsed resume")
        agent = ctx.agents.get(AgentName.RESUME_INTELLIGENCE.value)
        if not isinstance(agent, ResumeIntelligenceAgent):  # pragma: no cover - wiring guard
            raise ValidationFailure("The resume agent is not configured correctly.")
        analysis = await agent.analyze(
            text=parsed.text,
            session_id=session_id,
            filename=parsed.filename,
            source_type=parsed.source_type,
            target_role=state.get("target_role"),
            resume_id=state.get("resume_id"),
        )
        return {"analysis": dump(analysis), "resume_id": analysis.resume.resume_id, "model": analysis.model}

    async def persist(state: ResumeState) -> dict[str, Any]:
        session_id = require(state, "session_id")
        analysis = load(ResumeAnalysis, state.get("analysis"), what="resume analysis")
        await ctx.memory.save_artifact(
            session_id,
            ArtifactKind.RESUME_ANALYSIS,
            analysis.resume.resume_id,
            analysis,
        )
        return {}

    graph = StateGraph(ResumeState)
    graph.add_node("ingest", ingest)
    graph.add_node("analyze", analyze)
    graph.add_node("persist", persist)
    graph.add_edge(START, "ingest")
    graph.add_edge("ingest", "analyze")
    graph.add_edge("analyze", "persist")
    graph.add_edge("persist", END)
    return graph.compile()


__all__ = ["build_resume_graph"]
