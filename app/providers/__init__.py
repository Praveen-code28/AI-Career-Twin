"""Hybrid inference providers and the routing service."""

from app.providers.adaption import AdaptionProvider
from app.providers.base import (
    CLOUD_PREFERRED_TASKS,
    PERSONAL_DATA_TASKS,
    Completion,
    LLMProvider,
    ProviderAuthError,
    ProviderError,
    ProviderHealth,
    ProviderOutputError,
    ProviderRateLimitError,
    ProviderTimeoutError,
    ProviderUnavailableError,
    TaskKind,
    Usage,
)
from app.providers.ollama import OllamaProvider
from app.providers.router import (
    LLMRouter,
    cloud_consent_allowed,
    reset_cloud_consent,
    set_cloud_consent,
)

__all__ = [
    "CLOUD_PREFERRED_TASKS",
    "PERSONAL_DATA_TASKS",
    "AdaptionProvider",
    "Completion",
    "LLMProvider",
    "LLMRouter",
    "OllamaProvider",
    "ProviderAuthError",
    "ProviderError",
    "ProviderHealth",
    "ProviderOutputError",
    "ProviderRateLimitError",
    "ProviderTimeoutError",
    "ProviderUnavailableError",
    "TaskKind",
    "Usage",
    "cloud_consent_allowed",
    "reset_cloud_consent",
    "set_cloud_consent",
]
