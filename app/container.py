"""Application composition root.

The container owns every long-lived resource (database, checkpoint saver, model
client, tools, agents, compiled graphs). It is created once by the FastAPI
lifespan and injected into routes, which keeps request handlers thin and makes
integration tests able to swap the LLM or GitHub transport.
"""

from __future__ import annotations

import time
from dataclasses import dataclass, field
from typing import Any

import httpx
from sqlalchemy import select

from app.agents.base import AgentDeps, AgentRegistry
from app.agents.catalog import build_agent_registry
from app.config import Settings
from app.db import entities as db
from app.db.database import Database
from app.graph.context import WorkflowContext
from app.graph.runtime import GraphRuntime
from app.logging import get_logger
from app.memory.checkpoints import CheckpointManager
from app.memory.store import MemoryRecord, MemoryStore
from app.providers.adaption import AdaptionProvider
from app.providers.ollama import OllamaProvider
from app.providers.router import LLMRouter
from app.services.llm import LLMClient
from app.tools.registry import build_tool_registry, close_tools
from app.tools.router import ToolRegistry, ToolRouter

logger = get_logger(__name__)


@dataclass(slots=True)
class HealthReport:
    """Transport-neutral health snapshot consumed by the API layer."""

    status: str
    model: dict[str, Any]
    components: list[dict[str, Any]] = field(default_factory=list)


class Container:
    """Dependency container with an explicit async lifecycle."""

    def __init__(
        self,
        settings: Settings,
        *,
        llm: LLMClient | None = None,
        github_client: httpx.AsyncClient | None = None,
    ) -> None:
        self.settings = settings
        self.database = Database(settings.database_url or "", echo=settings.database_echo)
        self.memory = MemoryStore(settings.database_path, sink=self._mirror_memory)
        self.checkpoints = CheckpointManager(settings.checkpoint_path, dsn=settings.checkpoint_dsn)
        self._owns_llm = llm is None
        self.llm: LLMClient | LLMRouter = llm or self._build_router(settings)
        self._github_client = github_client
        self.tool_registry: ToolRegistry | None = None
        self.tools: ToolRouter | None = None
        self.deps: AgentDeps | None = None
        self.agents: AgentRegistry | None = None
        self.workflow: WorkflowContext | None = None
        self.graphs: GraphRuntime | None = None
        self.started_at = time.time()
        self._started = False

    @staticmethod
    def _build_router(settings: Settings) -> LLMRouter:
        local = OllamaProvider(LLMClient(settings))
        cloud = None
        if settings.adaption_configured:
            cloud = AdaptionProvider(
                api_key=settings.adaption_api_key,
                model=settings.adaption_model,
                base_url=settings.adaption_base_url,
                timeout_seconds=settings.adaption_timeout_seconds,
                max_retries=settings.adaption_max_retries,
            )
        return LLMRouter(settings, local=local, cloud=cloud)

    # -- lifecycle -----------------------------------------------------------
    async def start(self) -> Container:
        if self._started:
            return self
        self.settings.ensure_directories()
        if self.database.url.startswith("sqlite"):
            # SQLite is used for tests and local development; PostgreSQL schema
            # changes are owned by Alembic.
            await self.database.create_all()
        await self.memory.connect()
        await self.checkpoints.start()

        registry = build_tool_registry(self.settings, self.memory, github_client=self._github_client)
        router = ToolRouter(
            registry,
            default_timeout=60.0,
            max_concurrency=max(2, min(8, self.settings.ollama_max_concurrency)),
        )
        deps = AgentDeps(
            llm=self.llm,
            tools=router,
            memory=self.memory,
            settings=self.settings,
        )
        agents = build_agent_registry(deps)
        workflow = WorkflowContext(deps=deps, agents=agents)

        self.tool_registry = registry
        self.tools = router
        self.deps = deps
        self.agents = agents
        self.workflow = workflow
        self.graphs = GraphRuntime(workflow, checkpointer=self.checkpoints)
        self._started = True
        logger.info(
            "container_ready",
            extra={
                "agents": len(agents.all()),
                "tools": len(registry.all()),
                "checkpointer": self.checkpoints.kind,
            },
        )
        return self

    async def _mirror_memory(self, record: MemoryRecord) -> None:
        """Persist an episodic memory into the relational long-term store.

        The SQLite store remains the fast, session-local index. Mirroring into
        ``user_memory`` makes the layer user-scoped and durable in PostgreSQL.
        Sessions created outside the authenticated API (legacy routes) have no
        owner and are intentionally skipped.
        """
        async with self.database.session() as session:
            user_id = await session.scalar(
                select(db.CareerSession.user_id).where(db.CareerSession.session_id == record.session_id)
            )
            if not user_id:
                return
            session.add(
                db.UserMemory(
                    user_id=user_id,
                    session_id=record.session_id,
                    kind=record.kind,
                    agent=record.agent,
                    content=record.content,
                    importance=record.importance,
                    metadata=record.metadata,
                    created_at=record.created_at,
                )
            )

    async def close(self) -> None:
        if self.tool_registry is not None:
            await close_tools(self.tool_registry)
        if self._owns_llm:
            await self.llm.close()
        await self.checkpoints.stop()
        await self.memory.close()
        await self.database.dispose()
        self._started = False

    async def __aenter__(self) -> Container:
        return await self.start()

    async def __aexit__(self, *_: object) -> None:
        await self.close()

    # -- accessors -----------------------------------------------------------
    @property
    def is_started(self) -> bool:
        return self._started

    @property
    def graphs_ready(self) -> GraphRuntime:
        if self.graphs is None:  # pragma: no cover - configuration error
            raise RuntimeError("Container.start() must be awaited before use.")
        return self.graphs

    @property
    def uptime_seconds(self) -> float:
        return round(time.time() - self.started_at, 2)

    # -- health --------------------------------------------------------------
    async def health(self) -> HealthReport:
        model_health = await self.llm.health()
        components: list[dict[str, Any]] = []

        database_ok = True
        database_detail: str | None = None
        try:
            await self.memory.artifact_counts("__health_probe__")
        except Exception as exc:
            database_ok = False
            database_detail = str(exc)[:300]
        components.append(
            {
                "name": "database",
                "status": "ok" if database_ok else "error",
                "detail": database_detail or str(self.settings.database_path),
            }
        )
        components.append(
            {
                "name": "checkpointer",
                "status": "ok" if self.checkpoints.kind != "disabled" else "disabled",
                "detail": self.checkpoints.kind,
            }
        )
        components.append(
            {
                "name": "model",
                "status": "ok" if model_health.get("available") else "degraded",
                "detail": model_health.get("detail"),
            }
        )

        healthy = database_ok and bool(model_health.get("available"))
        return HealthReport(
            status="ok" if healthy else "degraded",
            model=model_health,
            components=components,
        )


async def build_container(
    settings: Settings,
    *,
    llm: LLMClient | None = None,
    github_client: httpx.AsyncClient | None = None,
) -> Container:
    return await Container(settings, llm=llm, github_client=github_client).start()


__all__ = ["Container", "HealthReport", "build_container"]
