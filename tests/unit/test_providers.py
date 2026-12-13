"""Hybrid routing: selection, consent gating, fallback, redaction and repair."""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any

import pytest
from app.config import Environment, Settings
from app.exceptions import LLMOutputError, ModelUnavailableError
from app.providers.base import (
    Completion,
    ProviderHealth,
    ProviderUnavailableError,
    TaskKind,
    Usage,
)
from app.providers.router import (
    LLMRouter,
    cloud_consent_allowed,
    reset_cloud_consent,
    set_cloud_consent,
)
from pydantic import BaseModel


class _Payload(BaseModel):
    value: int


class FakeProvider:
    """Deterministic provider that records calls and can fail on demand."""

    def __init__(
        self,
        name: str,
        *,
        fail: Exception | None = None,
        outputs: Sequence[str] | None = None,
    ) -> None:
        self.name = name
        self.calls = 0
        self.last_messages: list[dict[str, str]] = []
        self._fail = fail
        self._outputs = list(outputs or [])

    @property
    def default_model(self) -> str:
        return f"{self.name}-model"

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
        self.calls += 1
        self.last_messages = list(messages)
        if self._fail is not None:
            raise self._fail
        content = self._outputs.pop(0) if self._outputs else '{"value": 1}'
        return Completion(
            content=content,
            model=self.default_model,
            provider=self.name,
            usage=Usage(prompt_tokens=10, completion_tokens=5),
        )

    async def health(self) -> ProviderHealth:
        return ProviderHealth(
            name=self.name,
            available=self._fail is None,
            models=[self.default_model] if self._fail is None else [],
        )

    async def close(self) -> None:  # pragma: no cover - no resources held
        return None


@pytest.fixture
def router_settings(tmp_path) -> Settings:
    return Settings(
        environment=Environment.TESTING,
        data_dir=tmp_path,
        cloud_consent_default=False,
        cloud_redaction_enabled=True,
    )


def _router(settings: Settings, local: FakeProvider, cloud: FakeProvider | None) -> LLMRouter:
    return LLMRouter(settings, local=local, cloud=cloud)


def test_local_is_default_for_routine_tasks(router_settings: Settings) -> None:
    local = FakeProvider("local")
    cloud = FakeProvider("cloud")
    router = _router(router_settings, local, cloud)

    assert router.provider_for(TaskKind.RESUME_EXTRACTION) is local
    assert router.provider_for(TaskKind.GENERIC) is local


def test_cloud_preferred_personal_task_requires_consent(router_settings: Settings) -> None:
    local = FakeProvider("local")
    cloud = FakeProvider("cloud")
    router = _router(router_settings, local, cloud)

    assert router.provider_for(TaskKind.ROADMAP) is local
    token = set_cloud_consent(True)
    try:
        assert cloud_consent_allowed() is True
        assert router.provider_for(TaskKind.ROADMAP) is cloud
    finally:
        reset_cloud_consent(token)


def test_cloud_preferred_non_personal_task_does_not_require_consent(router_settings: Settings) -> None:
    local = FakeProvider("local")
    cloud = FakeProvider("cloud")
    router = _router(router_settings, local, cloud)

    # Company research is not personal-data bearing, so cloud is allowed.
    assert router.provider_for(TaskKind.COMPANY_RESEARCH) is cloud


async def test_cloud_failure_falls_back_to_local_with_consent(router_settings: Settings) -> None:
    local = FakeProvider("local")
    cloud = FakeProvider("cloud", fail=ProviderUnavailableError("down"))
    router = _router(router_settings, local, cloud)

    token = set_cloud_consent(True)
    try:
        completion = await router.complete([{"role": "user", "content": "hi"}], task=TaskKind.ROADMAP)
    finally:
        reset_cloud_consent(token)

    assert completion.provider == "local"
    assert cloud.calls == 1
    assert local.calls == 1


async def test_fallback_never_bypasses_consent(router_settings: Settings) -> None:
    local = FakeProvider("local", fail=ProviderUnavailableError("down"))
    cloud = FakeProvider("cloud")
    router = _router(router_settings, local, cloud)

    with pytest.raises(ProviderUnavailableError):
        await router.complete([{"role": "user", "content": "private data"}], task=TaskKind.ROADMAP)

    assert cloud.calls == 0, "personal data must not reach the cloud without consent"


async def test_cloud_calls_are_redacted(router_settings: Settings) -> None:
    local = FakeProvider("local")
    cloud = FakeProvider("cloud")
    router = _router(router_settings, local, cloud)

    await router.complete(
        [
            {
                "role": "user",
                "content": "Contact ada@example.com or +1 415 555 0132. Skills: Python.",
            }
        ],
        task=TaskKind.COMPANY_RESEARCH,
    )

    sent = cloud.last_messages[0]["content"]
    assert "ada@example.com" not in sent
    assert "415 555 0132" not in sent
    assert "Python" in sent


async def test_structured_output_is_repaired(router_settings: Settings) -> None:
    local = FakeProvider("local", outputs=["not json at all", '{"value": 5}'])
    router = _router(router_settings, local, None)

    result = await router.structured(_Payload, system="test", user="give me a payload", max_retries=1)

    assert result.value.value == 5
    assert result.attempts == 2


async def test_structured_output_exhaustion_raises(router_settings: Settings) -> None:
    local = FakeProvider("local", outputs=["nope", "still nope"])
    router = _router(router_settings, local, None)

    with pytest.raises(LLMOutputError):
        await router.structured(_Payload, system="test", user="give me a payload", max_retries=1)

    assert local.calls == 2


async def test_provider_failure_surfaces_as_domain_error(router_settings: Settings) -> None:
    local = FakeProvider("local", fail=ProviderUnavailableError("down"))
    router = _router(router_settings, local, None)

    with pytest.raises(ModelUnavailableError):
        await router.structured(_Payload, system="test", user="x", max_retries=0)


async def test_health_reports_both_providers(router_settings: Settings) -> None:
    local = FakeProvider("local")
    cloud = FakeProvider("cloud")
    router = _router(router_settings, local, cloud)

    snapshot = await router.health()

    assert snapshot["available"] is True
    assert set(snapshot["providers"]) == {"local", "cloud"}
    assert snapshot["providers"]["local"]["available"] is True
