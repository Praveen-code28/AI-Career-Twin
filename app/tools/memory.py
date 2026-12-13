"""Agent memory exposed as a tool.

Agents can recall earlier decisions and observations from the same session,
which is how the platform keeps long-lived context without re-sending every
artefact in every prompt.
"""

from __future__ import annotations

from pydantic import BaseModel, Field

from app.memory.store import MemoryStore
from app.models.tools import MemoryHit, MemoryRecall
from app.tools.base import BaseTool, ToolContext


class MemoryRecallInput(BaseModel):
    session_id: str
    query: str = ""
    agent: str | None = None
    limit: int = Field(default=8, ge=1, le=50)


class MemoryRecallTool(BaseTool):
    name = "memory_recall"
    description = (
        "Recall the most relevant episodic memories for this session, ranked by "
        "keyword overlap, recency and importance."
    )
    tags = frozenset({"memory", "context"})
    input_model = MemoryRecallInput

    def __init__(self, store: MemoryStore) -> None:
        self._store = store

    def should_run(self, context: ToolContext) -> tuple[bool, str | None]:
        if not context.session_id:
            return False, "session-less run"
        return True, None

    def build_input(self, context: ToolContext) -> MemoryRecallInput:
        return MemoryRecallInput(
            session_id=context.session_id,
            query=str(context.get("query") or ""),
            agent=context.get("agent"),
            limit=int(context.get("limit") or 8),
        )

    async def run(self, payload: MemoryRecallInput) -> MemoryRecall:
        records = await self._store.recall(
            payload.session_id,
            agent=payload.agent,
            query=payload.query or None,
            limit=payload.limit,
        )
        return MemoryRecall(
            query=payload.query,
            hits=[
                MemoryHit(
                    agent=record.agent,
                    kind=record.kind,
                    content=record.content,
                    importance=record.importance,
                    created_at=record.created_at,
                )
                for record in records
            ],
        )


__all__ = ["MemoryRecallInput", "MemoryRecallTool"]
