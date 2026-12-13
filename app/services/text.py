"""Service-layer utilities shared by agents and tools."""

from __future__ import annotations

import re
from collections.abc import Iterable
from datetime import UTC, datetime

_WHITESPACE = re.compile(r"[ \t]+")
_BLANK_LINES = re.compile(r"\n{3,}")


def normalise_text(text: str) -> str:
    """Collapse whitespace while preserving paragraph structure."""
    text = text.replace("\r\n", "\n").replace("\r", "\n").replace("\x00", " ")
    text = _WHITESPACE.sub(" ", text)
    return _BLANK_LINES.sub("\n\n", text).strip()


def truncate(text: str, max_chars: int, *, suffix: str = "\n…[truncated]") -> str:
    if max_chars <= 0 or len(text) <= max_chars:
        return text
    return text[: max_chars - len(suffix)] + suffix


def utc_now() -> datetime:
    return datetime.now(UTC)


def slugify(value: str, *, max_length: int = 60) -> str:
    cleaned = re.sub(r"[^a-zA-Z0-9]+", "-", value).strip("-").lower()
    return cleaned[:max_length] or "item"


def unique_preserving_order(items: Iterable[str]) -> list[str]:
    seen: set[str] = set()
    result: list[str] = []
    for item in items:
        key = item.strip().lower()
        if key and key not in seen:
            seen.add(key)
            result.append(item.strip())
    return result


def clamp(value: float, low: float, high: float) -> float:
    return max(low, min(high, value))


def percentage(part: float, whole: float) -> float:
    if whole <= 0:
        return 0.0
    return clamp(part / whole * 100.0, 0.0, 100.0)


__all__ = [
    "clamp",
    "normalise_text",
    "percentage",
    "slugify",
    "truncate",
    "unique_preserving_order",
    "utc_now",
]
