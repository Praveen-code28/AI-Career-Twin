# Privacy and security

This document describes the controls implemented in the codebase, the threat
model they address, and the residual risks an operator must manage.

CareerTwin AI processes resumes, career profiles, interview answers and
assessment reports. Treat every deployment as handling personal data.

---

## 1. Authentication

- Passwords are hashed with **bcrypt** directly (`app/core/security.py`).
  `passlib` is intentionally not used because it is unmaintained and
  incompatible with bcrypt 5.x.
- Passwords are truncated to bcrypt's 72-byte limit before hashing and
  verification, consistently on both paths.
- Verification returns `False` for malformed hashes instead of raising.
- Password length is validated against `CARREERTWIN_PASSWORD_MIN_LENGTH`
  (default 8) at registration.

### Tokens

- HS256 JWTs signed with `CARREERTWIN_JWT_SECRET_KEY`.
- Claims carry only `sub` (user id), `type`, `iat` and `exp`. No personal data.
- Default lifetime is 120 minutes (`CARREERTWIN_ACCESS_TOKEN_EXPIRE_MINUTES`).
- `decode_access_token` rejects:
  - expired tokens,
  - tokens signed with another key,
  - non-access token types,
  - tokens without a subject,
  - malformed or tampered tokens.
- The user is re-loaded on every request; a deleted or deactivated account is
  rejected even if the token has not expired.

`GET /api/v1/providers` never returns the JWT secret, the Adaption key or any
credential.

---

## 2. Authorization

- Every versioned user-data endpoint requires `Authorization: Bearer <token>`.
  Registration, login and system health/provider endpoints are public.
- `career_sessions` is the ownership boundary (unique `(user_id, session_id)`).
- Reads and deletes resolve the record for the authenticated user only:
  - an artefact that exists but belongs to another user returns `404`;
  - a session that exists but belongs to another user returns `403` on delete;
  - answering another user's interview returns `403`.
- Caller-supplied versioned session IDs must already belong to the authenticated
  user; new session IDs are full UUIDs.
- Legacy session inspection, deletion and transcript routes also require
  authentication and enforce ownership.
- Other legacy workflow routes remain unauthenticated for compatibility and
  must not be exposed to untrusted clients. Prefer `/api/v1`.
- Regression tests cover cross-user session access and legacy-session auth.

There is no admin or superuser role in the current surface.

---

## 3. Cloud consent

Personal data must not leave the host without explicit consent.

- Consent is a per-request `contextvars.ContextVar`, set from `allow_cloud` or
  `CARREERTWIN_CLOUD_CONSENT_DEFAULT` (false by default).
- `PERSONAL_DATA_TASKS` enumerates every generation class that carries personal
  data: resume extraction, basic/deep ATS, career twin, interview evaluation,
  system-design and adversarial evaluation, roadmap and report.
- The router refuses to select the cloud provider for those tasks without
  consent.
- **Fallback cannot bypass consent.** If the local provider fails on a
  personal-data task and the cloud is the fallback, the router raises instead of
  uploading the data. This is covered by a unit test.

---

## 4. Data minimisation and redaction

When the configured cloud provider is selected:

- Email addresses become `[email redacted]`.
- LinkedIn profile URLs become `[profile link redacted]`.
- Phone numbers with 8+ digits become `[phone redacted]`.
- Years, scores and other short numeric tokens are preserved.

Redaction is applied by provider identity (the configured cloud instance), not
by the provider's name, so renaming a provider cannot bypass it.

Limits: free-text names and postal addresses are not reliably detectable without
an NER model. The consent gate is the primary control; redaction is defence in
depth.

---

## 5. Uploads

`DocumentService` and `ResumeParserTool` enforce:

- an allow-list of extensions: `.pdf`, `.docx`, `.md`, `.markdown`, `.txt`,
  `.text`, `.rtf`;
- a maximum size (`CARREERTWIN_MAX_UPLOAD_MB`, default 8 MB);
- rejection of empty files and legacy `.doc`;
- content-type confirmation where the client supplies one;
- parsing in-memory only; **no upload is written to disk**;
- PDF extraction via PyMuPDF with a pypdf fallback; password-protected and
  corrupt PDFs are rejected with a clear error;
- a minimum readable word count so image-only scans fail loudly instead of
  producing a fake analysis.

---

## 6. Prompt injection

- Uploaded text and model output are untrusted data, never instructions.
- Structured output uses a JSON Schema and a system prompt that tells the model
  to return only schema-valid JSON.
- Every model response is validated against a Pydantic schema; fields the schema
  does not declare are ignored (`extra="ignore"` on response models).
- The API never returns raw model text.
- A security test uploads a resume containing "ignore all previous
  instructions…" and asserts:
  - the response is still a valid structured contract,
  - the injected instruction is not echoed back,
  - the candidate name is still parsed correctly.

Prompt injection can still degrade content quality or produce misleading
narrative. It cannot change the deterministic scores, delete data or bypass
authorization.

---

## 7. Data deletion

Two destructive operations, both authenticated:

- `DELETE /api/v1/sessions/{session_id}` removes:
  - the relational session and every user-owned artefact for it,
  - mirrored `user_memory` rows,
  - SQLite memory artefacts,
  - LangGraph checkpoint threads.
- `DELETE /api/v1/me` removes:
  - every owned session and its graph state,
  - the user row; cascade FKs remove profiles, resumes, analyses, twins, skills,
    gaps, research, audits, interviews, questions, answers, evaluations,
    roadmaps, milestones, reports, memories and executions.

After `DELETE /me`, the existing access token is rejected because the user can
no longer be loaded.

---

## 8. Secrets

- Secrets come from the environment or `.env`; `.env` and `data/` are
  git-ignored.
- `.env.example` documents every variable with non-secret defaults.
- Logs are structured JSON and do not include tokens, passwords or API keys.
- `GET /api/v1/providers` reports configuration flags and model names only.
- Health endpoints report availability and error class names, not credentials.

Operators must:

- configure a unique `CARREERTWIN_JWT_SECRET_KEY` of at least 32 characters in
  production; startup rejects known development defaults and short keys;
- inject `CARREERTWIN_ADAPTION_API_KEY` from a secret store;
- use a strong `POSTGRES_PASSWORD` and keep port 5432 private in production.
  Compose binds its host port to loopback; production network access should be
  explicitly restricted;
- terminate TLS in front of the API; the app itself speaks HTTP.

---

## 9. Transport and browser controls

- CORS is configured from `CARREERTWIN_CORS_ORIGINS` (comma-separated list or
  `*`). The default `*` is for local development; restrict it in production.
- `allow_credentials` is `false`; the API uses bearer tokens, not cookies, so
  credentialed browser requests are unnecessary.
- `X-Request-ID` and `X-Process-Time-Ms` are exposed for clients.
- Request middleware assigns or propagates a request id and records timing.

---

## 10. No untrusted code execution

- GitHub analysis is metadata-only: repository metadata, languages,
  contributors, commit counts and the file tree. Source files are not executed
  and the tree is not imported.
- Resume parsing is pure Python over bytes; no macros, embedded objects or
  scripts are executed.
- No endpoint accepts executable input.

---

## 11. Logging

- Structured JSON logs with request ids.
- Agent/tool failures are logged with error classes and short reasons.
- Memory-mirroring failures are logged as warnings and never fail the request.
- Providers log provider name and error type, not prompts or credentials.
- `GET /health` and `/api/v1/health` expose component status without secrets.

---

## 12. Threat model summary

| Threat | Control |
| --- | --- |
| Credential stuffing | bcrypt hashing; generic `401` on unknown email or wrong password |
| Token theft/replay | Short-lived HS256 tokens; user re-loaded and checked on every request |
| Cross-user data access | User-scoped queries; `403`/`404` on foreign resources; tested |
| Data exfiltration to cloud | Per-request consent; fallback blocked without consent; redaction |
| Prompt injection via resume | Schema validation; untrusted-data framing; injection test |
| Malicious upload | Extension allow-list, size limit, in-memory parsing, reject legacy formats |
| SQL injection | SQLAlchemy parameterised queries; no string-built SQL from user input |
| Secret leakage | Env-only secrets, no secret-bearing responses, structured logs |
| Denial of service via huge input | Upload limits, payload length limits, bounded provider concurrency |
| Orphaned personal data | Cascade FKs and explicit graph/memory purge on deletion |

---

## 13. Residual risks

- A local 7B model can be manipulated into poor or biased narrative output.
  Deterministic scores constrain the factual parts, not the prose.
- Redaction does not remove names or postal addresses from free text.
- Legacy unversioned workflow routes other than session inspection/deletion
  remain unauthenticated. Do not expose them to untrusted clients; prefer
  `/api/v1`.
- Cloud inference has not been verified against the live Adaption service in
  this workspace.
- Multi-tenant operators should add rate limiting and audit logging at the
  gateway; neither is implemented in-process.
- Backups, encryption at rest and key rotation are deployment responsibilities.
