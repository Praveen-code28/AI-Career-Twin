"""Graph runtime: the application service layer over compiled workflows.

Routes never touch ``ainvoke`` directly. This class owns graph compilation,
checkpoint thread configuration, artefact lookups and the small amount of
cross-workflow context (candidate digest, active interview resolution).
"""

from __future__ import annotations

from typing import Any

from app.agents.digest import career_twin_digest, resume_digest
from app.constants import ArtifactKind
from app.exceptions import ArtifactNotFoundError, ConflictError, SessionNotFoundError
from app.graph.career import build_career_graph
from app.graph.company import build_company_graph
from app.graph.context import WorkflowContext
from app.graph.interview import build_interview_graph
from app.graph.project import build_project_graph
from app.graph.report import build_report_graph
from app.graph.resume import build_resume_graph
from app.graph.roadmap import build_roadmap_graph
from app.memory.checkpoints import CheckpointManager
from app.models.career import CareerTwin
from app.models.interview import InterviewSession, InterviewTurn, Scorecard, SessionStatus
from app.models.resume import ResumeAnalysis
from app.services.text import truncate


class GraphRuntime:
    """Compiled workflows plus the lookups they share."""

    def __init__(self, ctx: WorkflowContext, *, checkpointer: CheckpointManager | None = None) -> None:
        self.ctx = ctx
        self._checkpointer = checkpointer
        self.resume = build_resume_graph(ctx)
        self.career = build_career_graph(ctx)
        self.company = build_company_graph(ctx)
        self.project = build_project_graph(ctx)
        self.roadmap = build_roadmap_graph(ctx)
        self.report = build_report_graph(ctx)
        saver = checkpointer.saver if checkpointer is not None else None
        self.interview = build_interview_graph(ctx, checkpointer=saver)

    # -- one-shot workflows --------------------------------------------------
    async def analyze_resume(
        self,
        *,
        session_id: str,
        text: str | None = None,
        content_base64: str | None = None,
        filename: str | None = None,
        content_type: str | None = None,
        target_role: str | None = None,
        resume_id: str | None = None,
    ) -> dict[str, Any]:
        return await self.resume.ainvoke(
            {
                "session_id": session_id,
                "text": text,
                "content_base64": content_base64,
                "filename": filename,
                "content_type": content_type,
                "target_role": target_role,
                "resume_id": resume_id,
                "warnings": [],
            }
        )

    async def create_career_twin(
        self,
        *,
        session_id: str,
        target_role: str,
        resume_id: str | None = None,
        industry: str | None = None,
        job_description: str | None = None,
        include_trends: bool = True,
    ) -> dict[str, Any]:
        return await self.career.ainvoke(
            {
                "session_id": session_id,
                "resume_id": resume_id,
                "target_role": target_role,
                "industry": industry,
                "job_description": job_description,
                "include_trends": include_trends,
                "warnings": [],
            }
        )

    async def analyze_company(
        self,
        *,
        session_id: str,
        company: str,
        role: str,
        industry: str | None = None,
        job_description: str | None = None,
    ) -> dict[str, Any]:
        return await self.company.ainvoke(
            {
                "session_id": session_id,
                "company": company,
                "role": role,
                "industry": industry,
                "job_description": job_description,
                "warnings": [],
            }
        )

    async def audit_projects(
        self,
        *,
        session_id: str,
        repositories: list[str],
        target_role: str | None = None,
    ) -> dict[str, Any]:
        return await self.project.ainvoke(
            {
                "session_id": session_id,
                "repositories": repositories,
                "target_role": target_role,
                "warnings": [],
            }
        )

    async def generate_roadmap(
        self,
        *,
        session_id: str,
        target_role: str | None,
        horizon_weeks: int,
        hours_per_week: int,
        focus_areas: list[str],
    ) -> dict[str, Any]:
        return await self.roadmap.ainvoke(
            {
                "session_id": session_id,
                "target_role": target_role,
                "horizon_weeks": horizon_weeks,
                "hours_per_week": hours_per_week,
                "focus_areas": focus_areas,
                "warnings": [],
            }
        )

    async def generate_report(self, *, session_id: str) -> dict[str, Any]:
        return await self.report.ainvoke({"session_id": session_id, "warnings": []})

    # -- interview -----------------------------------------------------------
    async def start_interview(
        self,
        *,
        session_id: str,
        interview_id: str,
        role: str,
        company: str | None,
        interview_type: str,
        mode: str,
        difficulty: str,
        rounds: list[str] | None,
        max_questions: int | None,
        adversarial_enabled: bool,
        focus_areas: list[str],
    ) -> dict[str, Any]:
        return await self.interview.ainvoke(
            {
                "session_id": session_id,
                "interview_id": interview_id,
                "action": "start",
                "role": role,
                "company": company,
                "interview_type": interview_type,
                "mode": mode,
                "difficulty": difficulty,
                "requested_rounds": rounds or [],
                "max_questions": max_questions,
                "adversarial_enabled": adversarial_enabled,
                "focus_areas": focus_areas,
                "candidate_context": await self.candidate_context(session_id),
                "warnings": [],
            },
            config=self._thread_config(interview_id),
        )

    async def answer_interview(
        self,
        *,
        interview_id: str,
        answer: str,
        end_interview: bool,
    ) -> dict[str, Any]:
        config = self._thread_config(interview_id)
        snapshot = await self.interview.aget_state(config)
        if snapshot is None or not snapshot.values:
            raise ConflictError(
                "This interview has no resumable state.",
                details={
                    "interview_id": interview_id,
                    "hint": "Start a new interview with /start_interview.",
                },
            )
        return await self.interview.ainvoke(
            {
                "interview_id": interview_id,
                "action": "answer",
                "answer": answer,
                "end_interview": end_interview,
            },
            config=config,
        )

    async def interview_state(self, interview_id: str) -> dict[str, Any] | None:
        snapshot = await self.interview.aget_state(self._thread_config(interview_id))
        return dict(snapshot.values) if snapshot is not None and snapshot.values else None

    async def find_active_interview(self, session_id: str) -> InterviewSession | None:
        records = await self.ctx.memory.list_artifacts(session_id, ArtifactKind.INTERVIEW_SESSION)
        for record in reversed(records):
            try:
                session = InterviewSession.model_validate(record.payload)
            except Exception:
                continue
            if session.status is SessionStatus.ACTIVE:
                return session
        return None

    async def interview_transcript(
        self, *, session_id: str, interview_id: str
    ) -> tuple[InterviewSession, list[InterviewTurn], Scorecard | None]:
        try:
            payload = await self.ctx.memory.get_artifact(session_id, ArtifactKind.INTERVIEW_SESSION, interview_id)
        except ArtifactNotFoundError as exc:
            raise ArtifactNotFoundError(
                "No interview exists with that id in this session.",
                details={"session_id": session_id, "interview_id": interview_id},
            ) from exc

        session = InterviewSession.model_validate(payload)
        state = await self.interview_state(interview_id)
        turns: list[InterviewTurn] = []
        if state:
            for turn in state.get("turns") or []:
                try:
                    turns.append(InterviewTurn.model_validate(turn))
                except Exception:
                    continue
        scorecard = session.scorecard
        if scorecard is None and state and state.get("scorecard"):
            try:
                scorecard = Scorecard.model_validate(state["scorecard"])
            except Exception:
                scorecard = None
        return session, turns, scorecard

    # -- session helpers -----------------------------------------------------
    async def candidate_context(self, session_id: str) -> str:
        parts: list[str] = []
        latest = await self.ctx.memory.get_latest_artifact(session_id, ArtifactKind.RESUME_ANALYSIS)
        if latest is not None:
            try:
                analysis = ResumeAnalysis.model_validate(latest[1])
                parts.append(resume_digest(analysis.resume, max_chars=1800))
            except Exception:
                pass
        latest = await self.ctx.memory.get_latest_artifact(session_id, ArtifactKind.CAREER_TWIN)
        if latest is not None:
            try:
                twin = CareerTwin.model_validate(latest[1])
                parts.append(career_twin_digest(twin, max_chars=1200))
            except Exception:
                pass
        return truncate("\n\n".join(parts), 3200)

    async def delete_session(self, session_id: str) -> bool:
        if not await self.ctx.memory.session_exists(session_id):
            raise SessionNotFoundError(details={"session_id": session_id})
        interviews = await self.ctx.memory.list_artifacts(session_id, ArtifactKind.INTERVIEW_SESSION)
        thread_ids = {record.artifact_id for record in interviews if record.artifact_id}
        deleted = await self.ctx.memory.delete_session(session_id)
        if self._checkpointer is not None:
            for thread_id in thread_ids:
                await self._checkpointer.delete_thread(thread_id)
        return deleted

    def _thread_config(self, interview_id: str) -> dict[str, Any]:
        return {"configurable": {"thread_id": interview_id}}


__all__ = ["GraphRuntime"]
