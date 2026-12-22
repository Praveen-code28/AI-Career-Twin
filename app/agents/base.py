"""Base agent runtime.

Agents receive their dependencies explicitly (no globals), which keeps them
unit-testable and lets a graph node run several agents concurrently.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, Any, ClassVar

from app.config import Settings
from app.constants import AgentName, MemoryKind
from app.logging import get_logger
from app.memory.store import MemoryStore
from app.models.common import AgentInfo
from app.providers.base import TaskKind
from app.services.llm import LLMClient, LLMResult
from app.services.text import truncate
from app.tools.router import ToolBundle, ToolRouter

if TYPE_CHECKING:
    from app.providers.router import LLMRouter

logger = get_logger(__name__)

#: Default routing hint per agent. Individual agents can override via
#: ``task_kind``; keeping the map here avoids repeating it in every module.
_TASK_BY_AGENT: dict[str, TaskKind] = {
    AgentName.RESUME_INTELLIGENCE: TaskKind.RESUME_EXTRACTION,
    AgentName.ATS: TaskKind.ATS_DEEP,
    AgentName.CAREER_TWIN: TaskKind.CAREER_TWIN,
    AgentName.FUTURE_TRENDS: TaskKind.FUTURE_SKILLS,
    AgentName.COMPANY_INTELLIGENCE: TaskKind.COMPANY_RESEARCH,
    AgentName.PROJECT_AUDITOR: TaskKind.PROJECT_AUDIT,
    AgentName.HR_INTERVIEWER: TaskKind.INTERVIEW_QUESTION,
    AgentName.TECHNICAL_INTERVIEWER: TaskKind.INTERVIEW_QUESTION,
    AgentName.SYSTEM_DESIGN_INTERVIEWER: TaskKind.INTERVIEW_QUESTION,
    AgentName.BEHAVIORAL_INTERVIEWER: TaskKind.INTERVIEW_QUESTION,
    AgentName.HIRING_MANAGER: TaskKind.INTERVIEW_QUESTION,
    AgentName.ADVERSARIAL: TaskKind.ADVERSARIAL_EVALUATION,
    AgentName.EVALUATOR: TaskKind.INTERVIEW_EVALUATION,
    AgentName.ROADMAP: TaskKind.ROADMAP,
    AgentName.REPORT: TaskKind.REPORT,
}


@dataclass(slots=True)
class AgentDeps:
    """Everything an agent is allowed to touch."""

    llm: LLMClient | LLMRouter
    tools: ToolRouter
    memory: MemoryStore
    settings: Settings


class BaseAgent:
    """Shared behaviour for all 12+ agents."""

    name: ClassVar[str]
    title: ClassVar[str]
    description: ClassVar[str]
    skills: ClassVar[tuple[str, ...]] = ()
    stage: ClassVar[str] = "assessment"
    tool_names: ClassVar[tuple[str, ...]] = ()
    system_prompt: ClassVar[str] = ""
    temperature: ClassVar[float] = 0.2
    #: Routing hint consumed by the hybrid LLM router (local vs. cloud).
    task_kind: ClassVar[TaskKind] = TaskKind.GENERIC

    def __init__(self, deps: AgentDeps) -> None:
        self.deps = deps

    # -- generation ---------------------------------------------------------
    async def think(
        self,
        schema: type,
        *,
        user: str,
        system: str | None = None,
        temperature: float | None = None,
        max_retries: int | None = None,
        max_tokens: int | None = None,
    ) -> LLMResult:
        """Call the model with a JSON-Schema grammar for ``schema``."""
        full_system = self.system_prompt.strip()
        if system:
            full_system = f"{full_system}\n\n{system.strip()}".strip()
        return await self.deps.llm.structured(
            schema,
            system=full_system,
            user=user,
            temperature=self.temperature if temperature is None else temperature,
            max_retries=max_retries,
            max_tokens=max_tokens,
            task=self.routing_task,
        )

    @property
    def routing_task(self) -> TaskKind:
        """The routing hint for this agent's generations."""
        if self.task_kind is not TaskKind.GENERIC:
            return self.task_kind
        return _TASK_BY_AGENT.get(self.name, TaskKind.GENERIC)

    # -- tools --------------------------------------------------------------
    async def gather(
        self,
        *,
        session_id: str,
        payload: dict[str, Any],
        names: list[str] | None = None,
        overrides: dict[str, Any] | None = None,
        timeout: float | None = None,  # noqa: ASYNC109 - forwarded to asyncio.wait_for
    ) -> ToolBundle:
        """Route and execute this agent's tools with failure isolation."""
        selected = list(names if names is not None else self.tool_names)
        bundle = await self.deps.tools.run(
            _context(self.name, session_id, payload),
            names=selected,
            overrides=overrides,
            timeout=timeout,
        )
        for warning in bundle.warnings:
            logger.warning("agent_tool_warning", extra={"agent": self.name, "warning": warning})
        return bundle

    # -- memory -------------------------------------------------------------
    async def remember(
        self,
        session_id: str,
        content: str,
        *,
        kind: MemoryKind | str = MemoryKind.OBSERVATION,
        importance: float = 0.5,
        metadata: dict[str, Any] | None = None,
    ) -> None:
        """Persist an episodic note; memory failures never break a workflow."""
        try:
            await self.deps.memory.remember(
                session_id,
                agent=self.name,
                kind=kind,
                content=truncate(content, 1500),
                metadata=metadata,
                importance=importance,
            )
        except Exception:
            logger.warning("agent_memory_write_failed", extra={"agent": self.name})

    async def recall(self, session_id: str, *, query: str | None = None, limit: int = 6) -> list[str]:
        try:
            records = await self.deps.memory.recall(session_id, query=query, limit=limit)
            return [record.content for record in records]
        except Exception:
            return []

    # -- metadata -----------------------------------------------------------
    def info(self) -> AgentInfo:
        return AgentInfo(
            name=self.name,
            title=self.title,
            description=self.description,
            skills=list(self.skills),
            tools=list(self.tool_names),
            stage=self.stage,
        )


def _context(agent: str, session_id: str, payload: dict[str, Any]):
    from app.tools.base import ToolContext

    return ToolContext(agent=agent, session_id=session_id, payload=payload)


class AgentRegistry:
    """Name-indexed agent collection with interviewer lookup by round."""

    def __init__(self) -> None:
        self._agents: dict[str, BaseAgent] = {}

    def register(self, agent: BaseAgent) -> None:
        self._agents[agent.name] = agent

    def register_all(self, agents: list[BaseAgent]) -> None:
        for agent in agents:
            self.register(agent)

    def get(self, name: str) -> BaseAgent:
        try:
            return self._agents[name]
        except KeyError as exc:  # pragma: no cover - configuration error
            raise KeyError(f"Agent '{name}' is not registered.") from exc

    def maybe(self, name: str) -> BaseAgent | None:
        return self._agents.get(name)

    def all(self) -> list[BaseAgent]:
        return list(self._agents.values())

    def infos(self) -> list[AgentInfo]:
        return [agent.info() for agent in self._agents.values()]


__all__ = ["AgentDeps", "AgentRegistry", "BaseAgent"]
