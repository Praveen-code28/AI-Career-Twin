"""Tool registry and routing.

Routing resolves an agent's *needs* (names or capability tags) against the
registry, executes the selected tools concurrently with individual time
budgets, and returns a typed bundle. Failures are isolated per tool and
surfaced to the agent as warnings.
"""

from __future__ import annotations

import asyncio
from collections.abc import Iterable
from dataclasses import dataclass, field
from typing import Any

from app.exceptions import ConfigurationError, ToolExecutionError
from app.logging import get_logger
from app.models.common import ToolInfo, ToolResult
from app.tools.base import BaseTool, ToolContext

logger = get_logger(__name__)


class ToolRegistry:
    """Name-indexed collection of tool instances."""

    def __init__(self) -> None:
        self._tools: dict[str, BaseTool] = {}

    def register(self, tool: BaseTool, *, replace: bool = False) -> None:
        if tool.name in self._tools and not replace:
            raise ConfigurationError(f"Tool '{tool.name}' is already registered.")
        self._tools[tool.name] = tool

    def register_all(self, tools: Iterable[BaseTool]) -> None:
        for tool in tools:
            self.register(tool)

    def get(self, name: str) -> BaseTool:
        try:
            return self._tools[name]
        except KeyError as exc:
            raise ConfigurationError(f"Unknown tool '{name}'.") from exc

    def has(self, name: str) -> bool:
        return name in self._tools

    def all(self) -> list[BaseTool]:
        return list(self._tools.values())

    def by_tags(self, tags: Iterable[str]) -> list[BaseTool]:
        wanted = set(tags)
        return [tool for tool in self._tools.values() if wanted & tool.tags]

    def specs(self) -> list[ToolInfo]:
        return [tool.spec() for tool in self._tools.values()]


@dataclass(slots=True)
class ToolBundle:
    """Outputs plus execution metadata for one routing decision."""

    outputs: dict[str, Any] = field(default_factory=dict)
    results: list[ToolResult] = field(default_factory=list)

    def get(self, name: str, default: Any = None) -> Any:
        return self.outputs.get(name, default)

    def has(self, name: str) -> bool:
        return self.outputs.get(name) is not None

    def require(self, name: str) -> Any:
        output = self.outputs.get(name)
        if output is None:
            failure = next((r for r in self.results if r.tool == name), None)
            raise ToolExecutionError(
                f"Tool '{name}' did not produce an output.",
                details={"reason": failure.error if failure else "tool not selected"},
            )
        return output

    @property
    def warnings(self) -> list[str]:
        messages: list[str] = []
        for result in self.results:
            if result.error:
                messages.append(f"{result.tool}: {result.error}")
            elif result.skipped_reason:
                messages.append(f"{result.tool} skipped: {result.skipped_reason}")
        return messages

    def trace(self) -> list[dict[str, Any]]:
        return [result.model_dump(mode="json") for result in self.results]


class ToolRouter:
    """Selects and executes tools for an agent."""

    def __init__(
        self,
        registry: ToolRegistry,
        *,
        default_timeout: float = 60.0,
        max_concurrency: int = 4,
    ) -> None:
        self._registry = registry
        self._default_timeout = default_timeout
        self._semaphore = asyncio.Semaphore(max_concurrency)

    @property
    def registry(self) -> ToolRegistry:
        return self._registry

    def select(
        self,
        *,
        names: Iterable[str] | None = None,
        tags: Iterable[str] | None = None,
    ) -> list[BaseTool]:
        selected: dict[str, BaseTool] = {}
        if names:
            for name in names:
                selected[name] = self._registry.get(name)
        if tags:
            for tool in self._registry.by_tags(tags):
                selected.setdefault(tool.name, tool)
        return list(selected.values())

    async def run(
        self,
        context: ToolContext,
        *,
        names: Iterable[str] | None = None,
        tags: Iterable[str] | None = None,
        overrides: dict[str, Any] | None = None,
        timeout: float | None = None,  # noqa: ASYNC109 - per-run budget, not a sleep
    ) -> ToolBundle:
        tools = self.select(names=names, tags=tags)
        if not tools:
            return ToolBundle()

        if overrides:
            context = context.merged(overrides)

        logger.debug(
            "tool_routing",
            extra={
                "agent": context.agent,
                "tools": [tool.name for tool in tools],
            },
        )

        async def execute(tool: BaseTool) -> tuple[str, Any | None, ToolResult]:
            async with self._semaphore:
                output, result = await tool.execute(context, timeout=timeout or self._default_timeout)
            return tool.name, output, result

        outcomes = await asyncio.gather(*(execute(tool) for tool in tools))
        bundle = ToolBundle()
        for name, output, result in outcomes:
            bundle.results.append(result)
            if output is not None:
                bundle.outputs[name] = output
        return bundle


__all__ = ["ToolBundle", "ToolRegistry", "ToolRouter"]
