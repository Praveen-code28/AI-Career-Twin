# Database design

CareerTwin AI uses SQLAlchemy 2.x async with a single schema that runs on
**PostgreSQL** (production) and **SQLite** (development and tests).

- PostgreSQL driver: `asyncpg` (`postgresql+asyncpg://...`).
- SQLite driver: `aiosqlite` (`sqlite+aiosqlite:///...`).
- Alembic owns schema changes in production. `create_all` is used only for
  SQLite development and tests.
- The initial revision (`migrations/versions/638d111d61d1_initial_schema.py`)
  creates 20 application tables.

---

## Entity groups

### Identity

| Table | Purpose | Key columns |
| --- | --- | --- |
| `users` | Accounts | `id` (UUID string, PK), `email` (unique, lower-cased), `hashed_password`, `full_name`, `is_active` |
| `user_profiles` | Career profile, one per user | `id`, `user_id` (unique, FK → `users`, cascade), `headline`, `location`, `target_role`, `years_experience`, `preferences` (JSON), `default_session_id` |

All timestamps are timezone-aware `created_at` / `updated_at` columns from a
shared mixin.

### Sessions

| Table | Purpose | Key columns |
| --- | --- | --- |
| `career_sessions` | One career workflow container | `id`, `user_id` (FK cascade), `session_id`, `title`; unique `(user_id, session_id)` |

`career_sessions` is the ownership boundary. Every artefact carries
`user_id` + `session_id`, and deletion is scoped to both.

### Resume and ATS

| Table | Purpose | Key columns |
| --- | --- | --- |
| `resumes` | Raw and parsed resume documents | `user_id`, `session_id`, `resume_id`, `filename`, `content_type`, `size_bytes`, `raw_text`, `parsed` (JSON) |
| `resume_analyses` | Resume intelligence output | `user_id`, `session_id`, `resume_id`, `payload` (JSON), `ats_score` |
| `ats_analyses` | Job-description ATS reports | `user_id`, `session_id`, `resume_id`, `job_description`, `overall_score`, `payload` (JSON) |

`payload` stores the validated Pydantic artefact (`model_dump(mode="json")`), so
the relational query surface stays small while the full contract is preserved.

### Career

| Table | Purpose | Key columns |
| --- | --- | --- |
| `career_twins` | Career twin per session and target role | `user_id`, `session_id`, `target_role`, `payload` (JSON) |
| `skills` | Normalised skill inventory | `user_id`, `name`, `category`, `level`, `years`, `verified`, `evidence` (JSON) |
| `skill_gaps` | Per-session gaps | `user_id`, `session_id`, `skill`, `priority`, `payload` (JSON) |
| `career_roadmaps` | Roadmap header | `user_id`, `session_id`, `target_role`, `horizon_weeks`, `payload` (JSON) |
| `roadmap_milestones` | Ordered milestones | `roadmap_id` (FK cascade), `ordinal`, `title`, `payload` (JSON) |

`career_twins` upserts in place on `(user_id, session_id, target_role)`.
`skill_gaps` and `roadmap_milestones` are replaced atomically on regeneration.

### Research and portfolio

| Table | Purpose | Key columns |
| --- | --- | --- |
| `company_research` | Company analysis | `user_id`, `session_id`, `company`, `role`, `payload` (JSON), `sources` (JSON) |
| `project_audits` | Per-repository audit | `user_id`, `session_id`, `repository`, `payload` (JSON) |

### Interviews

| Table | Purpose | Key columns |
| --- | --- | --- |
| `interview_sessions` | Interview header | `user_id`, `session_id`, `interview_id` (unique), `role`, `interview_type`, `status`, `payload` (JSON) |
| `interview_questions` | Asked questions | `interview_session_id` (FK cascade), `ordinal`, `question`, `interview_type`, `payload` (JSON) |
| `interview_answers` | Candidate answers | `interview_session_id` (FK cascade), `question_id`, `answer` |
| `interview_evaluations` | Per-answer evaluation | `interview_session_id` (FK cascade), `interview_answer_id`, `score`, `payload` (JSON) |

LangGraph checkpoints are the source of truth for conversation state; these
tables are the relational read model used by history, transcripts and reports.

### Output and operations

| Table | Purpose | Key columns |
| --- | --- | --- |
| `career_reports` | Final report | `user_id`, `session_id`, `payload` (JSON) |
| `user_memory` | Long-term, user-scoped episodic memory | `user_id`, `session_id` (nullable), `kind`, `agent`, `content`, `importance`, `metadata` (JSON) |
| `agent_executions` | Optional execution telemetry | `user_id`, `session_id`, `agent_name`, `provider`, `model`, `status`, `latency_ms`, `error` |

`user_memory.metadata` is a JSON column; the Python attribute is `metadata`.

---

## Indexes and constraints

- `users.email` is unique and indexed.
- `user_profiles.user_id` is unique.
- `career_sessions` has a unique `(user_id, session_id)` index plus individual
  `user_id` and `session_id` indexes.
- `interview_sessions.interview_id` is unique; `session_id` and `user_id` are
  indexed.
- Every artefact table indexes `user_id` and `session_id` (where applicable).
- Child tables (`interview_*`, `roadmap_milestones`) index their parent FK.
- All user-owned FKs use `ON DELETE CASCADE`; child FKs cascade from their
  parent interview or roadmap.

SQLite enables:

```sql
PRAGMA foreign_keys=ON;
PRAGMA journal_mode=WAL;
PRAGMA synchronous=NORMAL;
PRAGMA busy_timeout=30000;
```

WAL and the busy timeout let the ORM and the local episodic memory store share
one SQLite file without spurious `database is locked` errors.

---

## Repositories

`RepositoryBundle` (`app/db/repositories.py`) groups twelve repositories over
one `AsyncSession`:

| Repository | Responsibility |
| --- | --- |
| `users` | Lookup by id/email, create, delete |
| `profiles` | Get/upsert profile |
| `sessions` | Idempotent ensure, list per user, cascade purge |
| `resumes` | Add and fetch resume documents |
| `analyses` | Resume and ATS analyses |
| `twins` | Upsert twin, replace skill gaps |
| `research` | Company research and project audits |
| `interviews` | Session header, questions, answers, evaluations, scorecards |
| `roadmaps` | Header + milestone replacement, latest per session |
| `reports` | Latest report per session |
| `memory` | Add/list/count user-scoped memories |
| `executions` | Append execution telemetry |

Routes commit the ORM transaction **before** invoking a graph, so a long model
call never holds a write lock (important on SQLite, good hygiene on Postgres).

---

## Deletion semantics

- `DELETE /api/v1/sessions/{session_id}` verifies ownership, then calls
  `GraphRuntime.delete_session` to remove SQLite memory artefacts and checkpoint
  threads, then purges the relational rows for `(user_id, session_id)`.
- `DELETE /api/v1/me` iterates the user's sessions, purges each graph session,
  then deletes the user. Cascade FKs remove every dependent row.
- `SessionRepository.purge` deletes child interview/roadmap rows explicitly
  before the parent rows, and returns the number of deleted rows.

---

## Migrations

```bash
# apply to the configured database
alembic upgrade head

# generate a revision after model changes
alembic revision --autogenerate -m "add table"

# revert the last revision
alembic downgrade -1
```

`migrations/env.py`:

- reads `CARREERTWIN_DATABASE_URL`, then `alembic.ini`, then settings;
- converts `postgresql+asyncpg://` to `postgresql+psycopg://` for the sync
  migration engine;
- converts `sqlite+aiosqlite://` to `sqlite://`;
- enables batch mode for SQLite so future ALTERs work.

Verified: `upgrade head` and `downgrade base` round-trip on SQLite, and
`upgrade head` applies cleanly to PostgreSQL 16.
