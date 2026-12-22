# CareerTwin AI

A React/TypeScript web app and FastAPI backend for multi-agent career simulation. A user uploads a resume,
builds a "career twin" against a target role, audits a GitHub portfolio, runs an
adaptive mock interview loop, and receives an evidence-based readiness report
with a time-boxed learning roadmap.

Built with **FastAPI**, **LangGraph**, **Ollama** (with an optional **Adaption**
cloud provider), **PostgreSQL** and **SQLAlchemy 2.x async**, with JWT
authentication and Pydantic v2 contracts at every boundary.

---

## Contents

- [What it does](#what-it-does)
- [Architecture](#architecture)
- [Quick start](#quick-start)
- [Authentication](#authentication)
- [API surface](#api-surface)
- [Hybrid model routing](#hybrid-model-routing)
- [Persistence and memory](#persistence-and-memory)
- [Testing](#testing)
- [Docker](#docker)
- [Documentation](#documentation)
- [Verified status](#verified-status)
- [Limitations](#limitations)
- [License](#license)

---

## What it does

| Stage | Agent | Output |
| --- | --- | --- |
| Resume intelligence | `resume_intelligence` | Parsed profile, skill inventory, projects, explainable ATS score (0–100) |
| ATS deep analysis | `ats` | Job-description alignment, keyword coverage, missing qualifications, grounded recommendations |
| Career twin | `career_twin` | Weighted gap analysis, readiness, match score, trajectory, skill recommendations |
| Future skills | `future_trends` | Grounded trend signals and the skills they change |
| Company research | `company_intelligence` | Company profile, likely interview loop, role-specific preparation plan |
| Project audit | `project_auditor` | Per-repo quality scores across six dimensions, portfolio evaluation |
| Interview loop | `hr`, `technical`, `system_design`, `behavioral`, `hiring_manager`, `adversarial` | Adaptive questions, pressure probes |
| Answer evaluation | `interview_evaluator` | Six-dimension rubric, coaching, red flags |
| Roadmap | `roadmap` | Feasible phases and milestones within a hard hour budget |
| Report | `report` | Executive readiness report that never fabricates missing stages |

Deterministic tools own every number that matters: ATS scoring, gap maths,
repository quality, portfolio score and match score. The language model adds
judgement and narrative on top of those facts. This is what makes a 7B local
model reliable enough for multi-step work.

The 13 product-facing agents above (plus the `hiring_manager` round and the
`interview_evaluator`) are documented in [docs/agent-catalog.md](docs/agent-catalog.md).

---

## Architecture

```
FastAPI routers
   │
   ▼
GraphRuntime (service layer, checkpoint threads, artefact lookups)
   │
   ▼
LangGraph workflows ── resume / career / company / project / interview / roadmap / report
   │
   ├── Agents ── prompts + JSON-Schema constrained output
   ├── Tools  ── ATS, taxonomies, role catalogs, GitHub, memory
   ├── Memory ── SQLite episodic store  ──mirror──▶  PostgreSQL user_memory
   └── Checkpoints ── AsyncPostgresSaver (prod) / SQLite / in-memory
```

Key properties:

- **One graph invocation per request.** The interview graph routes at entry to
  `plan`, `evaluate` or `finalize`, then asks one question and returns.
  LangGraph checkpoints the conversation per `interview_id`, so the HTTP layer
  is stateless.
- **Failure isolation.** A bad repository becomes a warning; the portfolio only
  fails when nothing could be audited. Interviewers degrade on invalid model
  output, not on a dead provider.
- **Grounded knowledge, no invented company facts.** Catalogues mark what is
  curated versus inferred, and unknown companies are labelled as such.
- **Missing data stays missing.** The report emits `status="missing"` sections
  with a reason instead of inventing a stage the candidate never ran.
- **Validated contracts.** Routes never return raw model text; every response is
  a validated Pydantic model.

### Project layout

```
app/
├── agents/            # 15 agents incl. six interviewers + evaluator
├── api/               # legacy routers, v1 routers, deps, middleware, errors
├── core/              # password hashing and JWT
├── db/                # SQLAlchemy entities, repositories, async engine
├── graph/             # LangGraph state, workflows, GraphRuntime
├── memory/            # SQLite artefacts, episodic memory, checkpointer
├── models/            # Pydantic domain contracts
├── providers/         # Ollama, Adaption, hybrid router, redaction
├── schemas/           # versioned API request/response models
├── services/          # model client, documents, text, serialisation
├── tools/             # deterministic tools + grounded catalogues
├── config.py          # CARREERTWIN_* settings
├── container.py       # composition root and health report
└── main.py            # FastAPI app factory

migrations/            # Alembic environment and revisions
scripts/               # container entrypoint
tests/                 # unit, integration, API and security tests
```

See [docs/architecture.md](docs/architecture.md) for the full design.

---

## Quick start

### Requirements

- Python 3.11+ (3.12 recommended)
- Node.js 20+ and npm for the React frontend
- Ollama at `http://localhost:11434` with a local model
- PostgreSQL 14+ for production; SQLite is the zero-service default
- Docker + Docker Compose for the container path

The application **never pulls a model**. The default is `qwen3.5:9b`, with
`llama3.1:8b,gemma4:e4b,qwen3.5:9b` as the configured fallbacks. If none of these
models are installed, `/health` returns `status: "degraded"` with an actionable
detail instead of failing to boot.

### Install

```bash
python -m venv .venv
# Windows
.venv\Scripts\activate
# macOS / Linux
source .venv/bin/activate

pip install -r requirements.txt
pip install pytest pytest-asyncio ruff
```

Or with `uv`:

```bash
uv venv --python 3.12 .venv
uv pip install --python .venv/Scripts/python.exe -r requirements.txt pytest pytest-asyncio ruff
```

### Configure

```bash
cp .env.example .env
```

Every setting uses the `CARREERTWIN_*` prefix. The most important ones:

| Variable | Default | Purpose |
| --- | --- | --- |
| `CARREERTWIN_OLLAMA_BASE_URL` | `http://localhost:11434` | Ollama endpoint |
| `CARREERTWIN_OLLAMA_MODEL` | `qwen3.5:9b` | Preferred local model |
| `CARREERTWIN_OLLAMA_FALLBACK_MODELS` | `llama3.1:8b,gemma4:e4b,qwen3.5:9b` | Fallback models (comma-separated) |
| `CARREERTWIN_DATABASE_URL` | derived SQLite | `postgresql+asyncpg://...` in production |
| `CARREERTWIN_JWT_SECRET_KEY` | `change-me-in-production` | HS256 signing key — replace before deploying |
| `CARREERTWIN_ADAPTION_API_KEY` | unset | Enables the cloud provider when present |
| `CARREERTWIN_CLOUD_CONSENT_DEFAULT` | `false` | Default for sending personal data to the cloud |
| `CARREERTWIN_DATA_DIR` | `./data` | SQLite, checkpoints and local state |
| `CARREERTWIN_GITHUB_TOKEN` | unset | Raises the GitHub rate limit from 60 to 5,000/hour |
| `CARREERTWIN_MAX_UPLOAD_MB` | `8` | Resume upload limit |
| `CARREERTWIN_CORS_ORIGINS` | `*` | Comma-separated origins, or `*` |

Generate a real JWT secret with:

```bash
python -c "import secrets; print(secrets.token_urlsafe(48))"
```

### Run

```bash
python -m app.cli
# or
uvicorn app.main:app --reload
```

Open `http://localhost:8000/docs` for the OpenAPI UI, `http://localhost:8000/api/v1/health`
for the versioned health surface, and `http://localhost:8000/health` for the
legacy diagnostics view.

Run the frontend in a second terminal:

```bash
cd frontend
npm ci
npm run dev
```

Vite serves the app at `http://localhost:3000` and proxies `/api` requests to
the backend at `http://localhost:8000` by default. Override the proxy target
with `VITE_API_PROXY_TARGET` when the backend runs elsewhere.

### Database migrations

PostgreSQL schema changes are owned by Alembic. SQLite development/test
databases are created automatically.

```bash
# apply
alembic upgrade head

# create a new revision after changing models
alembic revision --autogenerate -m "describe the change"

# revert the last revision
alembic downgrade -1
```

---

## Authentication

Registration, login and the health/readiness/provider endpoints are public.
Other `/api/v1` user and data endpoints require a bearer access token.

```bash
# register (returns an access token)
curl -X POST http://localhost:8000/api/v1/auth/register \
  -H "Content-Type: application/json" \
  -d '{"email":"ada@example.com","password":"supersecret123","full_name":"Ada Lovelace"}'

# login
curl -X POST http://localhost:8000/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email":"ada@example.com","password":"supersecret123"}'
```

Use the returned `access_token` as `Authorization: Bearer <token>`.

- Passwords are hashed with bcrypt.
- Tokens are HS256 JWTs signed with `CARREERTWIN_JWT_SECRET_KEY`.
- Sessions and artefacts are scoped to the authenticated user; cross-user reads
  and deletes are rejected with `403` or `404`.
- `DELETE /api/v1/me` removes the account and every owned record, plus LangGraph
  memory artefacts and checkpoint threads.

---

## API surface

The stable surface is versioned under `/api/v1`. The original unversioned
routers remain mounted for backwards compatibility.

### Versioned endpoints

| Method | Path | Auth | Purpose |
| --- | --- | --- | --- |
| `POST` | `/api/v1/auth/register` | — | Create an account and return a token |
| `POST` | `/api/v1/auth/login` | — | Exchange credentials for a token |
| `GET` | `/api/v1/auth/me` | Bearer | Current user |
| `GET` | `/api/v1/profile` | Bearer | Career profile |
| `PATCH` | `/api/v1/profile` | Bearer | Update career profile |
| `GET` | `/api/v1/memory` | Bearer | User-scoped long-term memory entries |
| `DELETE` | `/api/v1/me` | Bearer | Delete the account and all owned data |
| `POST` | `/api/v1/upload_resume` | Bearer | Parse and analyse a PDF/DOCX/MD/TXT resume |
| `POST` | `/api/v1/analyze_resume` | Bearer | ATS score against a job description |
| `POST` | `/api/v1/generate_twin` | Bearer | Career twin and optional future trends |
| `POST` | `/api/v1/future_skills` | Bearer | Skills demanded by future trends |
| `POST` | `/api/v1/company_match` | Bearer | Company profile, loop and preparation plan |
| `POST` | `/api/v1/project_audit` | Bearer | Audit GitHub repositories and score the portfolio |
| `POST` | `/api/v1/start_interview` | Bearer | Start a resumable interview loop |
| `POST` | `/api/v1/evaluate_answer` | Bearer | Grade an answer, ask the next question or finalise |
| `GET` | `/api/v1/interviews` | Bearer | Interview history |
| `GET` | `/api/v1/interviews/{interview_id}` | Bearer | Transcript and scorecard |
| `POST` | `/api/v1/generate_roadmap` | Bearer | Time-boxed learning plan |
| `POST` | `/api/v1/generate_report` | Bearer | Aggregate whatever stages exist |
| `GET` | `/api/v1/career_twin` | Bearer | Latest career twin for a session |
| `GET` | `/api/v1/roadmaps` | Bearer | Latest roadmap for a session |
| `GET` | `/api/v1/reports` | Bearer | Latest report for a session |
| `DELETE` | `/api/v1/sessions/{session_id}` | Bearer | Delete one session and its artefacts |
| `GET` | `/api/v1/health` | — | Liveness, database and provider health |
| `GET` | `/api/v1/ready` | — | Readiness for serving traffic |
| `GET` | `/api/v1/providers` | — | Provider configuration without secrets |

Full request/response contracts, error envelopes and examples are in
[docs/api-contracts.md](docs/api-contracts.md).

### Example flow

```bash
TOKEN="<access_token>"
AUTH="Authorization: Bearer $TOKEN"

# 1. Upload a resume
curl -X POST http://localhost:8000/api/v1/upload_resume \
  -H "$AUTH" \
  -F "file=@resume.pdf" \
  -F "target_role=Senior Backend Engineer"
# → { "session_id": "ses_...", "resume_id": "res_...", "analysis": {...} }

# 2. Generate the career twin
curl -X POST http://localhost:8000/api/v1/generate_twin \
  -H "$AUTH" -H "Content-Type: application/json" \
  -d '{"session_id":"ses_...","target_role":"Senior Backend Engineer","include_trends":true}'

# 3. Start and answer an interview
curl -X POST http://localhost:8000/api/v1/start_interview \
  -H "$AUTH" -H "Content-Type: application/json" \
  -d '{"session_id":"ses_...","role":"Senior Backend Engineer","max_questions":5}'

curl -X POST http://localhost:8000/api/v1/evaluate_answer \
  -H "$AUTH" -H "Content-Type: application/json" \
  -d '{"session_id":"ses_...","interview_id":"int_...","answer":"I owned ...","end_interview":true}'

# 4. Generate the report
curl -X POST http://localhost:8000/api/v1/generate_report \
  -H "$AUTH" -H "Content-Type: application/json" \
  -d '{"session_id":"ses_..."}'
```

Set `"allow_cloud": true` on any request that contains personal data to permit
that request to use the cloud provider. Omitting it uses
`CARREERTWIN_CLOUD_CONSENT_DEFAULT` (false by default).

---

## Hybrid model routing

The router chooses a provider per task kind:

- **Local (Ollama)** by default for routine work and anything that touches
  personal data.
- **Cloud (Adaption)** for the task kinds listed in
  `CARREERTWIN_ROUTING_CLOUD_TASKS`, **only** when cloud consent is granted for
  the request.
- **Fallback** from cloud to local on provider failure. Fallback from local to
  cloud is blocked for personal-data tasks unless consent was granted.
- **Redaction** of emails, phone numbers and other direct identifiers before any
  cloud call.

Cloud inference is disabled unless `CARREERTWIN_ADAPTION_API_KEY` is set (or
`CARREERTWIN_ADAPTION_ENABLED=true`). The full matrix, consent rules and
operations guide are in
[docs/ai-provider-configuration.md](docs/ai-provider-configuration.md).

---

## Persistence and memory

Two layers, as required:

1. **Short-term orchestration state** — LangGraph checkpoints. PostgreSQL via
   `AsyncPostgresSaver` when `CARREERTWIN_DATABASE_URL` points at Postgres,
   otherwise a SQLite file, otherwise in-memory.
2. **Long-term, user-scoped memory** — the relational `user_memory` table in
   PostgreSQL. The local SQLite episodic store indexes memories for fast recall
   and mirrors every write into `user_memory` through the composition root.

The domain schema (20 tables: users, profiles, sessions, resumes, analyses,
twins, skills, gaps, company research, project audits, interview sessions,
questions, answers, evaluations, roadmaps, milestones, reports, executions,
memory) is documented in [docs/database-design.md](docs/database-design.md).

---

## Testing

```bash
.venv\Scripts\python.exe -m pytest
.venv\Scripts\python.exe -m mypy app
.venv\Scripts\ruff.exe check app tests migrations
.venv\Scripts\ruff.exe format --check app tests migrations
npm --prefix frontend run build
npm --prefix frontend run lint
npm --prefix frontend run test:e2e
```

The suite injects a deterministic fake model and an `httpx.MockTransport` for
GitHub, so no live Ollama server or network access is required. The end-to-end
test exercises resume → ATS → career twin → future skills → company → portfolio
→ interview → evaluation → roadmap → report → session deletion, including
cross-user isolation and prompt-injection handling.

The Playwright suite starts its own API and Vite servers, uses a disposable
SQLite database, and removes reliance on local `.env` API URLs. Install the
browser once with `npx --prefix frontend playwright install chromium`.

### Run the suite against PostgreSQL

The API tests can run against the production dialect and the Postgres
checkpointer:

```bash
CARREERTWIN_TEST_DATABASE_URL="postgresql+asyncpg://careertwin:careertwin@localhost:5432/careertwin" \
  pytest
```

The schema is reset before each test. On Windows PowerShell:

```powershell
$env:CARREERTWIN_TEST_DATABASE_URL="postgresql+asyncpg://careertwin:careertwin@localhost:5432/careertwin"
.venv\Scripts\python.exe -m pytest
```

---

## Docker

```bash
docker compose up --build -d
```

The compose stack starts:

- `postgres` — PostgreSQL 16 with a healthcheck and a named volume.
- `api` — the FastAPI container. Its entrypoint applies Alembic migrations when
  the database is Postgres, then starts Uvicorn. It connects to Ollama running
  natively on the host through `host.docker.internal:11434`.

The API binds to `http://localhost:8000`. Install and start Ollama on the host,
then pull one of the configured models once:

```bash
ollama pull qwen3.5:9b
```

Set `CARREERTWIN_JWT_SECRET_KEY` in the environment (or a `.env` file next to
`docker-compose.yml`) before deployment. PostgreSQL is bound to loopback by
default; do not expose it directly to untrusted networks.

Useful overrides:

| Variable | Default | Purpose |
| --- | --- | --- |
| `POSTGRES_PASSWORD` | `careertwin` | Postgres password |
| `POSTGRES_PORT` | `5432` | Host port for Postgres |
| `API_PORT` | `8000` | Host port for the API |

```bash
docker compose logs -f api
docker compose down
```

The image runs as a non-root user (`uid 10001`) and includes a `HEALTHCHECK`
against `/health`.

---

## Documentation

- [Architecture](docs/architecture.md)
- [Agent catalogue](docs/agent-catalog.md)
- [API contracts](docs/api-contracts.md)
- [Database design](docs/database-design.md)
- [AI provider configuration](docs/ai-provider-configuration.md)
- [Privacy and security](docs/privacy-and-security.md)

---

## Verified status

Verified during the current release-validation run:

- Backend tests and lint/format — see `reports/` and
  [runtime-validation-report.md](runtime-validation-report.md) for exact
  commands, exit codes and limitations.
- Frontend production build, lint and Playwright journeys — see the same
  evidence reports for counts and browser coverage.
- Docker configuration and live service evidence are distinguished from the
  currently running containers, which may not include unpushed changes.
- Live cloud-provider inference is not claimed unless an Adaption request was
  verified with configured credentials.

---

## Limitations

- Local 7B models are slower and less consistent than hosted models. The
  deterministic scoring layer keeps numbers stable; narrative quality still
  depends on the model.
- Company intelligence is based on a curated catalogue plus role requirements.
  It is not a live web-search product.
- GitHub analysis is metadata-only (no code execution). Private repositories
  need a token.
- Cloud routing remains disabled until an Adaption API key is configured; the
  end-to-end cloud path is therefore untested here.
- Multi-worker deployments should run a single migration job before scaling the
  API; the container entrypoint migrates on every boot, which is safe with
  `alembic upgrade head` but redundant.

## License

MIT.
