"""Async repositories.

Each repository is a thin, typed wrapper over an ``AsyncSession``. Routes call
these instead of assembling queries, which keeps the API layer declarative and
makes the persistence rules testable in isolation.
"""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any, cast

from sqlalchemy import CursorResult, delete, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import entities as db


class UserRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def get(self, user_id: str) -> db.User | None:
        return await self.session.get(db.User, user_id)

    async def get_by_email(self, email: str) -> db.User | None:
        result = await self.session.execute(select(db.User).where(func.lower(db.User.email) == email.lower()))
        return result.scalar_one_or_none()

    async def create(self, *, email: str, hashed_password: str, full_name: str | None = None) -> db.User:
        user = db.User(email=email.lower(), hashed_password=hashed_password, full_name=full_name)
        self.session.add(user)
        await self.session.flush()
        return user

    async def delete(self, user_id: str) -> bool:
        user = await self.get(user_id)
        if user is None:
            return False
        await self.session.delete(user)
        await self.session.flush()
        return True


class ProfileRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def get(self, user_id: str) -> db.UserProfile | None:
        result = await self.session.execute(select(db.UserProfile).where(db.UserProfile.user_id == user_id))
        return result.scalar_one_or_none()

    async def upsert(self, user_id: str, **fields: Any) -> db.UserProfile:
        profile = await self.get(user_id)
        if profile is None:
            profile = db.UserProfile(user_id=user_id, **fields)
            self.session.add(profile)
        else:
            for key, value in fields.items():
                setattr(profile, key, value)
        await self.session.flush()
        return profile


class SessionRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def ensure(self, *, user_id: str, session_id: str, title: str | None = None) -> db.CareerSession:
        result = await self.session.execute(
            select(db.CareerSession).where(
                db.CareerSession.user_id == user_id, db.CareerSession.session_id == session_id
            )
        )
        record = result.scalar_one_or_none()
        if record is None:
            record = db.CareerSession(user_id=user_id, session_id=session_id, title=title)
            self.session.add(record)
            await self.session.flush()
        return record

    async def get(self, user_id: str, session_id: str) -> db.CareerSession | None:
        result = await self.session.execute(
            select(db.CareerSession).where(
                db.CareerSession.user_id == user_id, db.CareerSession.session_id == session_id
            )
        )
        return result.scalar_one_or_none()

    async def list_for_user(self, user_id: str) -> list[db.CareerSession]:
        result = await self.session.execute(
            select(db.CareerSession)
            .where(db.CareerSession.user_id == user_id)
            .order_by(db.CareerSession.updated_at.desc())
        )
        return list(result.scalars().all())

    async def purge(self, user_id: str, session_id: str) -> int:
        """Delete every artefact belonging to one session for one user."""
        deleted = 0
        session_scoped: list[Any] = [
            db.Resume,
            db.ResumeAnalysis,
            db.ATSAnalysis,
            db.CareerTwin,
            db.SkillGap,
            db.CompanyResearch,
            db.ProjectAudit,
            db.InterviewSession,
            db.CareerRoadmap,
            db.CareerReport,
            db.AgentExecution,
            db.UserMemory,
        ]
        interview_ids = select(db.InterviewSession.id).where(
            db.InterviewSession.user_id == user_id, db.InterviewSession.session_id == session_id
        )
        for entity in (db.InterviewAnswer, db.InterviewEvaluation, db.InterviewQuestion):
            result = await self.session.execute(delete(entity).where(entity.interview_session_id.in_(interview_ids)))
            deleted += cast(CursorResult[Any], result).rowcount or 0
        for entity in session_scoped:
            result = await self.session.execute(
                delete(entity).where(entity.user_id == user_id, entity.session_id == session_id)
            )
            deleted += cast(CursorResult[Any], result).rowcount or 0
        result = await self.session.execute(
            delete(db.CareerSession).where(
                db.CareerSession.user_id == user_id, db.CareerSession.session_id == session_id
            )
        )
        deleted += cast(CursorResult[Any], result).rowcount or 0
        return deleted


class ResumeRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def add(self, **fields: Any) -> db.Resume:
        record = db.Resume(**fields)
        self.session.add(record)
        await self.session.flush()
        return record

    async def latest(self, user_id: str, session_id: str) -> db.Resume | None:
        result = await self.session.execute(
            select(db.Resume)
            .where(db.Resume.user_id == user_id, db.Resume.session_id == session_id)
            .order_by(db.Resume.created_at.desc())
            .limit(1)
        )
        return result.scalar_one_or_none()


class AnalysisRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def save_resume_analysis(self, **fields: Any) -> db.ResumeAnalysis:
        record = db.ResumeAnalysis(**fields)
        self.session.add(record)
        await self.session.flush()
        return record

    async def save_ats(self, **fields: Any) -> db.ATSAnalysis:
        record = db.ATSAnalysis(**fields)
        self.session.add(record)
        await self.session.flush()
        return record

    async def latest_resume_analysis(self, user_id: str, session_id: str) -> db.ResumeAnalysis | None:
        result = await self.session.execute(
            select(db.ResumeAnalysis)
            .where(db.ResumeAnalysis.user_id == user_id, db.ResumeAnalysis.session_id == session_id)
            .order_by(db.ResumeAnalysis.created_at.desc())
            .limit(1)
        )
        return result.scalar_one_or_none()


class TwinRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def upsert(self, *, user_id: str, session_id: str, target_role: str, payload: dict) -> db.CareerTwin:
        result = await self.session.execute(
            select(db.CareerTwin).where(
                db.CareerTwin.user_id == user_id,
                db.CareerTwin.session_id == session_id,
                db.CareerTwin.target_role == target_role,
            )
        )
        record = result.scalar_one_or_none()
        if record is None:
            record = db.CareerTwin(user_id=user_id, session_id=session_id, target_role=target_role, payload=payload)
            self.session.add(record)
        else:
            record.payload = payload
        await self.session.flush()
        return record

    async def latest(self, user_id: str, session_id: str) -> db.CareerTwin | None:
        result = await self.session.execute(
            select(db.CareerTwin)
            .where(db.CareerTwin.user_id == user_id, db.CareerTwin.session_id == session_id)
            .order_by(db.CareerTwin.updated_at.desc())
            .limit(1)
        )
        return result.scalar_one_or_none()

    async def replace_skills(self, user_id: str, gaps: list[dict]) -> None:
        await self.session.execute(delete(db.SkillGap).where(db.SkillGap.user_id == user_id))
        for gap in gaps:
            self.session.add(db.SkillGap(user_id=user_id, **gap))
        await self.session.flush()


class ResearchRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def add_company(self, **fields: Any) -> db.CompanyResearch:
        record = db.CompanyResearch(**fields)
        self.session.add(record)
        await self.session.flush()
        return record

    async def add_projects(self, items: list[dict]) -> list[db.ProjectAudit]:
        records = [db.ProjectAudit(**item) for item in items]
        self.session.add_all(records)
        await self.session.flush()
        return records


class InterviewRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def create_session(self, **fields: Any) -> db.InterviewSession:
        record = db.InterviewSession(**fields)
        self.session.add(record)
        await self.session.flush()
        return record

    async def get_session(self, interview_id: str) -> db.InterviewSession | None:
        result = await self.session.execute(
            select(db.InterviewSession).where(db.InterviewSession.interview_id == interview_id)
        )
        return result.scalar_one_or_none()

    async def update_session(self, interview_id: str, **fields: Any) -> db.InterviewSession | None:
        record = await self.get_session(interview_id)
        if record is None:
            return None
        for key, value in fields.items():
            setattr(record, key, value)
        await self.session.flush()
        return record

    async def list_for_user(self, user_id: str) -> list[db.InterviewSession]:
        result = await self.session.execute(
            select(db.InterviewSession)
            .where(db.InterviewSession.user_id == user_id)
            .order_by(db.InterviewSession.created_at.desc())
        )
        return list(result.scalars().all())

    async def add_question(self, **fields: Any) -> db.InterviewQuestion:
        record = db.InterviewQuestion(**fields)
        self.session.add(record)
        await self.session.flush()
        return record

    async def add_answer(self, **fields: Any) -> db.InterviewAnswer:
        record = db.InterviewAnswer(**fields)
        self.session.add(record)
        await self.session.flush()
        return record

    async def add_evaluation(self, **fields: Any) -> db.InterviewEvaluation:
        record = db.InterviewEvaluation(**fields)
        self.session.add(record)
        await self.session.flush()
        return record

    async def list_questions(self, interview_session_id: str) -> list[db.InterviewQuestion]:
        result = await self.session.execute(
            select(db.InterviewQuestion)
            .where(db.InterviewQuestion.interview_session_id == interview_session_id)
            .order_by(db.InterviewQuestion.ordinal)
        )
        return list(result.scalars().all())

    async def list_evaluations(self, interview_session_id: str) -> list[db.InterviewEvaluation]:
        result = await self.session.execute(
            select(db.InterviewEvaluation).where(db.InterviewEvaluation.interview_session_id == interview_session_id)
        )
        return list(result.scalars().all())


class RoadmapRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def add(self, *, user_id: str, session_id: str, payload: dict, **fields: Any) -> db.CareerRoadmap:
        record = db.CareerRoadmap(user_id=user_id, session_id=session_id, payload=payload, **fields)
        self.session.add(record)
        await self.session.flush()
        for index, milestone in enumerate(payload.get("milestones") or []):
            self.session.add(
                db.RoadmapMilestone(
                    roadmap_id=record.id,
                    ordinal=index,
                    title=str(milestone.get("title") or milestone.get("name") or f"Milestone {index + 1}"),
                    payload=milestone,
                )
            )
        await self.session.flush()
        return record

    async def latest(self, user_id: str, session_id: str | None = None) -> db.CareerRoadmap | None:
        query = select(db.CareerRoadmap).where(db.CareerRoadmap.user_id == user_id)
        if session_id:
            query = query.where(db.CareerRoadmap.session_id == session_id)
        result = await self.session.execute(query.order_by(db.CareerRoadmap.created_at.desc()).limit(1))
        return result.scalar_one_or_none()


class ReportRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def add(self, *, user_id: str, session_id: str, payload: dict) -> db.CareerReport:
        record = db.CareerReport(user_id=user_id, session_id=session_id, payload=payload)
        self.session.add(record)
        await self.session.flush()
        return record

    async def latest(self, user_id: str, session_id: str | None = None) -> db.CareerReport | None:
        query = select(db.CareerReport).where(db.CareerReport.user_id == user_id)
        if session_id:
            query = query.where(db.CareerReport.session_id == session_id)
        result = await self.session.execute(query.order_by(db.CareerReport.created_at.desc()).limit(1))
        return result.scalar_one_or_none()


class MemoryRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def add(self, *, user_id: str, content: str, **fields: Any) -> db.UserMemory:
        record = db.UserMemory(
            user_id=user_id,
            content=content,
            created_at=fields.pop("created_at", datetime.now(UTC)),
            **fields,
        )
        self.session.add(record)
        await self.session.flush()
        return record

    async def list(self, user_id: str, *, session_id: str | None = None, limit: int = 50) -> list[db.UserMemory]:
        query = select(db.UserMemory).where(db.UserMemory.user_id == user_id)
        if session_id:
            query = query.where(db.UserMemory.session_id == session_id)
        result = await self.session.execute(query.order_by(db.UserMemory.created_at.desc()).limit(limit))
        return list(result.scalars().all())

    async def count(self, user_id: str) -> int:
        result = await self.session.execute(
            select(func.count()).select_from(db.UserMemory).where(db.UserMemory.user_id == user_id)
        )
        return int(result.scalar_one())


class AgentExecutionRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def add(self, **fields: Any) -> db.AgentExecution:
        record = db.AgentExecution(**fields)
        self.session.add(record)
        await self.session.flush()
        return record

    async def list(self, user_id: str, *, limit: int = 50) -> list[db.AgentExecution]:
        result = await self.session.execute(
            select(db.AgentExecution)
            .where(db.AgentExecution.user_id == user_id)
            .order_by(db.AgentExecution.created_at.desc())
            .limit(limit)
        )
        return list(result.scalars().all())


class RepositoryBundle:
    """Convenience grouping so routes take one dependency, not ten."""

    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.users = UserRepository(session)
        self.profiles = ProfileRepository(session)
        self.sessions = SessionRepository(session)
        self.resumes = ResumeRepository(session)
        self.analyses = AnalysisRepository(session)
        self.twins = TwinRepository(session)
        self.research = ResearchRepository(session)
        self.interviews = InterviewRepository(session)
        self.roadmaps = RoadmapRepository(session)
        self.reports = ReportRepository(session)
        self.memory = MemoryRepository(session)
        self.executions = AgentExecutionRepository(session)


__all__ = [
    "AgentExecutionRepository",
    "AnalysisRepository",
    "InterviewRepository",
    "MemoryRepository",
    "ProfileRepository",
    "ReportRepository",
    "RepositoryBundle",
    "ResearchRepository",
    "ResumeRepository",
    "RoadmapRepository",
    "SessionRepository",
    "TwinRepository",
    "UserRepository",
]
