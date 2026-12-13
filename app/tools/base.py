"""Tool abstraction: typed inputs/outputs, guarded execution, trace metadata.

Tools are the *only* way agents touch the outside world (files, GitHub, curated
knowledge bases, memory). Keeping them behind this interface makes routing,
timeouts and failure isolation uniform — an agent never crashes because one
data source is down.
"""

from __future__ import annotations

import asyncio
import time
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any, ClassVar

from pydantic import BaseModel

from app.exceptions import CareerTwinError, ToolSkippedError, ToolTimeoutError
from app.logging import get_logger
from app.models.common import ToolInfo, ToolResult
from app.services.serialization import to_jsonable

logger = get_logger(__name__)


@dataclass(slots=True)
class ToolContext:
    """Everything a tool may need about the current run."""

    agent: str
    session_id: str
    payload: dict[str, Any] = field(default_factory=dict)

    def get(self, key: str, default: Any = None) -> Any:
        return self.payload.get(key, default)

    def require(self, key: str) -> Any:
        value = self.payload.get(key)
        if value in (None, "", [], {}):
            raise ToolSkippedError(f"Missing required tool input: '{key}'.")
        return value

    def merged(self, extra: dict[str, Any]) -> ToolContext:
        return ToolContext(
            agent=self.agent,
            session_id=self.session_id,
            payload={**self.payload, **extra},
        )


class BaseTool(ABC):
    """Base class for all tools.

    Subclasses declare ``name``, ``description``, ``tags`` and ``input_model``.
    ``execute`` wraps ``run`` with timing, timeout and error isolation.
    """

    name: ClassVar[str]
    description: ClassVar[str]
    tags: ClassVar[frozenset[str]] = frozenset()
    requires: ClassVar[tuple[str, ...]] = ()
    input_model: ClassVar[type[BaseModel]]
    output_model: ClassVar[type[BaseModel] | None] = None

    def should_run(self, context: ToolContext) -> tuple[bool, str | None]:
        """Return ``(should_run, skip_reason)``. Defaults to always running."""
        return True, None

    @abstractmethod
    def build_input(self, context: ToolContext) -> BaseModel:
        """Map the generic context onto this tool's typed input."""

    @abstractmethod
    async def run(self, payload: BaseModel) -> Any:
        """Perform the work and return a Pydantic model (or JSON-able value)."""

    async def execute(
        self,
        context: ToolContext,
        *,
        timeout: float | None = None,  # noqa: ASYNC109
    ) -> tuple[Any | None, ToolResult]:
        should_run, reason = self.should_run(context)
        if not should_run:
            return None, ToolResult(tool=self.name, ok=False, skipped_reason=reason or "not applicable")

        started = time.perf_counter()
        try:
            payload = self.build_input(context)
            if not isinstance(payload, BaseModel):
                payload = self.input_model.model_validate(payload)
            output = await asyncio.wait_for(self.run(payload), timeout=timeout)
        except ToolSkippedError as exc:
            return None, ToolResult(tool=self.name, ok=False, skipped_reason=exc.message, duration_ms=_elapsed(started))
        except TimeoutError:
            logger.warning("tool_timeout", extra={"tool": self.name, "agent": context.agent})
            error = ToolTimeoutError(
                f"Tool '{self.name}' exceeded {timeout or 0:.0f}s.",
                details={"tool": self.name},
            )
            return None, ToolResult(tool=self.name, ok=False, error=error.message, duration_ms=_elapsed(started))
        except CareerTwinError as exc:
            logger.warning(
                "tool_failed",
                extra={"tool": self.name, "code": exc.code, "error": exc.message},
            )
            return None, ToolResult(
                tool=self.name,
                ok=False,
                error=exc.message,
                duration_ms=_elapsed(started),
            )
        except Exception as exc:
            logger.exception("tool_crashed", extra={"tool": self.name, "agent": context.agent})
            return None, ToolResult(
                tool=self.name,
                ok=False,
                error=f"{type(exc).__name__}: {exc}",
                duration_ms=_elapsed(started),
            )

        duration = _elapsed(started)
        logger.debug("tool_ok", extra={"tool": self.name, "duration_ms": duration})
        return output, ToolResult(
            tool=self.name,
            ok=True,
            duration_ms=duration,
            preview=_preview(output),
        )

    def spec(self) -> ToolInfo:
        return ToolInfo(
            name=self.name,
            description=self.description,
            tags=sorted(self.tags),
            requires=list(self.requires),
        )


def _elapsed(started: float) -> int:
    return int((time.perf_counter() - started) * 1000)


def _preview(output: Any, limit: int = 240) -> str:
    try:
        text = to_jsonable(output)
        rendered = str(text)
    except Exception:  # pragma: no cover - defensive
        rendered = repr(output)
    return rendered[:limit]


__all__ = ["BaseTool", "ToolContext"]
