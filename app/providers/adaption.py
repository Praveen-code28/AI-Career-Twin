"""Adaption (cloud) adapter.

Uses the official ``adaption`` SDK (``AsyncAdaption``) and its documented
Responses API. We deliberately do **not** pass an undocumented structured-output
parameter: instead the router prompts for JSON and validates it, so the adapter
stays on documented ground and remains portable across providers.

Secrets never appear in exceptions or logs. The SDK reads ``ADAPTION_API_KEY``
when no key is passed, but we pass it explicitly from settings for clarity.
"""

from __future__ import annotations

import json
from collections.abc import Sequence
from typing import Any

try:  # pragma: no cover - exercised only when the SDK is importable
    import adaption
    from adaption import AsyncAdaption
except ImportError:  # pragma: no cover - dependency is declared in requirements
    adaption = None  # type: ignore[assignment]
    AsyncAdaption = None  # type: ignore[assignment,misc]

from app.logging import get_logger
from app.providers.base import (
    Completion,
    ProviderAuthError,
    ProviderError,
    ProviderHealth,
    ProviderOutputError,
    ProviderRateLimitError,
    ProviderTimeoutError,
    ProviderUnavailableError,
    Usage,
)

logger = get_logger(__name__)

_STRUCTURED_HINT = (
    "\n\nReturn ONLY a single JSON object that conforms to the JSON Schema below. "
    "Do not add markdown fences or commentary.\n{schema}"
)


class AdaptionProvider:
    name = "adaption"

    def __init__(
        self,
        *,
        api_key: str | None,
        model: str,
        base_url: str | None = None,
        timeout_seconds: float = 120.0,
        max_retries: int = 2,
    ) -> None:
        self._model = model
        self._client: Any = None
        if adaption is None or AsyncAdaption is None or not api_key:
            return
        kwargs: dict[str, Any] = {
            "api_key": api_key,
            "timeout": timeout_seconds,
            "max_retries": max_retries,
        }
        if base_url:
            kwargs["base_url"] = base_url
        self._client = AsyncAdaption(**kwargs)

    @property
    def configured(self) -> bool:
        return self._client is not None

    @property
    def default_model(self) -> str:
        return self._model

    async def complete(
        self,
        messages: Sequence[dict[str, str]],
        *,
        system: str | None = None,
        temperature: float | None = None,
        max_tokens: int | None = None,
        model: str | None = None,
        json_schema: dict[str, Any] | None = None,
    ) -> Completion:
        if self._client is None:
            raise ProviderAuthError("Adaption is not configured (missing API key).")

        instructions = system or ""
        if json_schema is not None:
            instructions = (
                instructions + _STRUCTURED_HINT.format(schema=json.dumps(json_schema, separators=(",", ":")))
            ).strip()

        transcript = self._render_transcript(messages)
        request: dict[str, Any] = {
            "model": model or self._model,
            "input": transcript,
        }
        if instructions:
            request["instructions"] = instructions
        if max_tokens is not None:
            request["max_output_tokens"] = max_tokens
        if temperature is not None:
            # Temperature is accepted by the Responses API; keep it explicit.
            request["temperature"] = temperature

        try:
            response = await self._client.responses.create(**request)
        except Exception as exc:  # mapped below; SDK exceptions are runtime types
            raise self._map_error(exc) from exc

        content = (getattr(response, "output_text", "") or "").strip()
        if not content:
            raise ProviderOutputError("Adaption returned an empty completion.")

        usage = Usage(
            prompt_tokens=int(getattr(getattr(response, "usage", None), "input_tokens", 0) or 0),
            completion_tokens=int(getattr(getattr(response, "usage", None), "output_tokens", 0) or 0),
        )
        return Completion(
            content=content,
            model=str(getattr(response, "model", request["model"]) or request["model"]),
            provider=self.name,
            usage=usage,
        )

    async def health(self) -> ProviderHealth:
        if self._client is None:
            return ProviderHealth(
                name=self.name,
                available=False,
                detail="Adaption is not configured (missing API key).",
            )
        try:
            page = await self._client.models.list(type="hosted")
            models = [str(getattr(item, "id", item)) for item in (getattr(page, "data", []) or [])]
        except Exception as exc:  # pragma: no cover - network dependent
            return ProviderHealth(name=self.name, available=False, detail=self._safe_detail(exc))
        return ProviderHealth(
            name=self.name,
            available=True,
            detail=None if self._model in models else "Configured model not listed; calls may still work.",
            models=models,
        )

    async def close(self) -> None:
        client = self._client
        if client is None:
            return
        close = getattr(client, "close", None) or getattr(client, "aclose", None)
        if close is not None:
            result = close()
            if hasattr(result, "__await__"):
                await result

    # -- helpers ------------------------------------------------------------
    @staticmethod
    def _render_transcript(messages: Sequence[dict[str, str]]) -> str:
        lines: list[str] = []
        for message in messages:
            role = message.get("role", "user").capitalize()
            lines.append(f"{role}: {message.get('content', '')}")
        return "\n\n".join(lines).strip() or "Respond with a JSON object."

    def _map_error(self, exc: Exception) -> ProviderError:
        if adaption is not None:
            if isinstance(exc, adaption.AuthenticationError):
                return ProviderAuthError("Adaption rejected the API key.")
            if isinstance(exc, adaption.RateLimitError):
                return ProviderRateLimitError("Adaption rate limit exceeded.")
            if isinstance(exc, adaption.APITimeoutError):
                return ProviderTimeoutError("Adaption request timed out.")
            if isinstance(exc, adaption.APIConnectionError):
                return ProviderUnavailableError("Could not reach Adaption.")
            if isinstance(exc, adaption.APIStatusError):
                status = getattr(exc, "status_code", None)
                return ProviderUnavailableError(f"Adaption returned HTTP {status}.")
        return ProviderUnavailableError("Adaption request failed.")

    def _safe_detail(self, exc: Exception) -> str:
        # Never surface response bodies that could contain request content.
        if adaption is not None and isinstance(exc, adaption.AuthenticationError):
            return "Adaption authentication failed."
        if adaption is not None and isinstance(exc, adaption.APIConnectionError):
            return "Could not reach Adaption."
        return type(exc).__name__


__all__ = ["AdaptionProvider"]
