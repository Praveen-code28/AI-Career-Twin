"""Provider-neutral contracts for language model inference.

The rest of the application depends on these small types rather than on a
specific vendor SDK. That keeps Ollama and Adaption interchangeable, makes the
router testable, and stops provider-specific response shapes leaking into
agents or the API.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass, field
from enum import StrEnum
from typing import Any, Protocol, runtime_checkable


class TaskKind(StrEnum):
    """The kind of generation being requested.

    The router maps each kind to a provider using coarse complexity: routine,
    structured extraction stays local; open-ended reasoning can use the cloud
    when the caller consents.
    """

    RESUME_EXTRACTION = "resume_extraction"
    ATS_BASIC = "ats_basic"
    ATS_DEEP = "ats_deep"
    CAREER_TWIN = "career_twin"
    FUTURE_SKILLS = "future_skills"
    COMPANY_RESEARCH = "company_research"
    PROJECT_AUDIT = "project_audit"
    INTERVIEW_QUESTION = "interview_question"
    INTERVIEW_EVALUATION = "interview_evaluation"
    SYSTEM_DESIGN_EVALUATION = "system_design_evaluation"
    ADVERSARIAL_EVALUATION = "adversarial_evaluation"
    ROADMAP = "roadmap"
    REPORT = "report"
    GENERIC = "generic"


#: Task kinds the cloud provider is preferred for, before consent gating.
CLOUD_PREFERRED_TASKS: frozenset[TaskKind] = frozenset(
    {
        TaskKind.ATS_DEEP,
        TaskKind.CAREER_TWIN,
        TaskKind.FUTURE_SKILLS,
        TaskKind.COMPANY_RESEARCH,
        TaskKind.INTERVIEW_EVALUATION,
        TaskKind.SYSTEM_DESIGN_EVALUATION,
        TaskKind.ADVERSARIAL_EVALUATION,
        TaskKind.ROADMAP,
        TaskKind.REPORT,
    }
)

#: Task kinds that transmit personal profile data and therefore require opt-in.
PERSONAL_DATA_TASKS: frozenset[TaskKind] = frozenset(
    {
        TaskKind.RESUME_EXTRACTION,
        TaskKind.ATS_BASIC,
        TaskKind.ATS_DEEP,
        TaskKind.CAREER_TWIN,
        TaskKind.INTERVIEW_EVALUATION,
        TaskKind.SYSTEM_DESIGN_EVALUATION,
        TaskKind.ADVERSARIAL_EVALUATION,
        TaskKind.ROADMAP,
        TaskKind.REPORT,
    }
)


class ProviderError(Exception):
    """Base class for provider failures surfaced by an adapter."""

    code = "provider_error"

    def __init__(self, message: str, *, details: dict[str, Any] | None = None) -> None:
        self.message = message
        self.details = details or {}
        super().__init__(message)


class ProviderUnavailableError(ProviderError):
    code = "provider_unavailable"


class ProviderAuthError(ProviderError):
    code = "provider_auth_failed"


class ProviderRateLimitError(ProviderError):
    code = "provider_rate_limited"


class ProviderTimeoutError(ProviderError):
    code = "provider_timeout"


class ProviderOutputError(ProviderError):
    code = "provider_output_invalid"


@dataclass(slots=True)
class Usage:
    prompt_tokens: int = 0
    completion_tokens: int = 0

    @property
    def total_tokens(self) -> int:
        return self.prompt_tokens + self.completion_tokens


@dataclass(slots=True)
class Completion:
    """A single completion plus provenance, before schema validation."""

    content: str
    model: str
    provider: str
    usage: Usage = field(default_factory=Usage)
    duration_ms: int = 0
    attempts: int = 1


@dataclass(slots=True)
class ProviderHealth:
    name: str
    available: bool
    detail: str | None = None
    models: list[str] = field(default_factory=list)
    fallback_used: bool = False

    def as_dict(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "available": self.available,
            "detail": self.detail,
            "models": self.models,
            "fallback_used": self.fallback_used,
        }


@runtime_checkable
class LLMProvider(Protocol):
    """Minimal surface every inference backend must implement."""

    name: str

    @property
    def default_model(self) -> str: ...

    async def complete(
        self,
        messages: Sequence[dict[str, str]],
        *,
        system: str | None = None,
        temperature: float | None = None,
        max_tokens: int | None = None,
        model: str | None = None,
        json_schema: dict[str, Any] | None = None,
    ) -> Completion: ...

    async def health(self) -> ProviderHealth: ...

    async def close(self) -> None: ...


__all__ = [
    "CLOUD_PREFERRED_TASKS",
    "PERSONAL_DATA_TASKS",
    "Completion",
    "LLMProvider",
    "ProviderAuthError",
    "ProviderError",
    "ProviderHealth",
    "ProviderOutputError",
    "ProviderRateLimitError",
    "ProviderTimeoutError",
    "ProviderUnavailableError",
    "TaskKind",
    "Usage",
]
