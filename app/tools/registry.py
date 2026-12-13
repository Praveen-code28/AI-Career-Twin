"""Tool registry composition root."""

from __future__ import annotations

import contextlib

import httpx

from app.config import Settings
from app.memory.store import MemoryStore
from app.tools.ats import ATSScorerTool
from app.tools.github import GitHubRepoAnalyzerTool
from app.tools.knowledge import (
    CompanyResearchTool,
    MarketOutlookTool,
    RoleRequirementsTool,
    SkillNormalizerTool,
    TrendSignalsTool,
)
from app.tools.memory import MemoryRecallTool
from app.tools.quality import CodeQualityScorerTool
from app.tools.resume_parser import ResumeParserTool
from app.tools.router import ToolRegistry


def build_tool_registry(
    settings: Settings,
    memory: MemoryStore,
    *,
    github_client: httpx.AsyncClient | None = None,
) -> ToolRegistry:
    registry = ToolRegistry()
    registry.register_all(
        [
            ResumeParserTool(),
            SkillNormalizerTool(),
            ATSScorerTool(),
            RoleRequirementsTool(),
            MarketOutlookTool(),
            CompanyResearchTool(),
            TrendSignalsTool(),
            GitHubRepoAnalyzerTool(settings, client=github_client),
            CodeQualityScorerTool(),
            MemoryRecallTool(memory),
        ]
    )
    return registry


async def close_tools(registry: ToolRegistry) -> None:
    for tool in registry.all():
        closer = getattr(tool, "aclose", None)
        if closer is not None:
            with contextlib.suppress(Exception):  # pragma: no cover - shutdown best effort
                await closer()


__all__ = ["build_tool_registry", "close_tools"]
