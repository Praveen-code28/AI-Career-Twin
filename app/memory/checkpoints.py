"""LangGraph checkpoint persistence.

The interview loop needs durable, resumable state between HTTP requests. We use
LangGraph's SQLite saver when available and transparently degrade to an
in-process saver so the app still boots on constrained hosts.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from app.logging import get_logger

logger = get_logger(__name__)


class CheckpointManager:
    """Owns the checkpointer lifecycle for compiled graphs.

    Postgres is preferred when a DSN is supplied (production), then a SQLite
    file, then an in-process saver so constrained hosts still boot.
    """

    def __init__(
        self,
        path: Path | str,
        *,
        enabled: bool = True,
        dsn: str | None = None,
    ) -> None:
        self._path = Path(path)
        self._dsn = dsn
        self._enabled = enabled
        self._saver: Any = None
        self._context: Any = None
        self.kind = "disabled"

    @property
    def saver(self) -> Any:
        return self._saver

    async def start(self) -> Any:
        if self._saver is not None:
            return self._saver
        if not self._enabled:
            self._saver = None
            return None

        if self._dsn:
            try:
                from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver

                self._context = AsyncPostgresSaver.from_conn_string(self._dsn)
                self._saver = await self._context.__aenter__()
                await self._saver.setup()
                self.kind = "postgres"
                logger.info("checkpointer_ready", extra={"backend": "postgres"})
                return self._saver
            except Exception as exc:  # pragma: no cover - needs a live database
                logger.warning(
                    "checkpointer_postgres_unavailable",
                    extra={"reason": type(exc).__name__},
                )
                self._context = None
                self._saver = None

        self._path.parent.mkdir(parents=True, exist_ok=True)
        try:
            from langgraph.checkpoint.sqlite.aio import AsyncSqliteSaver

            self._context = AsyncSqliteSaver.from_conn_string(str(self._path))
            self._saver = await self._context.__aenter__()
            self.kind = "sqlite"
            logger.info("checkpointer_ready", extra={"backend": "sqlite", "path": str(self._path)})
        except Exception as exc:  # pragma: no cover - depends on optional wheel
            from langgraph.checkpoint.memory import MemorySaver

            logger.warning(
                "checkpointer_fallback",
                extra={"backend": "memory", "reason": str(exc)[:300]},
            )
            self._saver = MemorySaver()
            self.kind = "memory"
        return self._saver

    async def stop(self) -> None:
        if self._context is not None:
            try:
                await self._context.__aexit__(None, None, None)
            except Exception:  # pragma: no cover - best-effort shutdown
                logger.warning("checkpointer_close_failed")
        self._context = None
        self._saver = None

    async def delete_thread(self, thread_id: str) -> None:
        """Best-effort deletion of a session's checkpoint history."""
        if self._saver is None:
            return
        delete = getattr(self._saver, "adelete_thread", None) or getattr(self._saver, "delete_thread", None)
        if delete is None:
            return
        try:
            result = delete(thread_id)
            if hasattr(result, "__await__"):
                await result
        except Exception:  # pragma: no cover - saver-specific
            logger.debug("checkpoint_thread_delete_skipped", extra={"thread_id": thread_id})


__all__ = ["CheckpointManager"]
