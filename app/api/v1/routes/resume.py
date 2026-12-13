"""Resume upload, parsing and ATS analysis."""

from __future__ import annotations

import base64

from fastapi import APIRouter, File, Form, UploadFile, status

from app.agents.ats_agent import ATSAgent
from app.api.responses import response_meta
from app.api.v1.deps import (
    ContainerDep,
    CurrentUser,
    GraphsDep,
    RequestIdDep,
    SettingsDep,
    apply_cloud_consent,
    resolve_session,
)
from app.constants import AgentName
from app.db.session import RepositoriesDep
from app.exceptions import ConfigurationError, ValidationFailure
from app.models.resume import ResumeAnalysis
from app.schemas.v1 import (
    AnalyzeResumeRequest,
    AnalyzeResumeResponse,
    UploadResumeMeta,
    UploadResumeResponse,
)
from app.services.document_service import DocumentService

router = APIRouter(tags=["resume"])


@router.post(
    "/upload_resume",
    response_model=UploadResumeResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Upload and process a resume (PDF, DOCX, TXT or Markdown).",
)
async def upload_resume(
    user: CurrentUser,
    repos: RepositoriesDep,
    graphs: GraphsDep,
    request_id: RequestIdDep,
    settings: SettingsDep,
    file: UploadFile = File(...),
    target_role: str | None = Form(default=None),
    session_id: str | None = Form(default=None),
    allow_cloud: bool | None = Form(default=None),
) -> UploadResumeResponse:
    content = await file.read()
    service = DocumentService(settings.max_upload_bytes)
    content_type = service.validate(filename=file.filename, content_type=file.content_type, size=len(content))

    apply_cloud_consent(allow_cloud, settings)
    session = await resolve_session(repos, user, session_id)
    # Release the ORM write lock before the graph writes to the memory store.
    await repos.session.commit()

    state = await graphs.analyze_resume(
        session_id=session,
        content_base64=base64.b64encode(content).decode("ascii"),
        filename=file.filename,
        content_type=content_type,
        target_role=(target_role or None),
    )
    if not state.get("analysis"):
        raise ValidationFailure("The resume could not be analysed.", details={"filename": file.filename})
    analysis = ResumeAnalysis.model_validate(state["analysis"])
    parsed = state.get("parsed") or {}

    await repos.resumes.add(
        user_id=user.id,
        session_id=session,
        resume_id=analysis.resume.resume_id,
        filename=file.filename,
        content_type=content_type,
        size_bytes=len(content),
        raw_text=str(parsed.get("text") or ""),
        parsed=parsed,
    )
    await repos.analyses.save_resume_analysis(
        user_id=user.id,
        session_id=session,
        resume_id=analysis.resume.resume_id,
        payload=analysis.model_dump(mode="json"),
        ats_score=analysis.ats.overall,
    )

    return UploadResumeResponse(
        session_id=session,
        resume_id=analysis.resume.resume_id,
        analysis=analysis,
        upload=UploadResumeMeta(filename=file.filename, content_type=content_type, size_bytes=len(content)),
        meta=response_meta(
            request_id=request_id,
            session_id=session,
            model=state.get("model"),
            warnings=list(state.get("warnings") or []),
        ),
    )


@router.post(
    "/analyze_resume",
    response_model=AnalyzeResumeResponse,
    summary="Score a resume against a job description with the ATS agent.",
)
async def analyze_resume(
    payload: AnalyzeResumeRequest,
    user: CurrentUser,
    repos: RepositoriesDep,
    container: ContainerDep,
    request_id: RequestIdDep,
    settings: SettingsDep,
) -> AnalyzeResumeResponse:
    apply_cloud_consent(payload.allow_cloud, settings)
    session = await resolve_session(repos, user, payload.session_id)
    await repos.session.commit()

    text = (payload.text or "").strip()
    resume_id = payload.resume_id
    if not text:
        stored = await repos.resumes.latest(user.id, session)
        if stored is None:
            raise ValidationFailure(
                "Supply resume text, or upload a resume first.",
                details={"session_id": session},
            )
        text = stored.raw_text
        resume_id = resume_id or stored.resume_id
    if not text:
        raise ValidationFailure("The stored resume has no extractable text.")

    agent = container.agents.get(AgentName.ATS.value) if container.agents else None
    if not isinstance(agent, ATSAgent):
        raise ConfigurationError("The ATS agent is not registered.")
    report = await agent.evaluate(
        text=text,
        session_id=session,
        job_description=payload.job_description,
        target_role=payload.target_role,
    )

    await repos.analyses.save_ats(
        user_id=user.id,
        session_id=session,
        resume_id=resume_id,
        job_description=payload.job_description or "",
        overall_score=report.overall,
        payload=report.model_dump(mode="json"),
    )

    return AnalyzeResumeResponse(
        session_id=session,
        resume_id=resume_id,
        report=report.model_dump(mode="json"),
        meta=response_meta(
            request_id=request_id,
            session_id=session,
            model=report.model,
            warnings=report.warnings,
        ),
    )


__all__ = ["router"]
