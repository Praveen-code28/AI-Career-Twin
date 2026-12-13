"""End-to-end API tests against a deterministic fake model."""

from __future__ import annotations

import httpx

from tests.conftest import FAKE_MODEL

RESUME_TEXT = """
Ada Lovelace
Senior Backend Engineer

SUMMARY
Backend engineer with 6 years building Python services and data platforms.

EXPERIENCE
Acme — Senior Backend Engineer (2021 - Present)
- Cut p95 latency by 45% for 2M requests/day.
- Led a four-engineer team migrating billing to PostgreSQL.
- Built FastAPI services with contract tests and CI.

SKILLS
Python, FastAPI, PostgreSQL, AWS, Docker, Git
"""


async def test_health_and_agent_catalog(api: httpx.AsyncClient) -> None:
    health = await api.get("/health")
    assert health.status_code == 200
    body = health.json()
    assert body["status"] == "ok"
    assert body["model"]["active_model"] == FAKE_MODEL
    assert body["model"]["available"] is True
    assert {component["name"] for component in body["components"]} == {
        "database",
        "checkpointer",
        "model",
    }

    catalog = await api.get("/agents")
    assert catalog.status_code == 200
    names = {agent["name"] for agent in catalog.json()["agents"]}
    assert {
        "resume_intelligence",
        "career_twin",
        "future_trends",
        "company_intelligence",
        "project_auditor",
        "technical_interviewer",
        "adversarial",
        "interview_evaluator",
        "roadmap",
        "report",
    } <= names
    tool_names = {tool["name"] for tool in catalog.json()["tools"]}
    assert {"resume_parser", "ats_scorer", "github_repo", "role_requirements"} <= tool_names


async def test_full_session_flow(api: httpx.AsyncClient) -> None:
    resume = await api.post(
        "/upload_resume",
        data={"text": RESUME_TEXT, "target_role": "Senior Backend Engineer"},
    )
    assert resume.status_code == 200, resume.text
    resume_body = resume.json()
    session_id = resume_body["session_id"]
    assert session_id.startswith("ses_")
    assert resume_body["analysis"]["resume"]["candidate_name"] == "Ada Lovelace"
    assert resume_body["analysis"]["ats"]["overall"] > 0
    assert resume_body["analysis"]["resume"]["skills"]

    twin = await api.post(
        "/create_career_twin",
        json={
            "session_id": session_id,
            "target_role": "Senior Backend Engineer",
            "industry": "fintech",
            "include_trends": True,
        },
    )
    assert twin.status_code == 200, twin.text
    twin_body = twin.json()
    assert "Backend Engineer" in twin_body["career_twin"]["target_role"]
    assert 0 <= twin_body["career_twin"]["match_score"] <= 100
    assert twin_body["future_trends"]["trends"]

    company = await api.post(
        "/company_analysis",
        json={
            "session_id": session_id,
            "company": "Acme",
            "role": "Senior Backend Engineer",
            "industry": "fintech",
        },
    )
    assert company.status_code == 200, company.text
    assert company.json()["analysis"]["company"]["name"]

    portfolio = await api.post(
        "/project_audit",
        json={"session_id": session_id, "repositories": ["ada/demo", "https://github.com/ada/demo"]},
    )
    assert portfolio.status_code == 200, portfolio.text
    portfolio_body = portfolio.json()["portfolio"]
    assert len(portfolio_body["projects"]) == 1
    assert portfolio_body["projects"][0]["snapshot"]["metrics"]["has_tests"] is True
    assert portfolio_body["overall_score"] > 0

    roadmap = await api.post(
        "/generate_roadmap",
        json={
            "session_id": session_id,
            "target_role": "Senior Backend Engineer",
            "horizon_weeks": 8,
            "hours_per_week": 10,
        },
    )
    assert roadmap.status_code == 200, roadmap.text
    roadmap_body = roadmap.json()["roadmap"]
    assert roadmap_body["phases"]
    assert roadmap_body["total_hours"] <= 8 * 10

    interview = await api.post(
        "/start_interview",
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
    assert interview.status_code == 200, interview.text
    interview_body = interview.json()
    interview_id = interview_body["interview_id"]
    assert interview_id.startswith("int_")
    assert interview_body["question"]["question"]
    assert interview_body["progress"]["total"] == 3

    evaluation = await api.post(
        "/evaluate_answer",
        json={
            "session_id": session_id,
            "interview_id": interview_id,
            "answer": (
                "At Acme the billing API hit 2M requests/day and p95 was 900ms. "
                "I owned the migration to PostgreSQL, chose read replicas over a cache "
                "because consistency mattered, and cut p95 to 240ms in six weeks."
            ),
            "end_interview": True,
        },
    )
    assert evaluation.status_code == 200, evaluation.text
    evaluation_body = evaluation.json()
    assert evaluation_body["complete"] is True
    assert evaluation_body["scorecard"]["overall_score"] >= 70
    assert evaluation_body["scorecard"]["questions_answered"] == 1

    transcript = await api.get(f"/sessions/{session_id}/interviews/{interview_id}")
    assert transcript.status_code == 200, transcript.text
    transcript_body = transcript.json()
    assert len(transcript_body["turns"]) == 1
    assert transcript_body["turns"][0]["answer"]
    assert transcript_body["scorecard"]["overall_score"] >= 70

    report = await api.post("/generate_report", json={"session_id": session_id})
    assert report.status_code == 200, report.text
    report_body = report.json()["report"]
    assert report_body["candidate_name"] == "Ada Lovelace"
    assert report_body["overall_readiness"] > 0
    assert report_body["sections"]
    assert any(section["id"] == "resume" and section["status"] == "available" for section in report_body["sections"])
    assert all(section["id"] != "unknown" for section in report_body["sections"])

    state = await api.get(f"/sessions/{session_id}")
    assert state.status_code == 200, state.text
    state_body = state.json()
    assert state_body["active_interview_id"] is None
    assert "Resume intelligence" in state_body["completed_stages"]
    assert "Interview simulation" in state_body["completed_stages"]
    assert any(artifact["kind"] == "final_report" for artifact in state_body["artifacts"])

    deleted = await api.delete(f"/sessions/{session_id}")
    assert deleted.status_code == 200
    assert deleted.json()["deleted"] is True

    missing = await api.get(f"/sessions/{session_id}")
    assert missing.status_code == 404
    assert missing.json()["error"]["code"] == "session_not_found"


async def test_error_envelopes(api: httpx.AsyncClient) -> None:
    empty_resume = await api.post("/upload_resume", data={})
    assert empty_resume.status_code == 422
    assert empty_resume.json()["error"]["code"] == "validation_error"

    unknown_session = await api.get("/sessions/ses_does_not_exist")
    assert unknown_session.status_code == 404
    error = unknown_session.json()["error"]
    assert error["code"] == "session_not_found"
    assert error["details"]["request_id"]

    no_interview = await api.post(
        "/evaluate_answer",
        json={"session_id": "ses_missing", "answer": "An answer without a question."},
    )
    assert no_interview.status_code == 409
    assert no_interview.json()["error"]["code"] == "conflict"

    bad_report = await api.post("/generate_report", json={"session_id": "ses_missing"})
    assert bad_report.status_code == 404
    assert bad_report.json()["error"]["code"] == "artifact_not_found"


async def test_request_id_is_echoed(api: httpx.AsyncClient) -> None:
    response = await api.get("/health", headers={"X-Request-ID": "req_test_123"})
    assert response.status_code == 200
    assert response.headers["X-Request-ID"] == "req_test_123"
    assert "X-Process-Time-Ms" in response.headers
