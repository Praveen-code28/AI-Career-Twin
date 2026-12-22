"""End-to-end workflow through the versioned API with a fake model."""

from __future__ import annotations

import httpx
import pytest

RESUME_TEXT = """
Ada Lovelace
Senior Backend Engineer

SUMMARY
Backend engineer with 6 years building Python services and data platforms.

EXPERIENCE
Acme - Senior Backend Engineer (2021 - Present)
- Cut p95 latency by 45% for 2M requests/day.
- Led a four-engineer team migrating billing to PostgreSQL.
- Built FastAPI services with contract tests and CI.

SKILLS
Python, FastAPI, PostgreSQL, AWS, Docker, Git
"""

JOB_DESCRIPTION = """
Senior Backend Engineer. Must have strong Python and FastAPI, production
PostgreSQL, AWS deployment experience, Docker, and event streaming with Kafka.
"""


async def _auth_headers(api: httpx.AsyncClient, email: str = "ada@example.com") -> dict[str, str]:
    response = await api.post(
        "/api/v1/auth/register",
        json={"email": email, "password": "supersecret123", "full_name": "Ada Lovelace"},
    )
    assert response.status_code == 201, response.text
    return {"Authorization": f"Bearer {response.json()['access_token']}"}


async def test_full_v1_workflow(api: httpx.AsyncClient) -> None:
    headers = await _auth_headers(api)

    upload = await api.post(
        "/api/v1/upload_resume",
        headers=headers,
        files={"file": ("resume.txt", RESUME_TEXT.encode("utf-8"), "text/plain")},
        data={"target_role": "Senior Backend Engineer"},
    )
    assert upload.status_code == 201, upload.text
    upload_body = upload.json()
    session_id = upload_body["session_id"]
    assert session_id.startswith("ses_")
    assert upload_body["analysis"]["resume"]["candidate_name"] == "Ada Lovelace"
    assert upload_body["analysis"]["ats"]["overall"] > 0
    assert upload_body["resume_id"]

    # The SQLite episodic store mirrors every memory into the relational
    # long-term layer, so the user-scoped endpoint sees the run.
    memory = await api.get(f"/api/v1/memory?session_id={session_id}", headers=headers)
    assert memory.status_code == 200, memory.text
    memory_body = memory.json()
    assert memory_body["count"] >= 1
    assert {item["agent"] for item in memory_body["items"]}

    ats = await api.post(
        "/api/v1/analyze_resume",
        headers=headers,
        json={
            "session_id": session_id,
            "job_description": JOB_DESCRIPTION,
            "target_role": "Senior Backend Engineer",
        },
    )
    assert ats.status_code == 200, ats.text
    report = ats.json()["report"]
    assert report["overall"] > 0
    assert report["skill_alignment"] >= 0
    assert report["keyword_coverage"] >= 0
    assert "deterministic" in report

    twin = await api.post(
        "/api/v1/generate_twin",
        headers=headers,
        json={
            "session_id": session_id,
            "target_role": "Senior Backend Engineer",
            "industry": "fintech",
            "include_trends": True,
        },
    )
    assert twin.status_code == 201, twin.text
    twin_body = twin.json()
    assert "Backend Engineer" in twin_body["career_twin"]["target_role"]
    assert 0 <= twin_body["career_twin"]["match_score"] <= 100
    assert twin_body["future_trends"]["trends"]

    skills = await api.post(
        "/api/v1/future_skills",
        headers=headers,
        json={"session_id": session_id, "target_role": "Senior Backend Engineer"},
    )
    assert skills.status_code == 200, skills.text
    assert skills.json()["trends"]["trends"]

    company = await api.post(
        "/api/v1/company_match",
        headers=headers,
        json={
            "session_id": session_id,
            "company": "Acme",
            "role": "Senior Backend Engineer",
            "industry": "fintech",
        },
    )
    assert company.status_code == 201, company.text
    assert company.json()["analysis"]["company"]["name"]

    portfolio = await api.post(
        "/api/v1/project_audit",
        headers=headers,
        json={"session_id": session_id, "repositories": ["ada/demo", "https://github.com/ada/demo"]},
    )
    assert portfolio.status_code == 201, portfolio.text
    portfolio_body = portfolio.json()["portfolio"]
    assert len(portfolio_body["projects"]) == 1
    assert portfolio_body["overall_score"] > 0

    interview = await api.post(
        "/api/v1/start_interview",
        headers=headers,
        json={
            "session_id": session_id,
            "role": "Senior Backend Engineer",
            "company": "Acme",
            "interview_type": "technical",
            "mode": "quick",
            "difficulty": "senior",
            "max_questions": 3,
        },
    )
    assert interview.status_code == 201, interview.text
    interview_body = interview.json()
    interview_id = interview_body["interview_id"]
    assert interview_id.startswith("int_")
    assert interview_body["question"]["question"]
    assert interview_body["progress"]["total"] == 3

    evaluation = await api.post(
        "/api/v1/evaluate_answer",
        headers=headers,
        json={
            "session_id": session_id,
            "interview_id": interview_id,
            "answer": (
                "At Acme the billing API hit 2M requests/day at p95 900ms. I owned the "
                "migration to PostgreSQL, chose read replicas over a cache because "
                "consistency mattered, and cut p95 to 240ms in six weeks."
            ),
            "end_interview": True,
        },
    )
    assert evaluation.status_code == 200, evaluation.text
    evaluation_body = evaluation.json()
    assert evaluation_body["complete"] is True
    assert evaluation_body["scorecard"]["overall_score"] >= 70
    assert evaluation_body["scorecard"]["questions_answered"] == 1

    history = await api.get("/api/v1/interviews", headers=headers)
    assert history.status_code == 200, history.text
    assert [item["interview_id"] for item in history.json()["interviews"]] == [interview_id]

    detail = await api.get(f"/api/v1/interviews/{interview_id}", headers=headers)
    assert detail.status_code == 200, detail.text
    detail_body = detail.json()
    assert detail_body["questions"]
    assert detail_body["evaluations"]
    assert detail_body["evaluations"][0]["score"] > 0

    roadmap = await api.post(
        "/api/v1/generate_roadmap",
        headers=headers,
        json={
            "session_id": session_id,
            "target_role": "Senior Backend Engineer",
            "horizon_weeks": 8,
            "hours_per_week": 10,
        },
    )
    assert roadmap.status_code == 201, roadmap.text
    roadmap_body = roadmap.json()["roadmap"]
    assert roadmap_body["phases"]
    assert roadmap_body["total_hours"] <= 8 * 10

    structural_report = await api.post(
        "/api/v1/generate_report",
        headers=headers,
        json={"session_id": session_id},
    )
    assert structural_report.status_code == 201, structural_report.text
    report_body = structural_report.json()["report"]
    assert report_body["candidate_name"] == "Ada Lovelace"
    assert report_body["overall_readiness"] > 0
    assert report_body["sections"]

    twin_read = await api.get(f"/api/v1/career_twin?session_id={session_id}", headers=headers)
    assert twin_read.status_code == 200, twin_read.text
    assert twin_read.json()["career_twin"]["target_role"]

    roadmap_read = await api.get(f"/api/v1/roadmaps?session_id={session_id}", headers=headers)
    assert roadmap_read.status_code == 200, roadmap_read.text
    assert roadmap_read.json()["roadmap"]["phases"]

    report_read = await api.get(f"/api/v1/reports?session_id={session_id}", headers=headers)
    assert report_read.status_code == 200, report_read.text
    assert report_read.json()["report"]["candidate_name"] == "Ada Lovelace"

    deleted = await api.delete(f"/api/v1/sessions/{session_id}", headers=headers)
    assert deleted.status_code == 200, deleted.text
    assert deleted.json()["deleted"] is True

    gone = await api.get(f"/api/v1/career_twin?session_id={session_id}", headers=headers)
    assert gone.status_code == 404
    assert gone.json()["error"]["code"] == "artifact_not_found"

    # Deleting a session also removes its mirrored long-term memories.
    purged = await api.get(f"/api/v1/memory?session_id={session_id}", headers=headers)
    assert purged.status_code == 200
    assert purged.json()["count"] == 0


async def test_system_endpoints(api: httpx.AsyncClient) -> None:
    health = await api.get("/api/v1/health")
    assert health.status_code == 200, health.text
    body = health.json()
    assert body["database"] == "ok"
    assert body["status"] in {"ok", "degraded"}

    ready = await api.get("/api/v1/ready")
    assert ready.status_code == 200, ready.text
    assert ready.json()["database"] is True


@pytest.mark.parametrize("interview_type", ["hr", "technical", "behavioral", "system_design", "adversarial"])
async def test_interview_type_lifecycle(api: httpx.AsyncClient, interview_type: str) -> None:
    headers = await _auth_headers(api, email=f"{interview_type}@example.com")

    started = await api.post(
        "/api/v1/start_interview",
        headers=headers,
        json={
            "role": "Senior Backend Engineer",
            "interview_type": interview_type,
            "mode": "quick",
            "difficulty": "senior",
            "max_questions": 3,
            "adversarial_enabled": True,
        },
    )
    assert started.status_code == 201, started.text
    started_body = started.json()
    session_id = started_body["session_id"]
    interview_id = started_body["interview_id"]
    assert started_body["question"]["round"] == interview_type
    assert started_body["session"]["adversarial_enabled"] is True

    continued = await api.post(
        "/api/v1/evaluate_answer",
        headers=headers,
        json={
            "interview_id": interview_id,
            "answer": (
                "I owned a migration, chose consistency over a cache, and reduced p95 latency from 900ms to 240ms."
            ),
        },
    )
    assert continued.status_code == 200, continued.text
    assert continued.json()["evaluation"]["scores"]["relevance"] > 0
    assert continued.json()["next_question"] is not None

    ended = await api.post(
        "/api/v1/evaluate_answer",
        headers=headers,
        json={
            "interview_id": interview_id,
            "answer": "The result was a reliable service with measurable performance improvements.",
            "end_interview": True,
        },
    )
    assert ended.status_code == 200, ended.text
    assert ended.json()["complete"] is True
    assert ended.json()["scorecard"]["questions_answered"] == 2

    history = await api.get("/api/v1/interviews", headers=headers)
    assert [item["interview_id"] for item in history.json()["interviews"]] == [interview_id]
    detail = await api.get(f"/api/v1/interviews/{interview_id}", headers=headers)
    assert detail.status_code == 200, detail.text
    assert len(detail.json()["evaluations"]) == 2
    assert detail.json()["session_id"] == session_id


@pytest.mark.parametrize("adversarial_enabled", [True, False])
async def test_adversarial_enabled_controls_probe_agent(
    api: httpx.AsyncClient,
    fake_llm,
    monkeypatch: pytest.MonkeyPatch,
    adversarial_enabled: bool,
) -> None:
    from app.agents.interviewers.evaluator import _EvaluationDraft
    from app.models.interview import EvaluationScores

    headers = await _auth_headers(api, email=f"probe-{adversarial_enabled}@example.com")
    original_build = fake_llm._build

    def weak_evaluation(schema):
        if schema is _EvaluationDraft:
            return _EvaluationDraft(
                scores=EvaluationScores(
                    relevance=2,
                    depth=2,
                    structure=2,
                    evidence=2,
                    communication=2,
                    role_fit=2,
                ),
                should_follow_up=True,
                follow_up_reason="Evidence is missing.",
            )
        return original_build(schema)

    monkeypatch.setattr(fake_llm, "_build", weak_evaluation)
    started = await api.post(
        "/api/v1/start_interview",
        headers=headers,
        json={
            "role": "Senior Backend Engineer",
            "interview_type": "technical",
            "max_questions": 3,
            "adversarial_enabled": adversarial_enabled,
        },
    )
    assert started.status_code == 201, started.text
    assert started.json()["session"]["adversarial_enabled"] is adversarial_enabled

    evaluation = await api.post(
        "/api/v1/evaluate_answer",
        headers=headers,
        json={
            "interview_id": started.json()["interview_id"],
            "answer": "I made a decision.",
        },
    )
    assert evaluation.status_code == 200, evaluation.text
    assert ("_Challenge" in fake_llm.calls) is adversarial_enabled

    providers = await api.get("/api/v1/providers")
    assert providers.status_code == 200, providers.text
    assert providers.json()["routing"] == "hybrid"


async def test_protected_endpoints_require_auth(api: httpx.AsyncClient) -> None:
    for method, path in (
        ("post", "/api/v1/generate_twin"),
        ("get", "/api/v1/profile"),
        ("get", "/api/v1/interviews"),
        ("post", "/api/v1/generate_report"),
    ):
        response = await getattr(api, method)(path)
        assert response.status_code == 401, f"{method} {path} -> {response.status_code}"
