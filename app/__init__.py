"""CareerTwin AI — a multi-agent career simulation platform.

The package is organised in layers:

``models``   Pydantic contracts (also used as JSON-Schema grammars for the LLM)
``tools``    deterministic capabilities behind a uniform, guarded interface
``agents``   LLM reasoning over tool outputs, with per-agent memory
``graph``    LangGraph workflows for every user-facing journey
``api``      FastAPI transport layer
``memory``   SQLite persistence for artefacts, memories and checkpoints
``services`` provider clients and shared utilities
"""

__version__ = "1.0.0"

__all__ = ["__version__"]
