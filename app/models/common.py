"""Shared primitives used by every domain model.

The same classes are reflected into JSON Schema and sent to Ollama as the
``format`` parameter, so field descriptions double as prompt instructions.
Keep descriptions short, imperative and unambiguous.
"""

from __future__ import annotations

from datetime import UTC, datetime
from enum import StrEnum
from typing import Annotated, TypeVar

from pydantic import BaseModel, ConfigDict, Field


class RequestModel(BaseModel):
    """Strict base class for inbound payloads (typos should fail fast)."""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class ResponseModel(BaseModel):
    """Lenient base class for outbound payloads and LLM artefacts."""

    model_config = ConfigDict(extra="ignore", str_strip_whitespace=True)


#: A score on a 0-100 scale.
Score100 = Annotated[float, Field(ge=0, le=100)]
#: A score on a 0-10 rubric scale.
Score10 = Annotated[float, Field(ge=0, le=10)]
#: A normalised confidence value.
Confidence = Annotated[float, Field(ge=0.0, le=1.0)]


class Severity(StrEnum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class Priority(StrEnum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class HireRecommendation(StrEnum):
    STRONG_HIRE = "strong_hire"
    HIRE = "hire"
    LEAN_HIRE = "lean_hire"
    NO_HIRE = "no_hire"


class ReadinessLevel(StrEnum):
    EXPLORING = "exploring"
    EMERGING = "emerging"
    READY = "ready"
    STRONG = "strong"
    EXCEPTIONAL = "exceptional"


class Evidence(ResponseModel):
    """A claim paired with where it came from, for grounding."""

    claim: str = Field(description="The factual statement being supported.")
    source: str = Field(description="Where the evidence came from, e.g. 'resume.experience[1]'.")
    confidence: Confidence = Field(default=0.7, description="How strongly the source supports it.")


class Issue(ResponseModel):
    """A problem detected by a deterministic check or an agent."""

    code: str = Field(description="Stable machine-readable identifier.")
    message: str = Field(description="Human-readable explanation.")
    severity: Severity = Field(default=Severity.MEDIUM)
    fix: str | None = Field(default=None, description="Concrete remediation step.")


class Recommendation(ResponseModel):
    """An actionable suggestion with an expected payoff."""

    action: str = Field(description="Specific action the candidate should take.")
    rationale: str = Field(description="Why this matters for the target role.")
    priority: Priority = Field(default=Priority.MEDIUM)
    impact: Score10 = Field(default=7.0, description="Expected impact out of 10.")
    effort_hours: int | None = Field(default=None, ge=0, description="Rough effort estimate.")


class Resource(ResponseModel):
    """A learning or reference resource."""

    title: str
    kind: str = Field(default="article", description="course, book, docs, project, video or article.")
    url: str | None = None
    estimated_hours: int | None = Field(default=None, ge=0)


class ResponseMeta(ResponseModel):
    """Execution metadata attached to every response."""

    request_id: str
    session_id: str | None = None
    model: str | None = None
    duration_ms: int = 0
    warnings: list[str] = Field(default_factory=list)
    generated_at: datetime = Field(default_factory=lambda: datetime.now(UTC))


class AgentTraceStep(ResponseModel):
    """One node execution in a LangGraph run."""

    node: str
    agent: str | None = None
    status: str = "ok"
    duration_ms: int = 0
    model: str | None = None
    detail: str | None = None


class AgentInfo(ResponseModel):
    """Registry entry describing an agent's role and capabilities."""

    name: str
    title: str
    description: str
    skills: list[str]
    tools: list[str]
    stage: str


class ToolInfo(ResponseModel):
    """Registry entry describing a tool's contract."""

    name: str
    description: str
    tags: list[str]
    requires: list[str] = Field(default_factory=list)


class ModelStatus(ResponseModel):
    """Health information for the Ollama provider."""

    provider: str = "ollama"
    base_url: str
    requested_model: str
    active_model: str | None = None
    available: bool = False
    fallback_used: bool = False
    available_models: list[str] = Field(default_factory=list)
    detail: str | None = None


T = TypeVar("T")


class ToolResult(ResponseModel):
    """Outcome of a single tool execution (metadata only; outputs live in the bundle)."""

    tool: str
    ok: bool
    duration_ms: int = 0
    skipped_reason: str | None = None
    error: str | None = None
    preview: str | None = None


__all__ = [
    "AgentInfo",
    "AgentTraceStep",
    "Confidence",
    "Evidence",
    "HireRecommendation",
    "Issue",
    "ModelStatus",
    "Priority",
    "ReadinessLevel",
    "Recommendation",
    "RequestModel",
    "Resource",
    "ResponseMeta",
    "ResponseModel",
    "Score10",
    "Score100",
    "Severity",
    "ToolInfo",
    "ToolResult",
]
