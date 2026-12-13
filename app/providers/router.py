"""Central hybrid LLM router.

Responsibilities
----------------
* Pick a provider per task using a configurable policy (local by default,
  cloud for reasoning-heavy work when the user consents).
* Enforce the consent gate for personal data and redact contact details before
  any cloud submission.
* Validate structured output with bounded repair attempts, independent of the
  provider that produced it.
* Degrade gracefully: a cloud failure falls back to local (and vice versa when
  consent permits), never leaking provider internals to the caller.
"""

from __future__ import annotations

import json
import time
from collections.abc import Sequence
from contextvars import ContextVar
from typing import Any, TypeVar

from pydantic import BaseModel, ValidationError

from app.config import Settings
from app.exceptions import LLMOutputError, ModelUnavailableError
from app.logging import get_logger
from app.providers.base import (
    CLOUD_PREFERRED_TASKS,
    PERSONAL_DATA_TASKS,
    Completion,
    LLMProvider,
    ProviderAuthError,
    ProviderError,
    ProviderRateLimitError,
    ProviderTimeoutError,
    ProviderUnavailableError,
    TaskKind,
)
from app.services.llm import ChatResult, LLMResult, LLMUsage, _loads_json
from app.services.redaction import redact_personal

logger = get_logger(__name__)

TModel = TypeVar("TModel", bound=BaseModel)

#: Per-request consent to send personal data to a cloud provider.
_cloud_consent: ContextVar[bool] = ContextVar("careertwin_cloud_consent", default=False)


def set_cloud_consent(allowed: bool) -> Any:
    """Set the consent flag for the current request context; returns a token."""
    return _cloud_consent.set(bool(allowed))


def reset_cloud_consent(token: Any) -> None:
    _cloud_consent.reset(token)


def cloud_consent_allowed() -> bool:
    return _cloud_consent.get()


class LLMRouter:
    """Provider-selecting generation service with validation and fallback."""

    def __init__(
        self,
        settings: Settings,
        *,
        local: LLMProvider,
        cloud: LLMProvider | None = None,
    ) -> None:
        self._settings = settings
        self._local = local
        self._cloud = cloud
        self._cloud_tasks = {task.value for task in CLOUD_PREFERRED_TASKS} | settings.cloud_routing_tasks

    # -- introspection ------------------------------------------------------
    @property
    def local(self) -> LLMProvider:
        return self._local

    @property
    def cloud(self) -> LLMProvider | None:
        return self._cloud

    @property
    def configured_model(self) -> str:
        return self._local.default_model

    @property
    def active_model(self) -> str:
        return self._local.default_model

    @property
    def cloud_available(self) -> bool:
        return self._cloud is not None

    def provider_for(self, task: TaskKind, *, allow_cloud: bool | None = None) -> LLMProvider:
        """Return the provider that should serve ``task``."""
        consent = cloud_consent_allowed() if allow_cloud is None else allow_cloud
        if self._cloud is None:
            return self._local
        prefers_cloud = task.value in self._cloud_tasks
        needs_consent = task in PERSONAL_DATA_TASKS
        if prefers_cloud and (consent or not needs_consent):
            return self._cloud
        return self._local

    # -- chat ---------------------------------------------------------------
    async def chat(
        self,
        messages: Sequence[dict[str, str]],
        *,
        system: str | None = None,
        temperature: float | None = None,
        model: str | None = None,
        max_tokens: int | None = None,
        task: TaskKind = TaskKind.GENERIC,
    ) -> ChatResult:
        _, completion = await self._run_with_fallback(
            task,
            messages,
            system=system,
            temperature=temperature,
            model=model,
            max_tokens=max_tokens,
            json_schema=None,
        )
        return ChatResult(
            content=completion.content,
            model=completion.model,
            usage=LLMUsage(completion.usage.prompt_tokens, completion.usage.completion_tokens),
            duration_ms=completion.duration_ms,
        )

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
        task: TaskKind | str | None = None,
    ) -> LLMResult[TModel]:
        """Generate and validate ``schema`` from whichever provider is selected."""
        task_kind = _coerce_task(task)
        retries = self._settings.llm_max_retries if max_retries is None else max_retries
        json_schema = schema.model_json_schema()
        system_prompt = _with_structured_suffix(system)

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
        total_prompt = 0
        total_completion = 0
        model_used = ""
        provider_used = ""
        attempts_made = 0

        for attempt in range(1, retries + 2):
            attempts_made = attempt
            attempt_temp = (
                temperature
                if attempt == 1 or temperature is None
                else max(0.0, (temperature or self._settings.llm_temperature) * 0.4)
            )
            try:
                provider, completion = await self._run_with_fallback(
                    task_kind,
                    conversation,
                    system=system_prompt,
                    temperature=attempt_temp,
                    model=None,
                    max_tokens=max_tokens,
                    json_schema=json_schema,
                )
            except ProviderError as exc:
                raise _to_domain_error(exc) from exc

            provider_used = provider.name
            model_used = completion.model
            total_prompt += completion.usage.prompt_tokens
            total_completion += completion.usage.completion_tokens

            try:
                value = schema.model_validate(_loads_json(completion.content))
            except (ValidationError, ValueError) as exc:
                last_error = exc
                logger.warning(
                    "structured_output_invalid",
                    extra={
                        "schema": schema.__name__,
                        "provider": provider_used,
                        "attempt": attempt,
                        "error": str(exc)[:500],
                    },
                )
                conversation.append({"role": "assistant", "content": completion.content[:6000]})
                conversation.append(
                    {
                        "role": "user",
                        "content": (
                            "That JSON failed validation. Errors:\n"
                            f"{str(exc)[:1500]}\n"
                            "Return a corrected JSON object only, with every required field."
                        ),
                    }
                )
                continue

            return LLMResult(
                value=value,
                model=model_used,
                usage=LLMUsage(total_prompt, total_completion),
                duration_ms=int((time.perf_counter() - started) * 1000),
                attempts=attempt,
            )

        raise LLMOutputError(
            f"The model did not produce a valid {schema.__name__} after {attempts_made} attempts.",
            details={
                "schema": schema.__name__,
                "provider": provider_used,
                "reason": str(last_error)[:800],
            },
        )

    async def complete(
        self,
        messages: Sequence[dict[str, str]],
        *,
        system: str | None = None,
        temperature: float | None = None,
        max_tokens: int | None = None,
        task: TaskKind | str = TaskKind.GENERIC,
    ) -> Completion:
        _, completion = await self._run_with_fallback(
            _coerce_task(task),
            messages,
            system=system,
            temperature=temperature,
            model=None,
            max_tokens=max_tokens,
            json_schema=None,
        )
        return completion

    # -- health -------------------------------------------------------------
    async def health(self) -> dict[str, Any]:
        """Return a combined, secret-free snapshot used by ``/health``."""
        local_health = await self._local.health()
        cloud_health = await self._cloud.health() if self._cloud is not None else None
        any_available = local_health.available or bool(cloud_health and cloud_health.available)
        return {
            "available": any_available,
            "provider": "hybrid" if self._cloud is not None else self._local.name,
            "base_url": getattr(self._local, "base_url", None) or self._settings.ollama_base_url,
            "requested_model": self._settings.ollama_model,
            "active_model": local_health.models[0] if local_health.models else self._local.default_model,
            "available_models": local_health.models,
            "fallback_used": local_health.fallback_used,
            "detail": None if any_available else (local_health.detail or "No model provider is available."),
            "providers": {
                "local": local_health.as_dict(),
                "cloud": cloud_health.as_dict() if cloud_health is not None else None,
            },
        }

    async def provider_health(self) -> dict[str, Any]:
        return await self.health()

    async def close(self) -> None:
        await self._local.close()
        if self._cloud is not None:
            await self._cloud.close()

    # -- internals ----------------------------------------------------------
    async def _run_with_fallback(
        self,
        task: TaskKind,
        messages: Sequence[dict[str, str]],
        *,
        system: str | None,
        temperature: float | None,
        model: str | None,
        max_tokens: int | None,
        json_schema: dict[str, Any] | None,
    ) -> tuple[LLMProvider, Completion]:
        primary = self.provider_for(task)
        try:
            return primary, await self._call(
                primary,
                messages,
                system=system,
                temperature=temperature,
                model=model,
                max_tokens=max_tokens,
                json_schema=json_schema,
            )
        except ProviderError as exc:
            secondary = self._local if primary is self._cloud else self._cloud
            if secondary is None or secondary is primary:
                raise
            # Privacy: never route personal data to the cloud as a fallback when
            # the caller has not granted consent.
            if secondary is self._cloud and task in PERSONAL_DATA_TASKS and not cloud_consent_allowed():
                raise
            logger.warning(
                "provider_fallback",
                extra={"task": task.value, "from": primary.name, "to": secondary.name, "reason": exc.code},
            )
            return secondary, await self._call(
                secondary,
                messages,
                system=system,
                temperature=temperature,
                model=model,
                max_tokens=max_tokens,
                json_schema=json_schema,
            )

    async def _call(
        self,
        provider: LLMProvider,
        messages: Sequence[dict[str, str]],
        *,
        system: str | None,
        temperature: float | None,
        model: str | None,
        max_tokens: int | None,
        json_schema: dict[str, Any] | None,
    ) -> Completion:
        prepared = list(messages)
        if provider is self._cloud and self._settings.cloud_redaction_enabled:
            prepared = _redact_messages(prepared)
        return await provider.complete(
            prepared,
            system=system,
            temperature=temperature,
            model=model,
            max_tokens=max_tokens,
            json_schema=json_schema,
        )


# -- helpers ---------------------------------------------------------------
_STRUCTURED_SUFFIX = (
    "You are a component in an automated pipeline. Return ONLY a single JSON object "
    "that validates against the provided JSON Schema. No markdown fences, no commentary. "
    "Never invent facts that are not supported by the input."
)


def _with_structured_suffix(system: str) -> str:
    return f"{system.strip()}\n\n{_STRUCTURED_SUFFIX}".strip()


def _redact_messages(messages: list[dict[str, str]]) -> list[dict[str, str]]:
    redacted: list[dict[str, str]] = []
    for message in messages:
        content = message.get("content", "")
        redacted.append({**message, "content": redact_personal(content)})
    return redacted


def _coerce_task(task: TaskKind | str | None) -> TaskKind:
    if task is None:
        return TaskKind.GENERIC
    if isinstance(task, TaskKind):
        return task
    try:
        return TaskKind(task)
    except ValueError:
        return TaskKind.GENERIC


def _to_domain_error(exc: ProviderError) -> Exception:
    if isinstance(exc, (ProviderUnavailableError, ProviderAuthError, ProviderTimeoutError, ProviderRateLimitError)):
        return ModelUnavailableError(exc.message, details={"provider_reason": exc.code})
    return ModelUnavailableError(exc.message, details={"provider_reason": exc.code})


__all__ = [
    "LLMRouter",
    "cloud_consent_allowed",
    "reset_cloud_consent",
    "set_cloud_consent",
]
