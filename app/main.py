"""FastAPI application factory.

The app is intentionally thin: it owns the lifecycle of the dependency
container, installs cross-cutting middleware and mounts the routers. All
business logic lives in :mod:`app.graph` and :mod:`app.agents`.
"""

from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

import httpx
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.errors import register_exception_handlers
from app.api.middleware import RequestContextMiddleware
from app.api.routers import ROUTERS
from app.api.v1 import api_v1
from app.config import Settings, get_settings
from app.container import Container
from app.logging import configure_logging, get_logger

logger = get_logger(__name__)

_OPENAPI_TAGS = [
    {"name": "system", "description": "Health, capability discovery and diagnostics."},
    {"name": "resume", "description": "Resume parsing, skill extraction and ATS scoring."},
    {"name": "career", "description": "Career twin simulation against a target role."},
    {"name": "company", "description": "Company intelligence and interview preparation."},
    {"name": "portfolio", "description": "GitHub project audits and portfolio scoring."},
    {"name": "interview", "description": "Resumable multi-round mock interviews."},
    {"name": "roadmap", "description": "Time-boxed learning roadmaps."},
    {"name": "report", "description": "Aggregated readiness reporting."},
    {"name": "session", "description": "Session inspection, deletion and transcripts."},
]


def create_app(
    settings: Settings | None = None,
    *,
    llm: object | None = None,
    github_client: httpx.AsyncClient | None = None,
) -> FastAPI:
    """Build the ASGI application.

    ``llm`` and ``github_client`` exist so integration tests can inject fakes;
    production callers should omit them and let the container construct real
    clients from settings.
    """
    settings = settings or get_settings()
    configure_logging(settings.log_level, json_output=not settings.debug)

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        container = Container(settings, llm=llm, github_client=github_client)  # type: ignore[arg-type]
        app.state.container = container
        await container.start()
        logger.info(
            "application_started",
            extra={
                "environment": settings.environment.value,
                "version": settings.app_version,
                "model": settings.ollama_model,
            },
        )
        try:
            yield
        finally:
            await container.close()
            logger.info("application_stopped")

    app = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        description=(
            "Multi-agent career simulation: resume intelligence, career twins, "
            "company strategy, portfolio audits, adaptive interviews and "
            "evidence-based readiness reporting."
        ),
        openapi_tags=_OPENAPI_TAGS,
        lifespan=lifespan,
        docs_url="/docs",
        redoc_url="/redoc",
        openapi_url="/openapi.json",
    )

    app.state.settings = settings
    app.state.container = None

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.allowed_origins,
        allow_credentials=False,
        allow_methods=["*"],
        allow_headers=["*"],
        expose_headers=[settings.request_id_header, "X-Process-Time-Ms"],
    )
    app.add_middleware(RequestContextMiddleware, settings=settings)

    register_exception_handlers(app)
    for router in ROUTERS:
        app.include_router(router)
    app.include_router(api_v1)

    return app


app = create_app()


__all__ = ["app", "create_app"]
