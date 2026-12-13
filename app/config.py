"""Centralised, environment-aware application configuration.

Every knob is overridable through ``CARREERTWIN_*`` environment variables or a
local ``.env`` file.  The settings object is immutable and cached so that a
single instance is shared across the process.
"""

from __future__ import annotations

import functools
import json
from enum import StrEnum
from pathlib import Path
from typing import Annotated
from urllib.parse import urlsplit

from pydantic import Field, field_validator, model_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict


class Environment(StrEnum):
    """Deployment environments with different fail-fast semantics."""

    DEVELOPMENT = "development"
    TESTING = "testing"
    PRODUCTION = "production"


_INSECURE_JWT_SECRETS = {
    "change-me-in-production",
    "dev-only-secret-change-me-before-deploying",
}


class Settings(BaseSettings):
    """Strongly typed application settings."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        env_prefix="CARREERTWIN_",
        env_nested_delimiter="__",
        case_sensitive=False,
        extra="ignore",
    )

    # -- Application --------------------------------------------------------
    app_name: str = "CareerTwin AI"
    app_version: str = "1.0.0"
    environment: Environment = Environment.DEVELOPMENT
    debug: bool = False
    host: str = "0.0.0.0"
    port: int = Field(default=8000, ge=1, le=65535)
    log_level: str = "INFO"
    request_id_header: str = "X-Request-ID"

    # -- Model provider -----------------------------------------------------
    ollama_base_url: str = "http://localhost:11434"
    ollama_model: str = "qwen3.5:9b"
    ollama_fallback_models: Annotated[list[str], NoDecode] = Field(
        default_factory=lambda: ["llama3.1:8b", "gemma4:e4b", "qwen3.5:9b"]
    )
    ollama_timeout_seconds: float = Field(default=240.0, gt=0)
    ollama_num_ctx: int = Field(default=16_384, ge=2048)
    ollama_num_predict: int = Field(default=4096, ge=256)
    ollama_keep_alive: str = "30m"
    ollama_max_concurrency: int = Field(default=4, ge=1, le=32)
    llm_temperature: float = Field(default=0.2, ge=0.0, le=2.0)
    llm_max_retries: int = Field(default=2, ge=0, le=5)

    # -- Persistence --------------------------------------------------------
    # The durable relational store. ``database_url`` accepts any SQLAlchemy
    # async URL; when omitted it is derived from ``database_path`` and uses
    # SQLite so a developer can run the API without external services. Set it
    # to ``postgresql+asyncpg://...`` in production (see .env.example).
    data_dir: Path = Path("./data")
    database_path: Path = Path("./data/careertwin.db")
    database_url: str | None = None
    database_echo: bool = False
    checkpoint_path: Path = Path("./data/checkpoints.db")
    session_ttl_hours: int = Field(default=720, ge=1)

    # -- Authentication -----------------------------------------------------
    jwt_secret_key: str = "change-me-in-production"
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = Field(default=120, ge=5, le=60 * 24 * 7)
    password_min_length: int = Field(default=8, ge=6, le=128)

    # -- Cloud provider (Adaption) -----------------------------------------
    # Enabled automatically when an API key is present unless explicitly set.
    adaption_api_key: str | None = None
    adaption_base_url: str | None = None  # None => SDK default
    adaption_model: str = "qwen3.5-397b"
    adaption_enabled: bool | None = None
    adaption_timeout_seconds: float = Field(default=120.0, gt=0)
    adaption_max_retries: int = Field(default=2, ge=0, le=5)
    adaption_max_concurrency: int = Field(default=4, ge=1, le=32)

    # -- Routing & privacy --------------------------------------------------
    # Cloud processing of personal data is opt-in per request. This default
    # applies when a request does not specify consent explicitly.
    cloud_consent_default: bool = False
    cloud_redaction_enabled: bool = True
    # Task kinds that prefer the cloud provider. Anything unlisted stays local.
    routing_cloud_tasks: str = (
        "ats_deep,future_skills,company_research,interview_evaluation,"
        "system_design_evaluation,adversarial_evaluation,roadmap,report"
    )

    # -- GitHub -------------------------------------------------------------
    github_token: str | None = None
    github_api_url: str = "https://api.github.com"
    github_timeout_seconds: float = Field(default=25.0, gt=0)

    # -- API behaviour ------------------------------------------------------
    cors_origins: str = "*"
    max_upload_mb: int = Field(default=8, ge=1, le=50)
    max_interview_questions: int = Field(default=10, ge=3, le=30)
    default_interview_questions: int = Field(default=8, ge=3, le=30)
    agent_timeout_seconds: float = Field(default=300.0, gt=0)

    # -- Derived / helpers --------------------------------------------------
    @field_validator("ollama_fallback_models", mode="before")
    @classmethod
    def _parse_fallback_models(cls, value: object) -> object:
        """Accept JSON lists or comma-separated strings from env/.env."""
        if value is None or isinstance(value, list):
            return value
        if isinstance(value, str):
            text = value.strip()
            if not text:
                return []
            if text.startswith("["):
                try:
                    return json.loads(text)
                except json.JSONDecodeError as exc:
                    raise ValueError("ollama_fallback_models must be a JSON list or comma-separated string") from exc
            return [item.strip() for item in text.split(",") if item.strip()]
        return value

    @field_validator("log_level")
    @classmethod
    def _validate_log_level(cls, value: str) -> str:
        normalised = value.upper()
        allowed = {"DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"}
        if normalised not in allowed:
            raise ValueError(f"log_level must be one of {sorted(allowed)}")
        return normalised

    @model_validator(mode="after")
    def _resolve_paths(self) -> Settings:
        self.data_dir = self.data_dir.expanduser()
        if not self.database_path.is_absolute():
            self.database_path = self.data_dir / self.database_path.name
        if not self.checkpoint_path.is_absolute():
            self.checkpoint_path = self.data_dir / self.checkpoint_path.name
        if not self.database_url:
            self.database_url = f"sqlite+aiosqlite:///{self.database_path.as_posix()}"
        if self.is_production:
            if self.jwt_secret_key.strip() in _INSECURE_JWT_SECRETS or len(self.jwt_secret_key.strip()) < 32:
                raise ValueError("production requires a unique JWT secret of at least 32 characters")
            if (
                self.database_url
                and self.database_url.startswith("postgresql")
                and urlsplit(self.database_url).password == "careertwin"
            ):
                raise ValueError("production cannot use the development PostgreSQL password")
        return self

    @field_validator("adaption_enabled", mode="before")
    @classmethod
    def _parse_optional_adaption_enabled(cls, value: object) -> object:
        """Treat a blank optional .env value as unset."""
        return None if isinstance(value, str) and not value.strip() else value

    @property
    def is_production(self) -> bool:
        return self.environment is Environment.PRODUCTION

    @property
    def is_postgres(self) -> bool:
        return bool(self.database_url and self.database_url.startswith("postgresql"))

    @property
    def adaption_configured(self) -> bool:
        """Whether cloud inference is switched on (explicitly or by API key)."""
        if self.adaption_enabled is not None:
            return self.adaption_enabled
        return bool(self.adaption_api_key)

    @property
    def cloud_routing_tasks(self) -> set[str]:
        return {task.strip() for task in self.routing_cloud_tasks.split(",") if task.strip()}

    @property
    def checkpoint_dsn(self) -> str | None:
        """A psycopg-compatible DSN for LangGraph's Postgres saver.

        ``database_url`` targets SQLAlchemy's asyncpg driver, so the driver
        suffix is stripped before handing it to psycopg.
        """
        if not self.is_postgres or not self.database_url:
            return None
        return self.database_url.replace("postgresql+asyncpg://", "postgresql://").replace(
            "postgresql+psycopg://", "postgresql://"
        )

    @property
    def is_testing(self) -> bool:
        return self.environment is Environment.TESTING

    @property
    def max_upload_bytes(self) -> int:
        return self.max_upload_mb * 1024 * 1024

    @property
    def allowed_origins(self) -> list[str]:
        origins = [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]
        return origins or ["*"]

    def ensure_directories(self) -> None:
        """Create the directories needed by SQLite stores and uploads."""
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.database_path.parent.mkdir(parents=True, exist_ok=True)
        self.checkpoint_path.parent.mkdir(parents=True, exist_ok=True)


@functools.lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return the process-wide settings singleton."""
    settings = Settings()
    settings.ensure_directories()
    return settings


def reset_settings_cache() -> None:
    """Clear the settings cache (used by tests and reload tooling)."""
    get_settings.cache_clear()


__all__ = ["Environment", "Settings", "get_settings", "reset_settings_cache"]
