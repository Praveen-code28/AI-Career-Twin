"""User profile, long-term memory and data deletion."""

from __future__ import annotations

from fastapi import APIRouter, status

from app.api.v1.deps import CurrentUser, GraphsDep
from app.db.session import RepositoriesDep
from app.exceptions import SessionNotFoundError
from app.schemas.v1 import DeleteDataResponse, ProfileOut, ProfileUpdate

router = APIRouter(tags=["profile"])


@router.get("/profile", response_model=ProfileOut, summary="Get the current user's career profile.")
async def get_profile(user: CurrentUser, repos: RepositoriesDep) -> ProfileOut:
    profile = await repos.profiles.upsert(user.id)
    return ProfileOut(
        user_id=user.id,
        headline=profile.headline,
        location=profile.location,
        target_role=profile.target_role,
        years_experience=profile.years_experience,
        preferences=profile.preferences or {},
        default_session_id=profile.default_session_id,
    )


@router.patch("/profile", response_model=ProfileOut, summary="Update the current user's career profile.")
async def update_profile(payload: ProfileUpdate, user: CurrentUser, repos: RepositoriesDep) -> ProfileOut:
    fields = payload.model_dump(exclude_none=True)
    profile = await repos.profiles.upsert(user.id, **fields)
    return ProfileOut(
        user_id=user.id,
        headline=profile.headline,
        location=profile.location,
        target_role=profile.target_role,
        years_experience=profile.years_experience,
        preferences=profile.preferences or {},
        default_session_id=profile.default_session_id,
    )


@router.get("/memory", summary="List long-term memory entries for the current user.")
async def list_memory(user: CurrentUser, repos: RepositoriesDep, session_id: str | None = None, limit: int = 50):
    records = await repos.memory.list(user.id, session_id=session_id, limit=min(max(limit, 1), 200))
    return {
        "count": len(records),
        "items": [
            {
                "id": record.id,
                "kind": record.kind,
                "agent": record.agent,
                "content": record.content,
                "importance": record.importance,
                "created_at": record.created_at,
            }
            for record in records
        ],
    }


@router.delete(
    "/me",
    response_model=DeleteDataResponse,
    status_code=status.HTTP_200_OK,
    summary="Delete the account and every record owned by it.",
)
async def delete_my_data(user: CurrentUser, repos: RepositoriesDep, graphs: GraphsDep) -> DeleteDataResponse:
    for record in await repos.sessions.list_for_user(user.id):
        try:
            await graphs.delete_session(record.session_id)
        except SessionNotFoundError:
            continue
    await repos.users.delete(user.id)
    return DeleteDataResponse()


__all__ = ["router"]
