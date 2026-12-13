"""Shared test fixtures: deterministic fake model and a mocked GitHub API."""

from __future__ import annotations

import os

import httpx
import pytest
import pytest_asyncio
from app.agents.ats_agent import _ATSReview
from app.agents.career_twin import _CareerSynthesis
from app.agents.company_intelligence import _CompanySynthesis
from app.agents.future_trends import _TrendSynthesis
from app.agents.interviewers.adversarial import _Challenge
from app.agents.interviewers.base import _QuestionDraft
from app.agents.interviewers.evaluator import _EvaluationDraft
from app.agents.project_auditor import _PortfolioSynthesis, _RepoNarrative
from app.agents.report import _ReportSynthesis
from app.agents.resume_intelligence import _ResumeExtraction
from app.agents.roadmap import _RoadmapDraft
from app.config import Environment, Settings
from app.main import create_app
from app.models.career import CareerTrajectory, SkillRecommendation, TrajectoryPoint, TrendInsight
from app.models.common import Priority
from app.models.interview import EvaluationScores
from app.models.resume import (
    ContactInfo,
    EducationEntry,
    ExperienceEntry,
    ProjectEntry,
    Skill,
    SkillLevel,
)
from app.services.llm import LLMResult
from pydantic import BaseModel

FAKE_MODEL = "fake-qwen"


class FakeLLM:
    """Returns schema-shaped values without a live provider.

    The fake is keyed by the internal schema name, which pins the contract
    between agents and the model client without testing the model itself.
    """

    def __init__(self) -> None:
        self.calls: list[str] = []
        self._question_counter = 0
        self._challenge_counter = 0

    @property
    def active_model(self) -> str:
        return FAKE_MODEL

    async def structured(self, schema: type[BaseModel], **_: object) -> LLMResult:
        self.calls.append(schema.__name__)
        return LLMResult(value=self._build(schema), model=FAKE_MODEL, attempts=1)

    async def health(self) -> dict[str, object]:
        return {
            "available": True,
            "base_url": "http://fake-ollama",
            "requested_model": FAKE_MODEL,
            "active_model": FAKE_MODEL,
            "available_models": [FAKE_MODEL],
            "fallback_used": False,
            "detail": None,
        }

    async def close(self) -> None:  # pragma: no cover - container does not own the fake
        return None

    def _build(self, schema: type[BaseModel]) -> BaseModel:
        if schema is _ResumeExtraction:
            return _ResumeExtraction(
                candidate_name="Ada Lovelace",
                headline="Senior Backend Engineer",
                summary="Backend engineer building reliable APIs and data platforms.",
                contact=ContactInfo(email="ada@example.com", github="ada"),
                total_years_experience=6,
                seniority="senior",
                skills=[
                    Skill(
                        name="Python",
                        level=SkillLevel.EXPERT,
                        years=6,
                        evidence="Built and operated Python services for six years.",
                    ),
                    Skill(name="FastAPI", level=SkillLevel.ADVANCED, years=3),
                    Skill(name="PostgreSQL", level=SkillLevel.ADVANCED, years=5),
                    Skill(name="AWS", level=SkillLevel.INTERMEDIATE, years=3),
                ],
                experiences=[
                    ExperienceEntry(
                        company="Acme",
                        title="Senior Backend Engineer",
                        start_date="2021",
                        end_date="Present",
                        highlights=["Cut p95 latency by 45% for 2M requests/day."],
                        technologies=["Python", "FastAPI", "PostgreSQL"],
                        is_leadership=True,
                    )
                ],
                education=[EducationEntry(institution="University of London", degree="BSc")],
                projects=[
                    ProjectEntry(
                        name="Ledger",
                        role="Creator",
                        description="Double-entry accounting API.",
                        technologies=["Python", "FastAPI"],
                        url="https://github.com/ada/ledger",
                    )
                ],
                strengths=["Strong Python depth", "Clear ownership"],
                improvement_recommendations=[],
            )
        if schema is _ATSReview:
            return _ATSReview(
                skill_alignment=82,
                experience_alignment=76,
                missing_qualifications=["Kafka"],
                summary="Strong Python and API evidence; streaming experience is thin.",
            )
        if schema is _CareerSynthesis:
            return _CareerSynthesis(
                summary="A credible senior backend profile with cloud gaps.",
                strengths=["Python depth", "Delivery record"],
                differentiators=["Reliability ownership"],
                risks=["Limited distributed-systems evidence"],
                match_adjustment=2.0,
                recommendations=[
                    SkillRecommendation(
                        skill="Kafka",
                        priority=Priority.HIGH,
                        why="Event-driven roles expect streaming experience.",
                        estimated_hours=20,
                    )
                ],
                trajectory=CareerTrajectory(
                    points=[
                        TrajectoryPoint(
                            horizon_months=12,
                            titles=["Senior Backend Engineer"],
                            scope="Own a service area.",
                            rationale="Current trajectory.",
                        )
                    ],
                    summary="Steady progression to staff scope.",
                ),
            )
        if schema is _TrendSynthesis:
            return _TrendSynthesis(
                trends=[
                    TrendInsight(
                        technology="AI-assisted engineering",
                        impact_on_role="Raises the bar for review and system judgement.",
                        evidence=["Curated signal: agentic coding adoption."],
                    )
                ],
                emerging_skills=["LLM evaluation"],
                declining_skills=["Manual release management"],
                risks=["Tooling churn"],
                opportunities=["Own AI reliability"],
                summary="AI shifts the boundary between coding and review.",
                confidence=0.6,
            )
        if schema is _CompanySynthesis:
            return _CompanySynthesis(summary="Structured backend loop with a practical bar.")
        if schema is _RepoNarrative:
            return _RepoNarrative(
                strengths=["Clear README", "Tests present"],
                weaknesses=["No deployment docs"],
                portfolio_value=7.5,
                skill_signals=["Python", "API design"],
                recommendations=["Add a CI badge"],
                narrative="A focused service with credible tests.",
            )
        if schema is _PortfolioSynthesis:
            return _PortfolioSynthesis(
                standout_project="ada/demo",
                narrative="A small but well-tested portfolio.",
                gaps=["No production deployment evidence"],
                recommendations=["Add an architecture diagram"],
            )
        if schema is _QuestionDraft:
            self._question_counter += 1
            return _QuestionDraft(
                question=f"Walk me through a hard trade-off you owned (question {self._question_counter}).",
                intent="Decision quality",
                expected_signals=["Context", "Trade-off", "Measured outcome"],
                follow_ups=["What would you do differently?"],
                time_budget_minutes=5,
            )
        if schema is _Challenge:
            self._challenge_counter += 1
            return _Challenge(
                question=f"What evidence supports that claim (probe {self._challenge_counter})?",
                pressure_point="evidence",
                expected_signals=["Specific metric", "Personal action"],
                rationale="The original answer lacked evidence.",
            )
        if schema is _EvaluationDraft:
            return _EvaluationDraft(
                scores=EvaluationScores(
                    relevance=8,
                    depth=8,
                    structure=8,
                    evidence=7,
                    communication=8,
                    role_fit=8,
                ),
                strengths=["Specific ownership", "Measured impact"],
                improvements=["Name the trade-off explicitly"],
                missing_signals=["Alternative considered"],
                ideal_outline=["Context", "Action", "Result"],
                coaching_tip="State the rejected option and why.",
                should_follow_up=False,
            )
        if schema is _RoadmapDraft:
            return _RoadmapDraft(rationale="Built around the detected gaps.")
        if schema is _ReportSynthesis:
            return _ReportSynthesis(
                executive_summary="A senior engineer with credible delivery evidence.",
                strengths=["Python depth", "Measured outcomes"],
                gaps=["Distributed systems evidence"],
                top_actions=["Ship an event-driven project"],
            )
        raise AssertionError(f"FakeLLM has no response for schema {schema.__name__}")


def _github_handler(request: httpx.Request) -> httpx.Response:
    path = request.url.path
    if path.endswith("/readme"):
        return httpx.Response(200, text="# Demo\nA documented service with tests and CI.")
    if path.endswith("/languages"):
        return httpx.Response(200, json={"Python": 8000, "TypeScript": 2000})
    if path.endswith("/contributors"):
        return httpx.Response(200, json=[{"login": "ada"}, {"login": "grace"}])
    if path.endswith("/commits"):
        return httpx.Response(200, json=[{"sha": f"abc{i}"} for i in range(12)])
    if "/git/trees/" in path:
        return httpx.Response(
            200,
            json={
                "truncated": False,
                "tree": [
                    {"path": "README.md", "type": "blob"},
                    {"path": "pyproject.toml", "type": "blob"},
                    {"path": "Dockerfile", "type": "blob"},
                    {"path": ".github/workflows/ci.yml", "type": "blob"},
                    {"path": "src/app.py", "type": "blob"},
                    {"path": "tests/test_app.py", "type": "blob"},
                ],
            },
        )
    return httpx.Response(
        200,
        json={
            "full_name": "ada/demo",
            "html_url": "https://github.com/ada/demo",
            "description": "A demo service.",
            "default_branch": "main",
            "language": "Python",
            "topics": ["api", "fastapi"],
            "license": {"spdx_id": "MIT"},
            "created_at": "2023-01-01T00:00:00Z",
            "pushed_at": "2025-01-01T00:00:00Z",
            "archived": False,
            "homepage": None,
            "stargazers_count": 42,
            "forks_count": 5,
            "open_issues_count": 1,
            "size": 1234,
        },
    )


#: Point this at a disposable PostgreSQL database to run the API suite against
#: the production dialect and the Postgres checkpoint saver, e.g.
#: postgresql+asyncpg://careertwin:careertwin@localhost:5432/careertwin
POSTGRES_TEST_URL_ENV = "CARREERTWIN_TEST_DATABASE_URL"


def _postgres_test_url() -> str | None:
    value = (os.getenv(POSTGRES_TEST_URL_ENV) or "").strip()
    return value or None


@pytest.fixture
def settings(tmp_path) -> Settings:
    return Settings(
        environment=Environment.TESTING,
        data_dir=tmp_path,
        database_path=tmp_path / "careertwin.db",
        database_url=_postgres_test_url(),
        checkpoint_path=tmp_path / "checkpoints.db",
        ollama_model=FAKE_MODEL,
        ollama_fallback_models=[],
        llm_max_retries=0,
        cors_origins="*",
        jwt_secret_key="test-secret-key-that-is-long-enough-for-hs256",
    )


@pytest_asyncio.fixture
async def postgres_schema():
    """Reset the schema before each test when the Postgres suite is enabled.

    The SQLite fixtures create their own throwaway databases, so this is a
    no-op unless ``CARREERTWIN_TEST_DATABASE_URL`` is set.
    """
    url = _postgres_test_url()
    if not url:
        yield
        return

    from app.db.base import Base
    from sqlalchemy.ext.asyncio import create_async_engine

    engine = create_async_engine(url)
    try:
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.drop_all)
            await conn.run_sync(Base.metadata.create_all)
        yield
    finally:
        await engine.dispose()


@pytest_asyncio.fixture
async def fake_llm() -> FakeLLM:
    return FakeLLM()


@pytest_asyncio.fixture
async def api(settings: Settings, fake_llm: FakeLLM, postgres_schema):
    """A running container wired into an ASGI test client."""
    from app.container import Container

    github_client = httpx.AsyncClient(
        transport=httpx.MockTransport(_github_handler),
        base_url="https://api.github.com",
    )
    container = Container(settings, llm=fake_llm, github_client=github_client)
    app = create_app(settings, llm=fake_llm, github_client=github_client)
    # ASGITransport does not run lifespan, so start the container explicitly.
    await container.start()
    app.state.container = container
    app.state.settings = settings

    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        yield client

    await container.close()
    await github_client.aclose()
