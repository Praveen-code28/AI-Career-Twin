"""Helpers shared by graph nodes."""

from __future__ import annotations

import uuid
from collections.abc import Mapping
from typing import Any, TypeVar

from pydantic import BaseModel, ValidationError

from app.exceptions import AgentExecutionError
from app.services.serialization import to_jsonable

ModelT = TypeVar("ModelT", bound=BaseModel)


def dump(model: BaseModel) -> dict[str, Any]:
    """Serialise a model for storage in graph state."""
    payload = to_jsonable(model)
    if not isinstance(payload, dict):  # pragma: no cover - defensive
        raise AgentExecutionError("Expected a JSON object from the model.")
    return payload


def load(model: type[ModelT], payload: Any, *, what: str = "graph state") -> ModelT:
    """Validate a state payload back into a model with a precise error."""
    if payload is None:
        raise AgentExecutionError(f"Missing {what}.")
    try:
        return model.model_validate(payload)
    except ValidationError as exc:
        raise AgentExecutionError(
            f"Corrupted {what}; it could not be validated.",
            details={"errors": exc.errors()[:5]},
        ) from exc


def require(state: Mapping[str, Any], key: str) -> Any:
    value = state.get(key)
    if value in (None, "", [], {}):
        raise AgentExecutionError(
            "Workflow state is incomplete.",
            details={"missing": key},
        )
    return value


def new_id(prefix: str) -> str:
    return f"{prefix}_{uuid.uuid4().hex[:12]}"


__all__ = ["dump", "load", "new_id", "require"]
