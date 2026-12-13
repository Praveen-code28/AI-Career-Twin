"""HTTP routers, grouped so the application factory stays declarative."""

from __future__ import annotations

from app.api.routers import (
    career,
    company,
    health,
    interviews,
    projects,
    reports,
    resume,
    roadmap,
    sessions,
)

#: Registration order drives OpenAPI ordering; system routes stay first.
ROUTERS = (
    health.router,
    resume.router,
    career.router,
    company.router,
    projects.router,
    interviews.router,
    roadmap.router,
    reports.router,
    sessions.router,
)

__all__ = ["ROUTERS"]
