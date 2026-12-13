"""Async database engine and session management.

The same code paths run against PostgreSQL (production) and SQLite (tests and
local development). Alembic owns schema changes in production; ``create_all`` is
provided for tests and first-run development convenience only.
"""

from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, async_sessionmaker, create_async_engine

from app.db import entities  # noqa: F401  (ensures all tables are registered)
from app.db.base import Base
from app.logging import get_logger

logger = get_logger(__name__)


class Database:
    """Owns the engine and session factory for one process."""

    def __init__(self, url: str, *, echo: bool = False) -> None:
        self.url = url
        kwargs: dict = {"echo": echo, "future": True, "pool_pre_ping": True}
        if url.startswith("sqlite"):
            kwargs["connect_args"] = {"check_same_thread": False, "timeout": 30}
        self.engine: AsyncEngine = create_async_engine(url, **kwargs)
        if url.startswith("sqlite"):
            self._configure_sqlite()
        self.sessionmaker = async_sessionmaker(self.engine, expire_on_commit=False, class_=AsyncSession)

    def _configure_sqlite(self) -> None:
        from sqlalchemy import event

        @event.listens_for(self.engine.sync_engine, "connect")
        def _set_pragma(dbapi_connection: object, _record: object) -> None:  # pragma: no cover - driver hook
            cursor = dbapi_connection.cursor()  # type: ignore[attr-defined]
            cursor.execute("PRAGMA foreign_keys=ON")
            # WAL lets the ORM and the legacy memory store read/write the same
            # SQLite file concurrently; the busy timeout absorbs brief writers.
            cursor.execute("PRAGMA journal_mode=WAL")
            cursor.execute("PRAGMA synchronous=NORMAL")
            cursor.execute("PRAGMA busy_timeout=30000")
            cursor.close()

    @property
    def is_postgres(self) -> bool:
        return self.url.startswith("postgresql")

    @asynccontextmanager
    async def session(self) -> AsyncIterator[AsyncSession]:
        async with self.sessionmaker() as session:
            try:
                yield session
                await session.commit()
            except Exception:
                await session.rollback()
                raise

    async def create_all(self) -> None:
        async with self.engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)

    async def drop_all(self) -> None:
        async with self.engine.begin() as conn:
            await conn.run_sync(Base.metadata.drop_all)

    async def health(self) -> tuple[bool, str | None]:
        try:
            async with self.engine.connect() as conn:
                await conn.execute(text("SELECT 1"))
            return True, None
        except Exception as exc:  # pragma: no cover - depends on the environment
            logger.warning("database_health_failed", extra={"error": type(exc).__name__})
            return False, type(exc).__name__

    async def dispose(self) -> None:
        await self.engine.dispose()


__all__ = ["Base", "Database"]
