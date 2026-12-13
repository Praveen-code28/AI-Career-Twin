"""Deterministic tool and provider-client tests (no live services)."""

from __future__ import annotations

import json

import httpx
import pytest
from app.config import Environment, Settings
from app.models.resume import SkillLevel
from app.services.llm import LLMClient
from app.tools.ats import score_resume
from app.tools.roles import gap_score, requirement_matches, role_requirements
from pydantic import BaseModel


class _Sample(BaseModel):
    answer: str
    score: int = 0


def _settings(**overrides: object) -> Settings:
    values: dict[str, object] = {
        "environment": Environment.TESTING,
        "ollama_model": "test-model",
        "ollama_fallback_models": [],
        "llm_max_retries": 1,
        "llm_temperature": 0.0,
    }
    values.update(overrides)
    return Settings(**values)


def test_ats_rewards_quantified_structured_resume() -> None:
    strong = """
    SUMMARY
    Backend engineer with six years of experience.

    EXPERIENCE
    Acme - Senior Backend Engineer (2021 - Present)
    - Reduced p95 latency by 45% for 2M requests per day.
    - Led a team of four engineers and cut cloud cost by 30%.
    - Built FastAPI services with PostgreSQL and contract tests.

    SKILLS
    Python, FastAPI, PostgreSQL, AWS, Docker, Git

    EDUCATION
    BSc Computer Science
    """
    weak = "Hard working team player looking for a new role."

    strong_analysis = score_resume(strong, target_role="Senior Backend Engineer")
    weak_analysis = score_resume(weak)

    assert strong_analysis.overall > weak_analysis.overall
    assert strong_analysis.overall > 55
    assert "Python" in strong_analysis.matched_keywords
    assert 0 <= strong_analysis.subscores.structure <= 100
    assert strong_analysis.verdict in {"pass", "borderline", "needs_work"}


def test_role_requirements_canonicalise_seniority_and_alternatives() -> None:
    requirements = role_requirements("Senior Backend Engineer")
    assert requirements.canonical_role == "Backend Engineer"
    assert requirements.seniority == "senior"
    assert requirements.min_years >= 3
    assert requirements.required

    requirements_by_skill = {item.skill: item for item in requirements.required}
    matched, level = requirement_matches(requirements_by_skill["Python"], {"Python": SkillLevel.ADVANCED})
    assert matched == "Python"
    assert level is not None
    assert gap_score(requirements_by_skill["Python"], level) >= 0
    assert gap_score(requirements_by_skill["Python"], None) > 0


async def test_structured_output_repairs_invalid_json() -> None:
    calls = {"chat": 0}

    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/api/tags":
            return httpx.Response(200, json={"models": [{"name": "test-model"}]})
        calls["chat"] += 1
        if calls["chat"] == 1:
            return httpx.Response(200, json={"message": {"content": "not json"}, "model": "test-model"})
        return httpx.Response(
            200,
            json={"message": {"content": json.dumps({"answer": "ok", "score": 9})}, "model": "test-model"},
        )

    client = LLMClient(_settings(), transport=httpx.MockTransport(handler))
    try:
        result = await client.structured(_Sample, system="Return a sample.", user="Go.")
    finally:
        await client.close()

    assert result.attempts == 2
    assert result.value.answer == "ok"
    assert calls["chat"] == 2


async def test_client_activates_fallback_model_when_preferred_is_missing() -> None:
    seen_models: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/api/tags":
            return httpx.Response(200, json={"models": [{"name": "fallback-model"}]})
        payload = json.loads(request.content)
        seen_models.append(payload["model"])
        return httpx.Response(
            200,
            json={"message": {"content": json.dumps({"answer": "ok", "score": 7})}, "model": payload["model"]},
        )

    settings = _settings(ollama_model="missing-model", ollama_fallback_models=["fallback-model"])
    client = LLMClient(settings, transport=httpx.MockTransport(handler))
    try:
        result = await client.structured(_Sample, system="Return a sample.", user="Go.")
        assert client.active_model == "fallback-model"
    finally:
        await client.close()

    assert result.value.answer == "ok"
    assert seen_models == ["fallback-model"]


async def test_health_reports_unreachable_provider() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("refused", request=request)

    client = LLMClient(_settings(), transport=httpx.MockTransport(handler))
    try:
        health = await client.health()
    finally:
        await client.close()

    assert health["available"] is False
    assert health["requested_model"] == "test-model"
    assert health["detail"]


@pytest.mark.parametrize("value", ["", "   "])
def test_ats_handles_empty_text(value: str) -> None:
    analysis = score_resume(value)
    assert analysis.overall == 0 or analysis.overall < 30
    assert analysis.issues
