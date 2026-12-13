"""SQLite-backed session store and agent memory.

Two responsibilities live here because they share a database and transaction
boundary:

1. **Artifacts** — typed, JSON documents produced by workflows (resume
   analyses, career twins, scorecards, roadmaps…). This is the system of record
   the report builder reads.
2. **Memories** — append-only episodic notes written by agents, recalled with
   a blend of keyword relevance, recency and declared importance. This is what
   gives agents continuity within a session without stuffing every artefact
   into every prompt.

SQLite with WAL is the default because it makes the platform runnable with zero
external services. In deployments that use PostgreSQL, every memory write is
mirrored into the relational ``user_memory`` table by a sink installed by the
container, so the long-term, user-scoped memory layer lives in PostgreSQL while
the low-latency episodic store keeps its local indexing behaviour.
"""

from __future__ import annotations

import asyncio
import json
import math
import re
import time
from collections.abc import Awaitable, Callable, Sequence
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import aiosqlite

from app.constants import ArtifactKind, MemoryKind
from app.exceptions import ArtifactNotFoundError, SessionNotFoundError
from app.logging import get_logger
from app.services.serialization import to_jsonable

logger = get_logger(__name__)

_TOKEN_RE = re.compile(r"[a-zA-Z][a-zA-Z0-9+#.]{2,}")
_STOPWORDS = frozenset(
    [
        "the",
        "and",
        "for",
        "with",
        "that",
        "this",
        "from",
        "have",
        "has",
        "had",
        "are",
        "was",
        "were",
        "will",
        "would",
        "can",
        "could",
        "should",
        "about",
        "into",
        "over",
        "under",
        "than",
        "then",
        "them",
        "they",
        "their",
        "there",
        "here",
        "what",
        "when",
        "where",
        "which",
        "who",
        "whom",
        "how",
        "why",
        "your",
        "you",
        "our",
        "ours",
        "not",
        "but",
        "all",
        "any",
        "each",
        "also",
        "more",
        "most",
        "some",
        "such",
        "only",
        "very",
        "just",
        "using",
        "used",
        "use",
        "role",
        "work",
        "team",
        "experience",
    ]
)

_SCHEMA = """
PRAGMA journal_mode=WAL;
PRAGMA synchronous=NORMAL;
PRAGMA foreign_keys=ON;

CREATE TABLE IF NOT EXISTS sessions (
    session_id  TEXT PRIMARY KEY,
    created_at  TEXT NOT NULL,
    updated_at  TEXT NOT NULL,
    metadata    TEXT NOT NULL DEFAULT '{}'
);

CREATE TABLE IF NOT EXISTS artifacts (
    session_id  TEXT NOT NULL,
    kind        TEXT NOT NULL,
    artifact_id TEXT NOT NULL,
    payload     TEXT NOT NULL,
    created_at  TEXT NOT NULL,
    updated_at  TEXT NOT NULL,
    PRIMARY KEY (session_id, kind, artifact_id),
    FOREIGN KEY (session_id) REFERENCES sessions(session_id) ON DELETE CASCADE
);
CREATE INDEX IF NOT EXISTS idx_artifacts_session_kind ON artifacts(session_id, kind);

CREATE TABLE IF NOT EXISTS memories (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    session_id  TEXT NOT NULL,
    agent       TEXT NOT NULL,
    kind        TEXT NOT NULL,
    content     TEXT NOT NULL,
    metadata    TEXT NOT NULL DEFAULT '{}',
    importance  REAL NOT NULL DEFAULT 0.5,
    created_at  TEXT NOT NULL,
    FOREIGN KEY (session_id) REFERENCES sessions(session_id) ON DELETE CASCADE
);
CREATE INDEX IF NOT EXISTS idx_memories_session ON memories(session_id, created_at DESC);
"""


def _utcnow() -> datetime:
    return datetime.now(UTC)


def _iso(value: datetime) -> str:
    return value.astimezone(UTC).isoformat()


def _parse(value: str) -> datetime:
    try:
        parsed = datetime.fromisoformat(value)
    except ValueError:  # pragma: no cover - defensive
        return _utcnow()
    return parsed if parsed.tzinfo else parsed.replace(tzinfo=UTC)


@dataclass(slots=True)
class SessionRecord:
    session_id: str
    created_at: datetime
    updated_at: datetime
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass(slots=True)
class ArtifactRecord:
    session_id: str
    kind: str
    artifact_id: str
    payload: dict[str, Any]
    created_at: datetime
    updated_at: datetime


@dataclass(slots=True)
class MemoryRecord:
    id: int
    session_id: str
    agent: str
    kind: str
    content: str
    metadata: dict[str, Any]
    importance: float
    created_at: datetime


#: Receives each persisted memory so a durable sink can mirror it.
MemorySink = Callable[[MemoryRecord], Awaitable[None]]


class MemoryStore:
    """Async repository over a single SQLite database file."""

    def __init__(
        self,
        database_path: Path | str,
        *,
        max_memories_per_session: int = 600,
        sink: MemorySink | None = None,
    ) -> None:
        self._path = Path(database_path)
        self._max_memories = max_memories_per_session
        self._sink = sink
        self._conn: aiosqlite.Connection | None = None
        self._lock = asyncio.Lock()

    # -- lifecycle ----------------------------------------------------------
    async def connect(self) -> MemoryStore:
        if self._conn is not None:
            return self
        self._path.parent.mkdir(parents=True, exist_ok=True)
        self._conn = await aiosqlite.connect(self._path)
        self._conn.row_factory = aiosqlite.Row
        await self._conn.executescript(_SCHEMA)
        await self._conn.commit()
        logger.info("memory_store_ready", extra={"path": str(self._path)})
        return self

    async def close(self) -> None:
        if self._conn is not None:
            await self._conn.close()
            self._conn = None

    async def __aenter__(self) -> MemoryStore:
        return await self.connect()

    async def __aexit__(self, *_: object) -> None:
        await self.close()

    def _db(self) -> aiosqlite.Connection:
        if self._conn is None:
            raise RuntimeError("MemoryStore.connect() must be awaited before use.")
        return self._conn

    # -- sessions -----------------------------------------------------------
    async def ensure_session(self, session_id: str) -> SessionRecord:
        now = _iso(_utcnow())
        db = self._db()
        async with self._lock:
            await db.execute(
                "INSERT OR IGNORE INTO sessions(session_id, created_at, updated_at) VALUES (?,?,?)",
                (session_id, now, now),
            )
            await db.commit()
            row = await self._fetchone("SELECT * FROM sessions WHERE session_id = ?", (session_id,))
        assert row is not None
        return SessionRecord(
            session_id=row["session_id"],
            created_at=_parse(row["created_at"]),
            updated_at=_parse(row["updated_at"]),
            metadata=json.loads(row["metadata"] or "{}"),
        )

    async def get_session(self, session_id: str) -> SessionRecord:
        row = await self._fetchone("SELECT * FROM sessions WHERE session_id = ?", (session_id,))
        if row is None:
            raise SessionNotFoundError(details={"session_id": session_id})
        return SessionRecord(
            session_id=row["session_id"],
            created_at=_parse(row["created_at"]),
            updated_at=_parse(row["updated_at"]),
            metadata=json.loads(row["metadata"] or "{}"),
        )

    async def session_exists(self, session_id: str) -> bool:
        row = await self._fetchone("SELECT 1 FROM sessions WHERE session_id = ?", (session_id,))
        return row is not None

    async def delete_session(self, session_id: str) -> bool:
        db = self._db()
        async with self._lock:
            cursor = await db.execute("DELETE FROM sessions WHERE session_id = ?", (session_id,))
            await db.commit()
        return cursor.rowcount > 0

    async def purge_expired(self, ttl_hours: int) -> int:
        cutoff = _iso(_utcnow() - timedelta(hours=ttl_hours))
        db = self._db()
        async with self._lock:
            cursor = await db.execute("DELETE FROM sessions WHERE updated_at < ?", (cutoff,))
            await db.commit()
        return cursor.rowcount

    # -- artifacts ----------------------------------------------------------
    async def save_artifact(
        self,
        session_id: str,
        kind: ArtifactKind | str,
        artifact_id: str,
        payload: Any,
    ) -> ArtifactRecord:
        await self.ensure_session(session_id)
        now = _iso(_utcnow())
        body = json.dumps(to_jsonable(payload), ensure_ascii=False)
        db = self._db()
        async with self._lock:
            await db.execute(
                """
                INSERT INTO artifacts(session_id, kind, artifact_id, payload, created_at, updated_at)
                VALUES (?,?,?,?,?,?)
                ON CONFLICT(session_id, kind, artifact_id) DO UPDATE SET
                    payload = excluded.payload,
                    updated_at = excluded.updated_at
                """,
                (session_id, str(kind), artifact_id, body, now, now),
            )
            await db.execute("UPDATE sessions SET updated_at = ? WHERE session_id = ?", (now, session_id))
            await db.commit()
        return ArtifactRecord(
            session_id=session_id,
            kind=str(kind),
            artifact_id=artifact_id,
            payload=json.loads(body),
            created_at=_parse(now),
            updated_at=_parse(now),
        )

    async def get_artifact(self, session_id: str, kind: ArtifactKind | str, artifact_id: str) -> dict[str, Any]:
        row = await self._fetchone(
            "SELECT payload FROM artifacts WHERE session_id = ? AND kind = ? AND artifact_id = ?",
            (session_id, str(kind), artifact_id),
        )
        if row is None:
            raise ArtifactNotFoundError(
                details={"session_id": session_id, "kind": str(kind), "artifact_id": artifact_id}
            )
        return json.loads(row["payload"])

    async def get_latest_artifact(self, session_id: str, kind: ArtifactKind | str) -> tuple[str, dict[str, Any]] | None:
        row = await self._fetchone(
            """
            SELECT artifact_id, payload FROM artifacts
            WHERE session_id = ? AND kind = ?
            ORDER BY updated_at DESC, created_at DESC LIMIT 1
            """,
            (session_id, str(kind)),
        )
        if row is None:
            return None
        return row["artifact_id"], json.loads(row["payload"])

    async def require_latest_artifact(
        self, session_id: str, kind: ArtifactKind | str, *, hint: str
    ) -> tuple[str, dict[str, Any]]:
        latest = await self.get_latest_artifact(session_id, kind)
        if latest is None:
            raise ArtifactNotFoundError(
                f"No {STAGE_HINTS.get(str(kind), str(kind))} found for this session.",
                details={"session_id": session_id, "kind": str(kind), "hint": hint},
            )
        return latest

    async def list_artifacts(self, session_id: str, kind: ArtifactKind | str | None = None) -> list[ArtifactRecord]:
        if kind is None:
            rows = await self._fetchall(
                "SELECT * FROM artifacts WHERE session_id = ? ORDER BY created_at ASC",
                (session_id,),
            )
        else:
            rows = await self._fetchall(
                "SELECT * FROM artifacts WHERE session_id = ? AND kind = ? ORDER BY created_at ASC",
                (session_id, str(kind)),
            )
        return [
            ArtifactRecord(
                session_id=row["session_id"],
                kind=row["kind"],
                artifact_id=row["artifact_id"],
                payload=json.loads(row["payload"]),
                created_at=_parse(row["created_at"]),
                updated_at=_parse(row["updated_at"]),
            )
            for row in rows
        ]

    async def artifact_counts(self, session_id: str) -> dict[str, int]:
        rows = await self._fetchall(
            "SELECT kind, COUNT(*) AS n FROM artifacts WHERE session_id = ? GROUP BY kind",
            (session_id,),
        )
        return {row["kind"]: int(row["n"]) for row in rows}

    # -- agent memory -------------------------------------------------------
    async def remember(
        self,
        session_id: str,
        *,
        agent: str,
        kind: MemoryKind | str = MemoryKind.OBSERVATION,
        content: str,
        metadata: dict[str, Any] | None = None,
        importance: float = 0.5,
    ) -> int:
        """Persist an episodic note. Returns the row id."""
        await self.ensure_session(session_id)
        now = _iso(_utcnow())
        body = content.strip()
        normalised_metadata = to_jsonable(metadata or {})
        importance = max(0.0, min(1.0, importance))
        db = self._db()
        async with self._lock:
            cursor = await db.execute(
                """
                INSERT INTO memories(session_id, agent, kind, content, metadata, importance, created_at)
                VALUES (?,?,?,?,?,?,?)
                """,
                (
                    session_id,
                    agent,
                    str(kind),
                    body,
                    json.dumps(normalised_metadata, ensure_ascii=False),
                    importance,
                    now,
                ),
            )
            memory_id = int(cursor.lastrowid or 0)
            await db.execute(
                """
                DELETE FROM memories WHERE session_id = ? AND id NOT IN (
                    SELECT id FROM memories WHERE session_id = ? ORDER BY id DESC LIMIT ?
                )
                """,
                (session_id, session_id, self._max_memories),
            )
            await db.execute("UPDATE sessions SET updated_at = ? WHERE session_id = ?", (now, session_id))
            await db.commit()

        record = MemoryRecord(
            id=memory_id,
            session_id=session_id,
            agent=agent,
            kind=str(kind),
            content=body,
            metadata=normalised_metadata,
            importance=importance,
            created_at=_parse(now),
        )
        if self._sink is not None:
            try:
                await self._sink(record)
            except Exception:  # pragma: no cover - mirroring must never break a run
                logger.warning(
                    "memory_mirror_failed",
                    extra={"session_id": session_id, "agent": agent},
                )
        return memory_id

    async def recall(
        self,
        session_id: str,
        *,
        agent: str | None = None,
        kinds: Sequence[MemoryKind | str] | None = None,
        query: str | None = None,
        limit: int = 12,
    ) -> list[MemoryRecord]:
        """Recall the most relevant memories for a query.

        Score = 0.45 * keyword overlap + 0.35 * recency + 0.20 * importance.
        Without a query, recency and importance dominate.
        """
        clauses = ["session_id = ?"]
        params: list[Any] = [session_id]
        if agent:
            clauses.append("agent = ?")
            params.append(agent)
        if kinds:
            placeholders = ",".join("?" for _ in kinds)
            clauses.append(f"kind IN ({placeholders})")
            params.extend(str(kind) for kind in kinds)

        rows = await self._fetchall(
            f"SELECT * FROM memories WHERE {' AND '.join(clauses)} ORDER BY id DESC LIMIT 800",
            tuple(params),
        )
        if not rows:
            return []

        now = time.time()
        query_tokens = _tokens(query or "")
        scored: list[tuple[float, MemoryRecord]] = []
        for row in rows:
            record = MemoryRecord(
                id=int(row["id"]),
                session_id=row["session_id"],
                agent=row["agent"],
                kind=row["kind"],
                content=row["content"],
                metadata=json.loads(row["metadata"] or "{}"),
                importance=float(row["importance"]),
                created_at=_parse(row["created_at"]),
            )
            age_hours = max(0.0, (now - record.created_at.timestamp()) / 3600.0)
            recency = math.exp(-age_hours / (24.0 * 14.0))
            if query_tokens:
                overlap = len(query_tokens & _tokens(record.content)) / len(query_tokens)
                score = 0.45 * overlap + 0.35 * recency + 0.20 * record.importance
            else:
                score = 0.60 * recency + 0.40 * record.importance
            scored.append((score, record))

        scored.sort(key=lambda item: item[0], reverse=True)
        return [record for _, record in scored[: max(1, limit)]]

    async def memory_count(self, session_id: str) -> int:
        row = await self._fetchone("SELECT COUNT(*) AS n FROM memories WHERE session_id = ?", (session_id,))
        return int(row["n"]) if row else 0

    # -- low level ----------------------------------------------------------
    async def _fetchone(self, sql: str, params: tuple[Any, ...]) -> aiosqlite.Row | None:
        db = self._db()
        async with db.execute(sql, params) as cursor:
            return await cursor.fetchone()

    async def _fetchall(self, sql: str, params: tuple[Any, ...]) -> list[aiosqlite.Row]:
        db = self._db()
        async with db.execute(sql, params) as cursor:
            return list(await cursor.fetchall())


#: Helpful hints for common missing-artifact errors.
STAGE_HINTS: dict[str, str] = {
    ArtifactKind.RESUME_ANALYSIS: "resume upload",
    ArtifactKind.CAREER_TWIN: "career twin generation",
    ArtifactKind.COMPANY_ANALYSIS: "company analysis",
    ArtifactKind.PORTFOLIO_EVALUATION: "project audit",
    ArtifactKind.ROADMAP: "roadmap generation",
    ArtifactKind.INTERVIEW_SCORECARD: "interview simulation",
}


def _tokens(text: str) -> set[str]:
    return {token for token in _TOKEN_RE.findall(text.lower()) if token not in _STOPWORDS and len(token) > 2}


__all__ = [
    "ArtifactRecord",
    "MemoryRecord",
    "MemoryStore",
    "SessionRecord",
]
