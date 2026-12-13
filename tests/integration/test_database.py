"""Repository behaviour against a real (SQLite) async database."""

from __future__ import annotations

import pytest_asyncio
from app.db import entities as db
from app.db.database import Database
from app.db.repositories import RepositoryBundle
from sqlalchemy import select


@pytest_asyncio.fixture
async def database(tmp_path):
    db_file = tmp_path / "repo.db"
    database = Database(f"sqlite+aiosqlite:///{db_file.as_posix()}")
    await database.create_all()
    yield database
    await database.dispose()


async def test_user_and_profile_roundtrip(database: Database) -> None:
    async with database.session() as session:
        repos = RepositoryBundle(session)
        user = await repos.users.create(email="Ada@Example.com", hashed_password="hash", full_name="Ada")
        assert user.email == "ada@example.com"
        assert await repos.users.get_by_email("ADA@EXAMPLE.COM") is not None

        profile = await repos.profiles.upsert(user.id, headline="Engineer")
        assert profile.headline == "Engineer"

        updated = await repos.profiles.upsert(user.id, location="London")
        assert updated.id == profile.id
        assert updated.headline == "Engineer"
        assert updated.location == "London"


async def test_session_creation_is_idempotent(database: Database) -> None:
    async with database.session() as session:
        repos = RepositoryBundle(session)
        user = await repos.users.create(email="a@example.com", hashed_password="hash")
        first = await repos.sessions.ensure(user_id=user.id, session_id="ses_one")
        second = await repos.sessions.ensure(user_id=user.id, session_id="ses_one")
        assert first.id == second.id
        assert len(await repos.sessions.list_for_user(user.id)) == 1


async def test_twin_upsert_updates_in_place(database: Database) -> None:
    async with database.session() as session:
        repos = RepositoryBundle(session)
        user = await repos.users.create(email="b@example.com", hashed_password="hash")
        await repos.sessions.ensure(user_id=user.id, session_id="ses_t")
        first = await repos.twins.upsert(
            user_id=user.id, session_id="ses_t", target_role="Backend Engineer", payload={"match": 50}
        )
        second = await repos.twins.upsert(
            user_id=user.id, session_id="ses_t", target_role="Backend Engineer", payload={"match": 80}
        )
        assert first.id == second.id
        assert second.payload == {"match": 80}

        await repos.twins.replace_skills(
            user.id,
            [{"session_id": "ses_t", "skill": "Kafka", "priority": "high", "payload": {"gap": 1}}],
        )
        await repos.twins.replace_skills(
            user.id,
            [{"session_id": "ses_t", "skill": "Kafka", "priority": "medium", "payload": {"gap": 2}}],
        )
        result = await session.execute(select(db.SkillGap).where(db.SkillGap.user_id == user.id))
        gaps = list(result.scalars().all())
        assert len(gaps) == 1
        assert gaps[0].priority == "medium"


async def test_roadmap_persists_milestones(database: Database) -> None:
    async with database.session() as session:
        repos = RepositoryBundle(session)
        user = await repos.users.create(email="c@example.com", hashed_password="hash")
        record = await repos.roadmaps.add(
            user_id=user.id,
            session_id="ses_r",
            target_role="ML Engineer",
            horizon_weeks=8,
            payload={
                "milestones": [
                    {"week": 2, "title": "Fundamentals", "outcome": "Read a paper"},
                    {"week": 6, "title": "Capstone", "outcome": "Ship a model"},
                ],
                "phases": [],
            },
        )
        result = await session.execute(
            select(db.RoadmapMilestone)
            .where(db.RoadmapMilestone.roadmap_id == record.id)
            .order_by(db.RoadmapMilestone.ordinal)
        )
        milestones = list(result.scalars().all())
        assert [m.title for m in milestones] == ["Fundamentals", "Capstone"]
        assert (await repos.roadmaps.latest(user.id, "ses_r")).id == record.id  # type: ignore[union-attr]


async def test_memory_add_list_and_count(database: Database) -> None:
    async with database.session() as session:
        repos = RepositoryBundle(session)
        user = await repos.users.create(email="d@example.com", hashed_password="hash")
        await repos.memory.add(user_id=user.id, content="First observation", kind="observation", agent="test")
        await repos.memory.add(
            user_id=user.id,
            content="Session observation",
            kind="evaluation",
            agent="test",
            session_id="ses_m",
        )
        assert await repos.memory.count(user.id) == 2
        scoped = await repos.memory.list(user.id, session_id="ses_m")
        assert [item.content for item in scoped] == ["Session observation"]


async def test_purge_removes_session_scoped_rows(database: Database) -> None:
    async with database.session() as session:
        repos = RepositoryBundle(session)
        user = await repos.users.create(email="e@example.com", hashed_password="hash")
        await repos.sessions.ensure(user_id=user.id, session_id="ses_p")
        await repos.resumes.add(
            user_id=user.id,
            session_id="ses_p",
            resume_id="res_1",
            raw_text="text",
            parsed={},
        )
        await repos.memory.add(user_id=user.id, content="memory", kind="observation", agent="test", session_id="ses_p")

        deleted = await repos.sessions.purge(user.id, "ses_p")
        assert deleted >= 2
        assert await repos.sessions.get(user.id, "ses_p") is None

        remaining = await session.execute(select(db.Resume).where(db.Resume.user_id == user.id))
        assert list(remaining.scalars().all()) == []


async def test_delete_user_cascades(database: Database) -> None:
    async with database.session() as session:
        repos = RepositoryBundle(session)
        user = await repos.users.create(email="f@example.com", hashed_password="hash")
        await repos.profiles.upsert(user.id, headline="Engineer")
        user_id = user.id
        assert await repos.users.delete(user_id) is True
        assert await repos.users.get(user_id) is None
