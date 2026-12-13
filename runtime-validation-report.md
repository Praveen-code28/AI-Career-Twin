# Runtime Validation Report

**Generated:** 2026-12-13

**Target:** `D:\Projects\Official_projects\AI-Career-Twin`

## Summary

| Step | Status | Exit code | Details |
|---|---|---:|---|
| Startup | PASS | 0 | Playwright started isolated FastAPI and Vite servers; API `/docs` and frontend readiness checks succeeded. Startup duration was not separately measured. |
| Backend integration | PASS | 0 | 70 passed on SQLite and 70 passed against disposable PostgreSQL 16; 0 failures. |
| Database migrations | PASS | 0 | Disposable SQLite `upgrade head`, `current` (`bbc0e288c34a`), and `downgrade base`. |
| Browser E2E | PASS | 0 | 4 passed, 0 failed: proxy isolation, registration, login failure/success, and profile persistence. |
| Frontend build | PASS | 0 | TypeScript build and Vite production build succeeded. |
| Lint | PASS | 0 | Ruff passed. Oxlint exited 0 with 127 warnings and no errors. |
| Container build | PASS | 0 | Image built and temporary image removed; Compose configuration validated. |

**Overall:** NEEDS_SIGNOFF — test tiers passed, but the live PostgreSQL binding has not adopted the loopback-only Compose change, and an earlier non-isolated browser attempt may have created a synthetic account in the live API.

## Environment and test tiers

```text
environment:
  docker: AVAILABLE — Docker daemon responded; disposable PostgreSQL 16 tests and image build succeeded
  node: AVAILABLE — Node.js 24.22.3
  playwright: AVAILABLE — @playwright/test 1.66.0; 4 browser tests passed
  infra-tier: PRIMARY(Docker-based) — disposable PostgreSQL 16 container with temporary storage
  browser-tier: PRIMARY(Playwright) — isolated API and Vite servers
startup: PASS — Playwright webServer started the API and frontend; readiness checks passed; startup time not separately captured
integration: PASS — exit_code: 0, passed: 70 SQLite + 70 PostgreSQL, failed: 0, skipped: 0; backend regression and isolation suites
e2e: PASS — exit_code: 0, passed: 4, failed: 0; API proxy, registration, login, profile persistence/read-back
overall: NEEDS_SIGNOFF — live-container configuration mismatch and possible synthetic live-API account require operational follow-up
```

## Evidence

- [Backend regression validation](./reports/backend-regression-validation.md)
- [Database migration validation](./reports/database-migration-validation.md)
- [Frontend validation](./reports/frontend-validation.md)
- [Security validation](./reports/security-validation.md)
- [Model provider validation](./reports/model-provider-validation.md)
- [Container validation](./reports/container-validation.md)
- [API inventory and performance](./reports/api-performance-validation.md)

## Issues and limitations

| Issue | Severity | Handling |
|---|---|---|
| Running PostgreSQL container remains bound to `0.0.0.0:5432` | High operational risk | Compose file is corrected; live services were not restarted. Apply in an approved maintenance window. |
| Early non-isolated browser run may have created a synthetic account | Unconfirmed data concern | Address was not retained; live database was not inspected or changed. |
| `llama3.1:8b` direct invocation crashed with Windows error `0xc0000409` | Runtime compatibility risk | Recorded; not retried. Application fallback to Gemma succeeded. |
