"""Resume upload and analysis route."""

from __future__ import annotations

import base64
import time
from typing import Annotated

from fastapi import APIRouter, Depends, File, Form, UploadFile

from app.api.dependencies import (
    get_container,
    get_graphs,
    get_request_id,
    resolve_session_id,
)
from app.api.responses import response_meta
from app.container import Container
from app.exceptions import DocumentTooLargeError, ValidationFailure
from app.graph.runtime import GraphRuntime
from app.models.requests import UploadResumeResponse
from app.models.resume import ResumeAnalysis

router = APIRouter(tags=["resume"])


@router.post(
    "/upload_resume",
    response_model=UploadResumeResponse,
    summary="Parse a resume, extract the profile and compute an ATS score",
)
async def upload_resume(
    container: Annotated[Container, Depends(get_container)],
    graphs: Annotated[GraphRuntime, Depends(get_graphs)],
    request_id: Annotated[str, Depends(get_request_id)],
    file: Annotated[UploadFile | None, File(description="PDF, DOCX, MD or TXT resume.")] = None,
    text: Annotated[str | None, Form(description="Raw resume text (alternative to a file).")] = None,
    session_id: Annotated[str | None, Form()] = None,
    target_role: Annotated[str | None, Form()] = None,
) -> UploadResumeResponse:
    if file is None and not (text or "").strip():
        raise ValidationFailure("Provide a resume file or resume text.")

    resolved_session = resolve_session_id(session_id)
    content_base64: str | None = None
    filename: str | None = None
    content_type: str | None = None

    if file is not None:
        limit = container.settings.max_upload_bytes
        raw = await file.read(limit + 1)
        if len(raw) > limit:
            raise DocumentTooLargeError(
                f"The uploaded file exceeds the {container.settings.max_upload_mb} MB limit.",
                details={"filename": file.filename, "limit_mb": container.settings.max_upload_mb},
            )
        if not raw:
            raise ValidationFailure("The uploaded file is empty.")
        content_base64 = base64.b64encode(raw).decode("ascii")
        filename = file.filename
        content_type = file.content_type

    started = time.perf_counter()
    state = await graphs.analyze_resume(
        session_id=resolved_session,
        text=None if content_base64 else text,
        content_base64=content_base64,
        filename=filename,
        content_type=content_type,
        target_role=(target_role or "").strip() or None,
    )
    analysis_payload = state.get("analysis")
    if not analysis_payload:
        raise ValidationFailure("The resume could not be analysed.")
    analysis = ResumeAnalysis.model_validate(analysis_payload)

    return UploadResumeResponse(
        session_id=resolved_session,
        resume_id=analysis.resume.resume_id,
        analysis=analysis,
        meta=response_meta(
            request_id=request_id,
            session_id=resolved_session,
            started=started,
            model=state.get("model"),
            warnings=state.get("warnings"),
        ),
    )


__all__ = ["router"]
