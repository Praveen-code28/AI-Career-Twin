"""Versioned API (``/api/v1``) aggregation."""

from fastapi import APIRouter

from app.api.v1.routes import auth, career, interviews, planning, profile, research, resume, system

api_v1 = APIRouter(prefix="/api/v1")
for module in (system, auth, profile, resume, career, research, interviews, planning):
    api_v1.include_router(module.router)

__all__ = ["api_v1"]
