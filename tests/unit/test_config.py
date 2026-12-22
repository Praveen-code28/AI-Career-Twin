from __future__ import annotations

import pytest
from app.config import Environment, Settings
from pydantic import ValidationError


@pytest.mark.parametrize(
    ("configured", "expected"),
    [
        ("llama3.1:8b,gemma4:e4b", ["llama3.1:8b", "gemma4:e4b"]),
        ('["llama3.1:8b","gemma4:e4b"]', ["llama3.1:8b", "gemma4:e4b"]),
    ],
)
def test_fallback_models_parse_from_dotenv(tmp_path, configured: str, expected: list[str]) -> None:
    env_file = tmp_path / ".env"
    env_file.write_text(
        f"CARREERTWIN_OLLAMA_FALLBACK_MODELS={configured}\nCARREERTWIN_ADAPTION_ENABLED=\n",
        encoding="utf-8",
    )

    settings = Settings(_env_file=env_file)

    assert settings.ollama_fallback_models == expected
    assert settings.adaption_enabled is None


def test_production_rejects_known_development_jwt_secret() -> None:
    with pytest.raises(ValidationError, match="production requires a unique JWT secret"):
        Settings(
            _env_file=None,
            environment=Environment.PRODUCTION,
            jwt_secret_key="dev-only-secret-change-me-before-deploying",
        )


def test_production_accepts_long_configured_jwt_secret() -> None:
    settings = Settings(
        _env_file=None,
        environment=Environment.PRODUCTION,
        jwt_secret_key="a-distinct-production-secret-with-at-least-32-chars",
    )

    assert settings.is_production


def test_production_rejects_development_postgres_password() -> None:
    with pytest.raises(ValidationError, match="production cannot use the development PostgreSQL password"):
        Settings(
            _env_file=None,
            environment=Environment.PRODUCTION,
            jwt_secret_key="a-distinct-production-secret-with-at-least-32-chars",
            database_url="postgresql+asyncpg://careertwin:careertwin@localhost:5432/careertwin",
        )
