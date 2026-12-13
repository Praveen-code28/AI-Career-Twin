"""Domain error hierarchy mapped to RFC-friendly HTTP responses.

Every failure surfaced by the API is a :class:`CareerTwinError` subclass so the
exception handlers can emit a stable envelope:

.. code-block:: json

    {"error": {"code": "resume_not_found", "message": "...", "details": {...}}}
"""

from __future__ import annotations

from typing import Any


class CareerTwinError(Exception):
    """Base class for all recoverable application errors."""

    code: str = "internal_error"
    status_code: int = 500
    message: str = "An unexpected error occurred."

    def __init__(
        self,
        message: str | None = None,
        *,
        details: dict[str, Any] | None = None,
        code: str | None = None,
        status_code: int | None = None,
    ) -> None:
        self.message = message or self.message
        self.details = details or {}
        if code:
            self.code = code
        if status_code:
            self.status_code = status_code
        super().__init__(self.message)

    def to_dict(self) -> dict[str, Any]:
        return {
            "error": {
                "code": self.code,
                "message": self.message,
                "details": self.details,
            }
        }


class ConfigurationError(CareerTwinError):
    code = "configuration_error"
    status_code = 500
    message = "The service is misconfigured."


class ValidationFailure(CareerTwinError):
    code = "validation_error"
    status_code = 422
    message = "The request payload is invalid."


class NotFoundError(CareerTwinError):
    code = "not_found"
    status_code = 404
    message = "The requested resource was not found."


class SessionNotFoundError(NotFoundError):
    code = "session_not_found"
    message = "No session exists with that identifier."


class ArtifactNotFoundError(NotFoundError):
    code = "artifact_not_found"
    message = "The requested artifact does not exist in this session."


class ConflictError(CareerTwinError):
    code = "conflict"
    status_code = 409
    message = "The request conflicts with the current state."


class AuthenticationError(CareerTwinError):
    code = "authentication_failed"
    status_code = 401
    message = "Authentication is required or the credentials are invalid."


class AuthorizationError(CareerTwinError):
    code = "forbidden"
    status_code = 403
    message = "You are not allowed to access this resource."


class UnsupportedDocumentError(ValidationFailure):
    code = "unsupported_document"
    message = "The uploaded document type is not supported."


class DocumentTooLargeError(ValidationFailure):
    code = "document_too_large"
    message = "The uploaded document exceeds the size limit."


class ModelUnavailableError(CareerTwinError):
    code = "model_unavailable"
    status_code = 503
    message = "The language model provider is unavailable."


class LLMOutputError(CareerTwinError):
    code = "llm_output_invalid"
    status_code = 502
    message = "The language model returned output that could not be validated."


class AgentExecutionError(CareerTwinError):
    code = "agent_execution_failed"
    status_code = 502
    message = "An agent failed while processing the request."


class ToolExecutionError(CareerTwinError):
    code = "tool_execution_failed"
    status_code = 502
    message = "A tool failed while gathering data."


class ToolSkippedError(CareerTwinError):
    """Raised by tools whose preconditions are not met; never surfaced as a 5xx."""

    code = "tool_skipped"
    status_code = 200
    message = "The tool was skipped because its preconditions were not met."


class ToolTimeoutError(ToolExecutionError):
    code = "tool_timeout"
    status_code = 504
    message = "A tool exceeded its time budget."


class ExternalServiceError(ToolExecutionError):
    code = "external_service_error"
    status_code = 502
    message = "An upstream service returned an error."


class RateLimitError(ExternalServiceError):
    code = "rate_limited"
    status_code = 429
    message = "The upstream service rate limit was exceeded."


__all__ = [
    "AgentExecutionError",
    "ArtifactNotFoundError",
    "AuthenticationError",
    "AuthorizationError",
    "CareerTwinError",
    "ConfigurationError",
    "ConflictError",
    "DocumentTooLargeError",
    "ExternalServiceError",
    "LLMOutputError",
    "ModelUnavailableError",
    "NotFoundError",
    "RateLimitError",
    "SessionNotFoundError",
    "ToolExecutionError",
    "ToolSkippedError",
    "ToolTimeoutError",
    "UnsupportedDocumentError",
    "ValidationFailure",
]
