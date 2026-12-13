"""FastAPI-friendly database dependencies."""

from __future__ import annotations

from collections.abc import AsyncIterator
from typing import Annotated

from fastapi import Depends, Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.repositories import RepositoryBundle


async def get_session(request: Request) -> AsyncIterator[AsyncSession]:
    container = request.app.state.container
    if container is None or getattr(container, "database", None) is None:
        raise RuntimeError("Database is not initialised on the application container.")
    async with container.database.session() as session:
        yield session


SessionDep = Annotated[AsyncSession, Depends(get_session)]


def get_repositories(session: SessionDep) -> RepositoryBundle:
    return RepositoryBundle(session)


RepositoriesDep = Annotated[RepositoryBundle, Depends(get_repositories)]


__all__ = ["RepositoriesDep", "SessionDep", "get_repositories", "get_session"]
