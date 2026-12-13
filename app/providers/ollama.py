"""Ollama adapter.

Delegates transport, model fallback and health reporting to the existing
:class:`app.services.llm.LLMClient`, which already speaks Ollama's HTTP API and
uses a JSON-Schema grammar for structured output. Wrapping it keeps a single
well-tested implementation while presenting the provider-neutral interface.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any

from app.exceptions import ModelUnavailableError
from app.providers.base import (
    Completion,
    ProviderHealth,
    ProviderUnavailableError,
    Usage,
)
from app.services.llm import LLMClient


class OllamaProvider:
    name = "ollama"

    def __init__(self, client: LLMClient) -> None:
        self._client = client

    @property
    def default_model(self) -> str:
        return self._client.configured_model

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
        try:
            result = await self._client.chat(
                list(messages),
                system=system,
                temperature=temperature,
                model=model,
                response_format=json_schema,
                max_tokens=max_tokens,
            )
        except ModelUnavailableError as exc:
            raise ProviderUnavailableError(exc.message, details=exc.details) from exc

        return Completion(
            content=result.content,
            model=result.model,
            provider=self.name,
            usage=Usage(result.usage.prompt_tokens, result.usage.completion_tokens),
            duration_ms=result.duration_ms,
        )

    async def health(self) -> ProviderHealth:
        snapshot = await self._client.health()
        return ProviderHealth(
            name=self.name,
            available=bool(snapshot.get("available")),
            detail=snapshot.get("detail"),
            models=list(snapshot.get("available_models") or []),
            fallback_used=bool(snapshot.get("fallback_used")),
        )

    async def close(self) -> None:
        await self._client.close()


__all__ = ["OllamaProvider"]
