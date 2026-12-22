# Architecture

CareerTwin AI is a full-stack multi-agent career simulation platform consisting of a **React + TypeScript** web application (`frontend/`) and a **FastAPI + LangGraph** backend (`app/`). HTTP handlers are thin; all business logic lives in LangGraph workflows, agents, and deterministic tools. The composition root (`app/container.py`) owns every long-lived resource and is created once by the FastAPI lifespan.

---

## 1. Layers

```
┌──────────────────────────────────────────────────────────────────┐
│ Frontend            React 19, TypeScript, Vite, Tailwind, RHF    │
├──────────────────────────────────────────────────────────────────┤
│ HTTP layer          FastAPI routers, middleware, error envelope  │
├──────────────────────────────────────────────────────────────────┤
│ Service layer       GraphRuntime, DocumentService, security      │
├──────────────────────────────────────────────────────────────────┤
│ Orchestration       LangGraph workflows + checkpointer           │
├──────────────────────────────────────────────────────────────────┤
│ Agents              Pydantic-validated structured generation     │
├──────────────────────────────────────────────────────────────────┤
│ Tools / providers   deterministic scoring, GitHub, Ollama, cloud │
├──────────────────────────────────────────────────────────────────┤
│ Persistence         SQLAlchemy async ORM + Alembic + SQLite      │
└──────────────────────────────────────────────────────────────────┘
```

### HTTP layer

- `app/main.py` builds the app, installs `RequestContextMiddleware`, CORS and
  exception handlers, mounts the legacy routers and `/api/v1`.
- Legacy routers remain mounted so existing integrations and tests keep working.
- `/api/v1` routers delegate to `GraphRuntime`, `RepositoryBundle` and the
  container. They never call `ainvoke` directly.
- Every error derives from `CareerTwinError` and is rendered as
  `{"error": {"code", "message", "details"}}` with a stable HTTP status.

### Service layer

- `GraphRuntime` (`app/graph/runtime.py`) compiles workflows, configures
  checkpoint threads, resolves artefacts and reads cross-workflow context
  (candidate digest, active interview).
- `DocumentService` enforces upload type and size limits before parsing.
- `app/core/security.py` owns bcrypt hashing and JWT encode/decode.

### Orchestration

Seven graphs, one per workflow:

| Graph | Nodes | Shape |
| --- | --- | --- |
| Resume | `ingest → analyze → persist` | Linear |
| Career | `load_resume → (trends) → career → persist` | Conditional trends branch |
| Company | `load_resume → analyze → persist` | Linear |
| Project | `fan_out(audit_repo) → portfolio → persist` | LangGraph fan-out per repository |
| Interview | `plan / evaluate → ask → finalize` | Conditional routing, checkpointed |
| Roadmap | `load_context → draft → review → persist` | Review loop with a bounded retry |
| Report | `generate → persist` | Read-only aggregation |

The interview graph is the only stateful one. It is compiled with the
checkpointer and keyed by `interview_id`, so each HTTP call resumes the same
conversation.

### Agents and tools

Agents are registered once in `app/agents/catalog.py` and resolved by canonical
name. Each agent declares:

- `name`, `title`, `description`, `stage`
- `skills` and `tool_names`
- an internal Pydantic schema for structured output

The model client (`app/services/llm.py` or `app/providers/router.py`) enforces a
JSON Schema, parses the response, validates it, and performs a bounded repair
retry. Raw model text is never returned to a client.

Deterministic tools compute ATS scores, gaps, repository quality, portfolio
scores and match scores. See [agent-catalog.md](agent-catalog.md).

### Persistence

- SQLAlchemy 2.x async engine with `asyncpg` (PostgreSQL) or `aiosqlite`
  (SQLite).
- Alembic owns the PostgreSQL schema. SQLite uses `create_all` for development
  and tests; WAL, `synchronous=NORMAL` and a 30s busy timeout let the ORM and
  the local memory store share one file.
- `RepositoryBundle` groups 12 repositories and exposes user-scoped queries,
  upserts, artefact reads and cascade purges.

See [database-design.md](database-design.md).

---

## 2. Request lifecycle

```
Client
  │  Authorization: Bearer <JWT>
  ▼
RequestContextMiddleware            assigns/propagates X-Request-ID
  ▼
Route dependency chain
  ├── get_app_settings             app.state.settings (not the global singleton)
  ├── get_current_user             decode JWT → load User → reject inactive
  ├── RepositoriesDep              one AsyncSession per request
  └── GraphsDep                    shared GraphRuntime
  ▼
Route handler
  ├── apply_cloud_consent(...)     sets a per-request ContextVar
  ├── resolve_session(...)         creates/validates the user-owned session
  ├── repos.session.commit()       releases the ORM write lock
  ├── graphs.<workflow>(...)       LangGraph invocation
  └── persist artefacts            relational rows mirroring the graph output
  ▼
Validated Pydantic response + meta
```

Why commit before invoking a graph:

- On SQLite, the local memory store and the ORM share one file; one writer at a
  time. Committing the session row before the graph starts prevents
  `database is locked` under normal request latency.
- On PostgreSQL the commit keeps transactions short and avoids holding a
  connection open across model calls.

Per-request cloud consent uses `contextvars.ContextVar`, so concurrent requests
cannot leak consent to each other. Fallback and routing consult the same flag.

---

## 3. Failure model

| Failure | Behaviour |
| --- | --- |
| Invalid model JSON | Bounded repair retries, then a domain `LLMOutputError` |
| Provider unavailable | Fallback to the other provider when allowed; otherwise `ModelUnavailableError` |
| One GitHub repository fails | Warning added; the portfolio proceeds with the rest |
| All repositories fail | `ValidationFailure` / `PortfolioEvaluation` error |
| Missing upstream artefact | `ArtifactNotFoundError` with an actionable hint |
| Session owned by another user | `401` for missing auth, `403`/`404` for cross-user access |
| Unknown route payload | `422` validation envelope |

The report graph is read-only. It emits `status="missing"` sections with a reason
for any stage the candidate did not run, rather than inventing content.

---

## 4. Composition root

`Container` constructs and owns:

- `Database` (async engine + session factory)
- `MemoryStore` (SQLite episodic store with a mirror sink)
- `CheckpointManager` (Postgres → SQLite → in-memory)
- `LLMClient` / `LLMRouter` (Ollama + optional Adaption)
- tool registry and router
- agent registry
- `WorkflowContext` and `GraphRuntime`

Startup order:

1. Ensure directories exist.
2. `create_all` only for SQLite.
3. Connect the memory store.
4. Start the checkpointer (`AsyncPostgresSaver.setup()` for Postgres).
5. Build tools, agents, workflow and graphs.

Shutdown reverses this, closing tools, the model client, the checkpointer, the
memory store and the database engine.

`/health` (legacy) and `/api/v1/health` report component status. Component names
in the legacy response are exactly `database`, `checkpointer`, `model`.

---

## 5. Configuration

All settings are typed in `app/config.py` and overridable with
`CARREERTWIN_*` environment variables or `.env`. Notable validation:

- `log_level` must be a known level.
- `database_path` and `checkpoint_path` are resolved under `data_dir` when
  relative.
- `database_url` defaults to `sqlite+aiosqlite:///<database_path>`.
- `checkpoint_dsn` strips the SQLAlchemy driver suffix for psycopg.
- `adaption_configured` is true when explicitly enabled or an API key exists.

---

## 6. Deployment

Development:

- SQLite file under `./data`, no external services.
- Model pulled into a local Ollama installation.

Production (Docker Compose):

- `postgres` (healthchecked) + `ollama` + `api`.
- `api` receives `postgresql+asyncpg://...`, so the entrypoint runs
  `alembic upgrade head` and the checkpointer selects `AsyncPostgresSaver`.
- Named volumes hold Postgres data, Ollama models and local API state.
- The image runs as a non-root user and exposes a `HEALTHCHECK` on `/health`.

Scaling notes:

- The HTTP layer is stateless; interview state lives in the checkpointer, so
  multiple API replicas can share PostgreSQL.
- Run migrations once per release. The entrypoint's idempotent
  `alembic upgrade head` is safe but redundant when several replicas boot
  together.

---

## 7. Testing architecture

- `tests/conftest.py` provides a schema-keyed `FakeLLM`, a mocked GitHub
  transport and an ASGI client. `ASGITransport` does not run lifespan, so the
  fixture starts and stops the container explicitly.
- Unit tests cover security primitives, provider routing/consent/redaction,
  document parsing and repositories.
- Integration tests run a real SQLite async engine.
- API/security tests cover the full versioned workflow, auth, uploads and
  cross-user isolation.
- Setting `CARREERTWIN_TEST_DATABASE_URL` swaps the API suite onto PostgreSQL
  and the Postgres checkpointer while resetting the schema per test.
