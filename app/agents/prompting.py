"""Prompt helpers that keep context bounded and readable for small models."""

from __future__ import annotations

import json
from collections.abc import Iterable
from typing import Any

from app.services.serialization import to_jsonable
from app.services.text import truncate


def prompt_json(value: Any, *, max_chars: int = 9000) -> str:
    """Serialise a Pydantic model or mapping for inclusion in a prompt."""
    rendered = json.dumps(to_jsonable(value), ensure_ascii=False, indent=1)
    return truncate(rendered, max_chars)


def prompt_list(items: Iterable[str], *, empty: str = "None.", max_items: int = 40) -> str:
    values = [str(item).strip() for item in items if str(item).strip()][:max_items]
    if not values:
        return empty
    return "\n".join(f"- {value}" for value in values)


def join_sections(*sections: tuple[str, str]) -> str:
    parts: list[str] = []
    for heading, body in sections:
        if body and body.strip():
            parts.append(f"## {heading}\n{body.strip()}")
    return "\n\n".join(parts)


__all__ = ["join_sections", "prompt_json", "prompt_list"]
