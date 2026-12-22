"""Exception handlers producing a single, stable error envelope.

.. code-block:: json

    {"error": {"code": "session_not_found", "message": "...", "details": {}}}
"""

from __future__ import annotations

from typing import Any

from fastapi import FastAPI, Request
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.config import Settings
from app.exceptions import CareerTwinError
from app.logging import get_logger

logger = get_logger(__name__)


def register_exception_handlers(app: FastAPI) -> None:
    @app.exception_handler(CareerTwinError)
    async def career_twin_error(request: Request, exc: CareerTwinError) -> JSONResponse:
        if exc.status_code >= 500:
            logger.error(
                "request_failed",
                extra={"code": exc.code, "path": request.url.path, "details": exc.details},
            )
        else:
            logger.info(
                "request_rejected",
                extra={"code": exc.code, "path": request.url.path},
            )
        return _error_response(request, exc.status_code, exc.code, exc.message, exc.details)

    @app.exception_handler(RequestValidationError)
    async def validation_error(request: Request, exc: RequestValidationError) -> JSONResponse:
        return _error_response(
            request,
            422,
            "validation_error",
            "The request payload is invalid.",
            {"errors": jsonable_encoder(exc.errors())},
        )

    @app.exception_handler(StarletteHTTPException)
    async def http_error(request: Request, exc: StarletteHTTPException) -> JSONResponse:
        code = {
            400: "bad_request",
            401: "unauthorized",
            403: "forbidden",
            404: "not_found",
            405: "method_not_allowed",
            409: "conflict",
            413: "payload_too_large",
            415: "unsupported_media_type",
            429: "rate_limited",
        }.get(exc.status_code, f"http_{exc.status_code}")
        message = exc.detail if isinstance(exc.detail, str) else "The request could not be completed."
        details: dict[str, Any] = {} if isinstance(exc.detail, str) else {"detail": jsonable_encoder(exc.detail)}
        return _error_response(request, exc.status_code, code, message, details)

    @app.exception_handler(Exception)
    async def unhandled_error(request: Request, exc: Exception) -> JSONResponse:
        logger.exception("unhandled_exception", extra={"path": request.url.path})
        settings: Settings = request.app.state.settings
        details: dict[str, Any] = {}
        if settings.debug:
            details = {"exception": type(exc).__name__, "message": str(exc)[:500]}
        return _error_response(
            request,
            500,
            "internal_error",
            "An unexpected error occurred.",
            details,
        )


def _error_response(
    request: Request,
    status_code: int,
    code: str,
    message: str,
    details: dict[str, Any] | None = None,
) -> JSONResponse:
    request_id = getattr(request.state, "request_id", None)
    details_dict: dict[str, Any] = dict(details or {})
    if request_id:
        details_dict.setdefault("request_id", request_id)
    payload: dict[str, Any] = {
        "error": {
            "code": code,
            "message": message,
            "details": details_dict,
        }
    }
    headers = {}
    if request_id:
        settings: Settings | None = getattr(request.app.state, "settings", None)
        header = settings.request_id_header if settings else "X-Request-ID"
        headers[header] = request_id
    return JSONResponse(status_code=status_code, content=payload, headers=headers)


__all__ = ["register_exception_handlers"]
