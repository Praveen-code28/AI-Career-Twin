"""Ollama model client with structured outputs, retries and model fallback.

We intentionally talk to Ollama's HTTP API rather than a higher-level wrapper:

* ``format`` accepts a JSON Schema, which enables *grammar-constrained*
  generation instead of best-effort JSON. This is what makes a 7B model
  reliable enough for multi-agent pipelines.
* Model resolution (including fallback) and health checks need first-class
  error handling that generic wrappers hide.
* Tests can inject an ``httpx.MockTransport``; no live model is required.

The public surface is deliberately small: :meth:`LLMClient.structured`,
:meth:`LLMClient.chat` and :meth:`LLMClient.health`.
"""

from __future__ import annotations

import asyncio
import json
import time
from dataclasses import dataclass, field
from typing import Any, Generic, TypeVar

import httpx
from pydantic import BaseModel, ValidationError

from app.config import Settings
from app.exceptions import LLMOutputError, ModelUnavailableError
from app.logging import get_logger

logger = get_logger(__name__)

TModel = TypeVar("TModel", bound=BaseModel)

_JSON_FENCE_PATTERN = "```"

STRUCTURED_SYSTEM_SUFFIX = """
You are a component in an automated pipeline. Return ONLY a single JSON object
that validates against the provided JSON Schema. Rules:
- No markdown, no code fences, no commentary before or after the JSON.
- Every required field must be present.
- Use only the enumerated values allowed by the schema.
- Prefer specific, evidence-grounded statements over generic advice.
- Never invent facts that are not supported by the input.
""".strip()


@dataclass(slots=True)
class LLMUsage:
    prompt_tokens: int = 0
    completion_tokens: int = 0

    @property
    def total_tokens(self) -> int:
        return self.prompt_tokens + self.completion_tokens


@dataclass(slots=True)
class LLMResult(Generic[TModel]):
    """A validated structured response plus provenance metadata."""

    value: TModel
    model: str
    usage: LLMUsage = field(default_factory=LLMUsage)
    duration_ms: int = 0
    attempts: int = 1


@dataclass(slots=True)
class ChatResult:
    content: str
    model: str
    usage: LLMUsage = field(default_factory=LLMUsage)
    duration_ms: int = 0


class LLMClient:
    """Async Ollama client.

    Parameters
    ----------
    settings:
        Application settings (base URL, default model, timeouts).
    transport:
        Optional ``httpx`` transport injection point used by tests.
    """

    def __init__(
        self,
        settings: Settings,
        *,
        transport: httpx.AsyncBaseTransport | None = None,
        client: httpx.AsyncClient | None = None,
    ) -> None:
        self._settings = settings
        self._model = settings.ollama_model
        self._fallback_models = settings.ollama_fallback_models
        self._fallback_active = False
        self._models_cache: list[str] = []
        self._models_cached_at = 0.0
        self._semaphore = asyncio.Semaphore(settings.ollama_max_concurrency)
        self._owns_client = client is None
        self._client = client or httpx.AsyncClient(
            base_url=settings.ollama_base_url.rstrip("/"),
            timeout=httpx.Timeout(settings.ollama_timeout_seconds, connect=5.0),
            transport=transport,
            headers={"Content-Type": "application/json"},
        )

    # -- lifecycle ----------------------------------------------------------
    async def close(self) -> None:
        if self._owns_client:
            await self._client.aclose()

    @property
    def base_url(self) -> str:
        return str(self._client.base_url).rstrip("/")

    @property
    def configured_model(self) -> str:
        return self._model

    @property
    def active_model(self) -> str:
        return self._model

    # -- model discovery ----------------------------------------------------
    async def list_models(self, *, refresh: bool = False) -> list[str]:
        """Return locally available model names, cached for 30 seconds."""
        now = time.monotonic()
        if not refresh and self._models_cache and now - self._models_cached_at < 30:
            return self._models_cache

        try:
            response = await self._client.get("/api/tags")
            response.raise_for_status()
            payload = response.json()
        except httpx.HTTPError as exc:
            raise ModelUnavailableError(
                "Could not reach the Ollama server.",
                details={"base_url": self.base_url, "reason": str(exc)},
            ) from exc

        names = [entry.get("name", "") for entry in payload.get("models", []) if entry.get("name")]
        self._models_cache = names
        self._models_cached_at = now
        return names

    async def _resolve_model(self) -> str:
        """Pick the configured model, falling back through the list if not pulled."""
        if self._fallback_active:
            return self._model

        try:
            available = await self.list_models()
        except ModelUnavailableError:
            # Let the chat call surface a precise connection error.
            return self._model

        if not available or self._model in available or f"{self._model}:latest" in available:
            return self._model

        # Try each fallback model in order
        for fallback in self._fallback_models:
            if fallback and fallback in available:
                logger.warning(
                    "model_fallback_activated",
                    extra={"requested": self._model, "fallback": fallback},
                )
                self._model = fallback
                self._fallback_active = True
                return fallback

        raise ModelUnavailableError(
            f"Model '{self._model}' is not available in Ollama.",
            details={
                "model": self._model,
                "available_models": available,
                "hint": f"Run `ollama pull {self._model}` or configure CARREERTWIN_OLLAMA_MODEL.",
            },
        )

    async def health(self) -> dict[str, Any]:
        """Return an operator-friendly snapshot of provider health."""
        try:
            available_models = await self.list_models(refresh=True)
            exists = self._model in available_models or f"{self._model}:latest" in available_models
            active = self._model
            if not exists:
                # Check fallback models
                for fallback in self._fallback_models:
                    if fallback and fallback in available_models:
                        active = fallback
                        break
            return {
                "available": active in available_models,
                "requested_model": self._settings.ollama_model,
                "active_model": active if active in available_models else None,
                "available_models": available_models,
                "fallback_used": bool(active != self._settings.ollama_model),
                "detail": None if exists else "Configured model is not pulled locally.",
            }
        except ModelUnavailableError as exc:
            return {
                "available": False,
                "requested_model": self._settings.ollama_model,
                "active_model": None,
                "available_models": [],
                "fallback_used": False,
                "detail": exc.message,
            }

    # -- chat ---------------------------------------------------------------
    async def chat(
        self,
        messages: list[dict[str, str]],
        *,
        system: str | None = None,
        temperature: float | None = None,
        model: str | None = None,
        response_format: dict[str, Any] | str | None = None,
        max_tokens: int | None = None,
    ) -> ChatResult:
        """Run a single chat completion with transient-error retries."""
        resolved_model = model or await self._resolve_model()
        payload: dict[str, Any] = {
            "model": resolved_model,
            "messages": ([{"role": "system", "content": system}] if system else []) + messages,
            "stream": False,
            "keep_alive": self._settings.ollama_keep_alive,
            "options": {
                "temperature": (self._settings.llm_temperature if temperature is None else temperature),
                "num_ctx": self._settings.ollama_num_ctx,
                "num_predict": max_tokens or self._settings.ollama_num_predict,
            },
        }
        if response_format is not None:
            payload["format"] = response_format

        started = time.perf_counter()
        last_error: Exception | None = None
        attempts = self._settings.llm_max_retries + 1

        for attempt in range(1, attempts + 1):
            try:
                async with self._semaphore:
                    response = await self._client.post("/api/chat", json=payload)
            except (httpx.ConnectError, httpx.ReadTimeout, httpx.RemoteProtocolError) as exc:
                last_error = exc
                if attempt < attempts:
                    await asyncio.sleep(0.75 * attempt)
                    continue
                raise ModelUnavailableError(
                    "The Ollama server did not respond in time.",
                    details={"base_url": self.base_url, "reason": str(exc)},
                ) from exc

            if response.status_code == 404:
                detail = response.text[:500]
                raise ModelUnavailableError(
                    f"Ollama could not find model '{resolved_model}'.",
                    details={"model": resolved_model, "hint": detail},
                )
            if response.status_code >= 500:
                last_error = RuntimeError(response.text[:500])
                if attempt < attempts:
                    await asyncio.sleep(0.75 * attempt)
                    continue
                raise ModelUnavailableError(
                    "Ollama returned a server error.",
                    details={"status": response.status_code, "body": response.text[:500]},
                )
            if response.status_code >= 400:
                raise ModelUnavailableError(
                    "Ollama rejected the request.",
                    details={"status": response.status_code, "body": response.text[:800]},
                )

            data = response.json()
            message = data.get("message") or {}
            content = (message.get("content") or "").strip()
            if not content:
                last_error = LLMOutputError("Ollama returned an empty completion.")
                if attempt < attempts:
                    await asyncio.sleep(0.5 * attempt)
                    continue
                raise last_error

            usage = LLMUsage(
                prompt_tokens=int(data.get("prompt_eval_count") or 0),
                completion_tokens=int(data.get("eval_count") or 0),
            )
            duration_ms = int((time.perf_counter() - started) * 1000)
            logger.debug(
                "llm_completion",
                extra={
                    "model": data.get("model", resolved_model),
                    "duration_ms": duration_ms,
                    "prompt_tokens": usage.prompt_tokens,
                    "completion_tokens": usage.completion_tokens,
                    "attempts": attempt,
                },
            )
            return ChatResult(
                content=content,
                model=data.get("model", resolved_model),
                usage=usage,
                duration_ms=duration_ms,
            )

        raise ModelUnavailableError("The model provider failed after retries.", details={"reason": str(last_error)})

    # -- structured output --------------------------------------------------
    async def structured(
        self,
        schema: type[TModel],
        *,
        system: str,
        user: str,
        temperature: float | None = None,
        max_retries: int | None = None,
        max_tokens: int | None = None,
        task: str | None = None,  # routing hint; ignored by the local client
    ) -> LLMResult[TModel]:
        """Generate and validate a Pydantic model using a JSON-Schema grammar.

        On validation failure the error is fed back to the model for a bounded
        number of repair attempts. This is essential for small local models.
        """
        retries = self._settings.llm_max_retries if max_retries is None else max_retries
        json_schema = schema.model_json_schema()
        system_prompt = f"{system.strip()}\n\n{STRUCTURED_SYSTEM_SUFFIX}"
        conversation: list[dict[str, str]] = [
            {
                "role": "user",
                "content": (
                    f"{user.strip()}\n\n"
                    "Respond with a single JSON object that conforms to this JSON Schema:\n"
                    f"{json.dumps(json_schema, separators=(',', ':'))}"
                ),
            }
        ]

        started = time.perf_counter()
        last_error: Exception | None = None
        total_prompt_tokens = 0
        total_completion_tokens = 0
        model_used = self._model

        for attempt in range(1, retries + 2):
            attempt_temperature = (
                temperature
                if attempt == 1 or temperature is None
                else max(0.0, (temperature or self._settings.llm_temperature) * 0.4)
            )
            result = await self.chat(
                conversation,
                system=system_prompt,
                temperature=attempt_temperature,
                response_format=json_schema,
                max_tokens=max_tokens,
            )
            model_used = result.model
            total_prompt_tokens += result.usage.prompt_tokens
            total_completion_tokens += result.usage.completion_tokens

            try:
                payload = _loads_json(result.content)
                value = schema.model_validate(payload)
            except (ValidationError, ValueError) as exc:
                last_error = exc
                logger.warning(
                    "structured_output_invalid",
                    extra={
                        "schema": schema.__name__,
                        "attempt": attempt,
                        "error": str(exc)[:600],
                    },
                )
                conversation.append({"role": "assistant", "content": result.content[:6000]})
                conversation.append(
                    {
                        "role": "user",
                        "content": (
                            "That JSON was rejected by validation. "
                            f"Errors:\n{str(exc)[:1500]}\n"
                            "Return a corrected JSON object only, with every required field."
                        ),
                    }
                )
                continue

            return LLMResult(
                value=value,
                model=model_used,
                usage=LLMUsage(total_prompt_tokens, total_completion_tokens),
                duration_ms=int((time.perf_counter() - started) * 1000),
                attempts=attempt,
            )

        raise LLMOutputError(
            f"The model did not produce a valid {schema.__name__} after {retries + 1} attempts.",
            details={"schema": schema.__name__, "reason": str(last_error)[:1000]},
        )


def _loads_json(raw: str) -> Any:
    """Parse JSON, tolerating code fences and leading/trailing prose."""
    text = raw.strip()
    if text.startswith(_JSON_FENCE_PATTERN):
        lines = [line for line in text.splitlines() if not line.strip().startswith(_JSON_FENCE_PATTERN)]
        text = "\n".join(lines).strip()

    try:
        return json.loads(text)
    except json.JSONDecodeError:
        pass

    start = text.find("{")
    end = text.rfind("}")
    if start >= 0 and end > start:
        candidate = text[start : end + 1]
        try:
            return json.loads(candidate)
        except json.JSONDecodeError as exc:
            raise ValueError(f"Invalid JSON: {exc}") from exc
    raise ValueError("No JSON object found in model output.")


__all__ = [
    "ChatResult",
    "LLMClient",
    "LLMResult",
    "LLMUsage",
]
