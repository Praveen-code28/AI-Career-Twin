# Runtime Validation Report

**Updated:** 2026-12-22  
**Workspace:** `D:\Projects\Official_projects\AI-Career-Twin`

## Summary

| Check | Status | Exit Code | Details |
| --- | --- | ---: | --- |
| Backend Tests (`python -m pytest`) | PASS | 0 | 70 passed, 0 failed (SQLite async + mocked LLM/GitHub transports). |
| Backend Type Check (`python -m mypy app`) | PASS | 0 | 0 issues across 117 source files. |
| Backend Lint & Format (`ruff check`, `ruff format --check`) | PASS | 0 | All checks passed; 134 files formatted. |
| Frontend Build (`npm --prefix frontend run build`) | PASS | 0 | `tsc -b && vite build` succeeded with 0 errors. |
| Frontend Lint (`npm --prefix frontend run lint`) | PASS | 0 | `oxlint` exited 0 with 0 errors (57 warnings). |
| Docker Compose Hardening | UPDATED | — | `postgres` bound to internal Docker network only; `api` bound to `127.0.0.1:${API_PORT:-8000}:8000`. |

## Evidence Reports

- [Backend regression validation](./reports/backend-regression-validation.md)
- [Database migration validation](./reports/database-migration-validation.md)
- [Frontend validation](./reports/frontend-validation.md)
- [Security validation](./reports/security-validation.md)
- [Model provider validation](./reports/model-provider-validation.md)
- [Container validation](./reports/container-validation.md)
- [API inventory and performance](./reports/api-performance-validation.md)
