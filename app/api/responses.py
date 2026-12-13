"""Response construction helpers."""

from __future__ import annotations

import time

from app.models.common import ResponseMeta


def response_meta(
    *,
    request_id: str,
    session_id: str | None,
    started: float | None = None,
    model: str | None = None,
    warnings: list[str] | None = None,
) -> ResponseMeta:
    duration_ms = int((time.perf_counter() - started) * 1000) if started else 0
    return ResponseMeta(
        request_id=request_id,
        session_id=session_id,
        model=model,
        duration_ms=max(0, duration_ms),
        warnings=dedupe(warnings or []),
    )


def dedupe(values: list[str]) -> list[str]:
    seen: set[str] = set()
    result: list[str] = []
    for value in values:
        text = str(value).strip()
        if text and text not in seen:
            seen.add(text)
            result.append(text)
    return result


__all__ = ["dedupe", "response_meta"]
