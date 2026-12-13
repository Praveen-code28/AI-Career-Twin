"""Authentication: registration, login and identity."""

from __future__ import annotations

from fastapi import APIRouter, status

from app.api.v1.deps import CurrentUser, SettingsDep
from app.config import Settings
from app.core.security import create_access_token, hash_password, verify_password
from app.db.entities import User
from app.db.session import RepositoriesDep
from app.exceptions import AuthenticationError, ConflictError
from app.schemas.v1 import LoginRequest, RegisterRequest, TokenResponse, UserOut

router = APIRouter(prefix="/auth", tags=["auth"])


def _user_out(user: User) -> UserOut:
    return UserOut(
        id=user.id,
        email=user.email,
        full_name=user.full_name,
        is_active=user.is_active,
        created_at=user.created_at,
    )


def _token_response(user: User, settings: Settings) -> TokenResponse:
    token = create_access_token(user.id, settings=settings)
    return TokenResponse(
        access_token=token,
        expires_in=settings.access_token_expire_minutes * 60,
        user=_user_out(user),
    )


@router.post("/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
async def register(payload: RegisterRequest, repos: RepositoriesDep, settings: SettingsDep) -> TokenResponse:
    if len(payload.password) < settings.password_min_length:
        raise AuthenticationError(f"Password must be at least {settings.password_min_length} characters.")
    if await repos.users.get_by_email(payload.email):
        raise ConflictError("An account with that email already exists.")
    user = await repos.users.create(
        email=payload.email,
        hashed_password=hash_password(payload.password),
        full_name=payload.full_name,
    )
    await repos.profiles.upsert(user.id)
    return _token_response(user, settings)


@router.post("/login", response_model=TokenResponse)
async def login(payload: LoginRequest, repos: RepositoriesDep, settings: SettingsDep) -> TokenResponse:
    user = await repos.users.get_by_email(payload.email)
    if user is None or not verify_password(payload.password, user.hashed_password):
        # Identical message for unknown email and wrong password.
        raise AuthenticationError("Invalid email or password.")
    if not user.is_active:
        raise AuthenticationError("This account is inactive.")
    return _token_response(user, settings)


@router.get("/me", response_model=UserOut)
async def me(user: CurrentUser) -> UserOut:
    return _user_out(user)


__all__ = ["router"]
