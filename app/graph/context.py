"""Dependencies shared by workflow builders."""

from __future__ import annotations

from dataclasses import dataclass

from app.agents.base import AgentDeps, AgentRegistry


@dataclass(slots=True)
class WorkflowContext:
    """Everything a graph node may use, injected instead of imported."""

    deps: AgentDeps
    agents: AgentRegistry

    @property
    def memory(self):
        return self.deps.memory

    @property
    def tools(self):
        return self.deps.tools

    @property
    def settings(self):
        return self.deps.settings


__all__ = ["WorkflowContext"]
