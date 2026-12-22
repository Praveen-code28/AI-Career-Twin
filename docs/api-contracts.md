# API contracts

Base URL: `http://localhost:8000`

The stable surface is versioned under `/api/v1`. The original unversioned
routers remain mounted for backwards compatibility; they are listed at the end.

Every request and response is a Pydantic v2 model. Inbound models forbid extra
fields, so a typo fails fast with `422`. The API never returns raw model text.

---

## Conventions

### Authentication

`Authorization: Bearer <access_token>` on every endpoint except
`/api/v1/health`, `/api/v1/ready` and `/api/v1/providers`.

### Request metadata

- `X-Request-ID` is honoured when supplied and generated otherwise.
- It is echoed in the response header and in `meta.request_id`.

### Response envelope

Endpoints that produce model-backed artefacts include:

```json
{
  "meta": {
    "request_id": "req_...",
    "session_id": "ses_...",
    "model": "qwen3.5:9b",
    "duration_ms": 1234,
    "warnings": [],
    "generated_at": "2026-12-13T12:00:00Z"
  }
}
```

### Error envelope

```json
{
  "error": {
    "code": "artifact_not_found",
    "message": "No career twin found for this session.",
    "details": {"request_id": "req_..."}
  }
}
```

Common codes:

| HTTP | Code | Meaning |
| --- | --- | --- |
| 401 | `authentication_failed` | Missing, malformed, expired or invalid token |
| 403 | `forbidden` | The resource belongs to another user |
| 404 | `artifact_not_found` / `session_not_found` | Missing session or artefact |
| 409 | `conflict` | Duplicate email, unknown interview, state conflict |
| 422 | `validation_error` | Invalid payload, unsupported upload, oversized file |
| 422 | `unsupported_document` / `document_too_large` | Upload validation |
| 503 | `model_unavailable` | No provider could serve the request |
| 500 | `llm_output_error` | Structured output failed after repair retries |

### Consent

`allow_cloud` on any request that carries personal data opts that request into
cloud processing. Omit it to use `CARREERTWIN_CLOUD_CONSENT_DEFAULT`
(`false` by default).

---

## Authentication and profile

### `POST /api/v1/auth/register` → `201`

```json
{"email": "ada@example.com", "password": "supersecret123", "full_name": "Ada Lovelace"}
```

Response (`TokenResponse`):

```json
{
  "access_token": "<jwt>",
  "token_type": "bearer",
  "expires_in": 7200,
  "user": {"id": "...", "email": "ada@example.com", "full_name": "Ada Lovelace", "is_active": true, "created_at": "..."}
}
```

- `409 conflict` if the email already exists.
- `422` if the password is shorter than `CARREERTWIN_PASSWORD_MIN_LENGTH`.

### `POST /api/v1/auth/login` → `200`

```json
{"email": "ada@example.com", "password": "supersecret123"}
```

Returns the same `TokenResponse`. Wrong credentials return `401
authentication_failed`.

### `GET /api/v1/auth/me` → `200`

Returns `UserOut`. Inactive or deleted accounts return `401`.

### `GET /api/v1/profile` → `200`

Returns `ProfileOut`:

```json
{
  "user_id": "...",
  "headline": null,
  "location": null,
  "target_role": null,
  "years_experience": null,
  "preferences": {},
  "default_session_id": null
}
```

The profile is created on first read.

### `PATCH /api/v1/profile` → `200`

Accepts any subset of `headline`, `location`, `target_role`,
`years_experience`, `preferences`. Returns the updated `ProfileOut`.

### `GET /api/v1/memory?session_id=&limit=50` → `200`

```json
{"count": 2, "items": [{"id": "...", "kind": "observation", "agent": "resume_intelligence", "content": "...", "importance": 0.6, "created_at": "..."}]}
```

`limit` is clamped to 1–200. Entries are user-scoped and survive across
sessions; pass `session_id` to filter.

### `DELETE /api/v1/me` → `200`

Deletes the account, all owned rows, LangGraph memory artefacts and checkpoint
threads. The access token becomes unusable.

```json
{"deleted": true, "detail": "All user data has been deleted."}
```

---

## Resume

### `POST /api/v1/upload_resume` → `201`

`multipart/form-data`:

| Field | Type | Required | Notes |
| --- | --- | --- | --- |
| `file` | file | yes | PDF, DOCX, MD or TXT; limit `CARREERTWIN_MAX_UPLOAD_MB` |
| `target_role` | string | no | Used to ground the analysis |
| `session_id` | string | no | Reuse an existing session; created if omitted |
| `allow_cloud` | bool | no | Cloud consent for this request |

Response (`UploadResumeResponse`):

```json
{
  "session_id": "ses_...",
  "resume_id": "res_...",
  "analysis": {
    "resume": {"candidate_name": "Ada Lovelace", "headline": "...", "contact": {}, "experience": [], "education": [], "projects": [], "skills": []},
    "ats": {"overall": 82.0, "keyword_coverage": 0.7, "subscores": {}, "missing_keywords": [], "recommendations": []},
    "skills": {"groups": [], "total": 6},
    "warnings": []
  },
  "upload": {"filename": "resume.pdf", "content_type": "application/pdf", "size_bytes": 12345},
  "meta": {"request_id": "req_...", "session_id": "ses_...", "model": "...", "duration_ms": 1200, "warnings": [], "generated_at": "..."}
}
```

Errors:

- `422 unsupported_document` for an unsupported extension or empty file.
- `422 document_too_large` above the configured limit.
- `422 validation_error` when the document has too little readable text.

### `POST /api/v1/analyze_resume` → `200`

```json
{
  "session_id": "ses_...",
  "resume_id": "res_...",
  "text": null,
  "job_description": "Senior backend engineer ...",
  "target_role": "Senior Backend Engineer",
  "allow_cloud": false
}
```

`text` lets a caller submit raw text without a prior upload. `resume_id`
selects a stored resume; otherwise the latest one in the session is used.

Response: `{session_id, resume_id, report, meta}` where `report` contains the
deterministic ATS fields plus the agent review. `report.deterministic` is true.

---

## Career twin and future skills

### `POST /api/v1/generate_twin` → `201`

```json
{
  "session_id": "ses_...",
  "resume_id": null,
  "target_role": "Senior Backend Engineer",
  "industry": "fintech",
  "job_description": null,
  "include_trends": true,
  "allow_cloud": false
}
```

Response:

```json
{
  "session_id": "ses_...",
  "career_twin": {
    "target_role": "Senior Backend Engineer",
    "match_score": 74.0,
    "readiness": "close",
    "gaps": [{"skill": "Kafka", "current_level": "none", "required_level": "working", "priority": "high", "weight": 0.2}],
    "trajectory": {"points": []},
    "recommendations": [],
    "strengths": []
  },
  "future_trends": {"trends": [], "generated_at": "..."},
  "meta": {}
}
```

`future_trends` is `null` when `include_trends` is false.

### `POST /api/v1/future_skills` → `200`

```json
{"session_id": "ses_...", "target_role": "ML Engineer", "focus_areas": ["genai"], "allow_cloud": false}
```

Response: `{session_id, trends, meta}` where `trends` is a `FutureTrends`.

### `GET /api/v1/career_twin?session_id=ses_...` → `200`

Returns `{session_id, career_twin, updated_at}`. `404 artifact_not_found` when
the session has no twin (or does not belong to the caller).

---

## Company and portfolio

### `POST /api/v1/company_match` → `201`

```json
{
  "session_id": "ses_...",
  "company": "Acme",
  "role": "Senior Backend Engineer",
  "industry": "fintech",
  "job_description": null,
  "allow_cloud": false
}
```

Response: `{session_id, analysis, meta}` with a `CompanyAnalysis` containing
the profile, culture signals, interview pattern, fit, preparation plan and
sources.

### `POST /api/v1/project_audit` → `201`

```json
{"session_id": "ses_...", "repositories": ["ada/demo", "https://github.com/ada/other"], "target_role": "Senior Backend Engineer", "allow_cloud": false}
```

Up to 8 repositories. Duplicate URLs and `owner/repo` forms are normalised and
deduplicated.

Response: `{session_id, portfolio, meta}` with a `PortfolioEvaluation`:

```json
{
  "projects": [{"repository": "ada/demo", "quality": {"documentation": 8, "testing": 6, "ci": 7, "structure": 8, "activity": 5, "maintainability": 7}, "summary": "..."}],
  "overall_score": 7.1,
  "strengths": [],
  "gaps": [],
  "recommendations": []
}
```

A repository that cannot be fetched adds a warning; the portfolio fails only
when nothing could be audited.

---

## Interview

### `POST /api/v1/start_interview` → `201`

```json
{
  "session_id": "ses_...",
  "role": "Senior Backend Engineer",
  "company": "Acme",
  "interview_type": "technical",
  "mode": "quick",
  "difficulty": "senior",
  "rounds": null,
  "max_questions": 5,
  "adversarial_enabled": true,
  "focus_areas": [],
  "allow_cloud": false
}
```

Enums:

- `interview_type`: `hr`, `technical`, `system_design`, `behavioral`,
  `hiring_manager`, `adversarial`.
- `mode`: `quick`, `full_loop`, `custom`.
- `difficulty`: `junior`, `mid`, `senior`, `staff`.

Response:

```json
{
  "session_id": "ses_...",
  "interview_id": "int_...",
  "question": {"id": "...", "round": "technical", "question": "...", "rationale": "...", "evaluation_criteria": [], "difficulty": "senior"},
  "session": {"interview_id": "int_...", "status": "active", ...},
  "progress": {"answered": 0, "total": 5, "remaining": 5},
  "meta": {}
}
```

### `POST /api/v1/evaluate_answer` → `200`

```json
{
  "session_id": "ses_...",
  "interview_id": "int_...",
  "answer": "At Acme ...",
  "end_interview": false,
  "allow_cloud": false
}
```

Response:

```json
{
  "session_id": "ses_...",
  "interview_id": "int_...",
  "evaluation": {"overall_score": 7.8, "scores": {"clarity": 8, "depth": 7, "...": 0}, "strengths": [], "gaps": [], "coaching": [], "red_flags": []},
  "next_question": {"question": "..."} ,
  "progress": {"answered": 1, "total": 5, "remaining": 4},
  "session": {"status": "active"},
  "scorecard": null,
  "complete": false,
  "meta": {}
}
```

When `end_interview` is true or the question budget is exhausted, the graph
finalises: `next_question` is `null`, `complete` is `true` and `scorecard`
contains the aggregate score and hire recommendation.

### `GET /api/v1/interviews` → `200`

```json
{"interviews": [{"interview_id": "int_...", "session_id": "ses_...", "role": "...", "interview_type": "technical", "status": "completed", "created_at": "..."}]}
```

### `GET /api/v1/interviews/{interview_id}` → `200`

Returns `{interview_id, session_id, role, interview_type, status, questions, evaluations, scorecard}`.
Questions and evaluations are ordered. Cross-user access returns `403`.

---

## Roadmap and report

### `POST /api/v1/generate_roadmap` → `201`

```json
{"session_id": "ses_...", "target_role": "Senior Backend Engineer", "horizon_weeks": 12, "hours_per_week": 8, "focus_areas": [], "allow_cloud": false}
```

Response: `{session_id, roadmap, meta}`. The roadmap satisfies
`total_hours <= horizon_weeks * hours_per_week`.

```json
{
  "target_role": "...",
  "horizon_weeks": 12,
  "hours_per_week": 8,
  "phases": [{"order": 1, "name": "Fundamentals", "duration_weeks": 2, "objectives": [], "skills": [], "projects": [], "resources": [], "success_metrics": [], "estimated_hours": 16}],
  "milestones": [{"week": 2, "title": "...", "outcome": "..."}],
  "total_hours": 96
}
```

### `POST /api/v1/generate_report` → `201`

```json
{"session_id": "ses_...", "allow_cloud": false}
```

Response: `{session_id, report, meta}` with a `FinalReport`:

```json
{
  "candidate_name": "Ada Lovelace",
  "overall_readiness": 72.0,
  "executive_summary": "...",
  "strengths": [],
  "gaps": [],
  "top_actions": [],
  "sections": [{"stage": "career_twin", "status": "complete", "summary": "...", "findings": []}]
}
```

Stages that were not run appear with `status: "missing"` and a reason.

### `GET /api/v1/roadmaps?session_id=` → `200`

`{session_id, roadmap, created_at}`; `404` when none exists.

### `GET /api/v1/reports?session_id=` → `200`

`{session_id, report, created_at}`; `404` when none exists.

---

## Session deletion

### `DELETE /api/v1/sessions/{session_id}` → `200`

Deletes the session, relational artefacts, mirrored memories, LangGraph memory
artefacts and every checkpoint thread.

```json
{"session_id": "ses_...", "deleted": true}
```

Cross-user access returns `403 forbidden`.

---

## System

### `GET /api/v1/health` → `200`

```json
{
  "status": "ok",
  "version": "1.0.0",
  "environment": "production",
  "database": "ok",
  "providers": {
    "local": {"name": "ollama", "available": true, "detail": null, "models": ["qwen3.5:9b", "llama3.1:8b", "gemma4:e4b"], "fallback_used": false},
    "cloud": null
  },
  "detail": null
}
```

`status` is `degraded` when the database is unreachable or no provider is
available. The endpoint still returns `200` so orchestrators can distinguish
"alive but degraded" from "dead".

### `GET /api/v1/ready` → `200`

```json
{"ready": true, "database": true, "local_model": true, "cloud_provider": "disabled"}
```

### `GET /api/v1/providers` → `200`

Provider availability and configuration **without secrets**: routing mode,
cloud-preferred task kinds, consent default, redaction flag, model names and
whether the cloud provider is configured.

---

## Legacy (unversioned) endpoints

These remain mounted for backwards compatibility. They are not covered by the
JWT requirement and should not be used by new clients.

| Method | Path |
| --- | --- |
| `GET` | `/health`, `/agents` |
| `POST` | `/upload_resume` |
| `POST` | `/create_career_twin` |
| `POST` | `/company_analysis` |
| `POST` | `/project_audit` |
| `POST` | `/start_interview`, `/evaluate_answer` |
| `POST` | `/generate_roadmap`, `/generate_report` |
| `GET` | `/sessions/{session_id}` |
| `GET` | `/sessions/{session_id}/interviews/{interview_id}` |
| `DELETE` | `/sessions/{session_id}` |

Legacy session routes (`/sessions/{session_id}` and its interview transcript
route) require a bearer token and enforce session ownership. Other legacy
workflow routes remain unauthenticated; do not expose them to untrusted
clients. New clients should use the versioned API.

The interactive contract reference is available at `/docs` and
`/openapi.json`.
