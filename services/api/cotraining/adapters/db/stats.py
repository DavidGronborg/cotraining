"""The game projections in SQL: ``cotraining.app.ports.StatsStore`` over one connection (W7).

Every statement runs on the unit of work's connection, so a fact and its derived rows commit or
roll back with their event (AC-X2). Plain ``text()`` statements with bound parameters; no ORM.
Runs as ``ct_api`` (the commands) and ``ct_jobs`` (the tick's steps), which read and insert
``game_facts`` and read, insert and delete ``xp_entries`` and ``badge_awards``
(``cotraining.adapters.db.grants``, revision 0008); ``ct_api`` also reads the forfeit ledger, never
its ``currency`` or ``amount_minor``, and writes only ``settled_at`` and ``settled_by``.

``lock_pact`` and ``lock_user`` take ``pg_advisory_xact_lock`` on a key derived from the id, which
needs no table privilege and ends with the transaction. ``lock_replay`` takes the key
``projections:replay`` exclusive and ``lock_projection`` takes it shared
(``pg_advisory_xact_lock_shared``): the replay before it reads the events, every live projection
writer before the pact lock (round 3, F-m3). ``clear`` and ``read_events_for_replay`` are the
replay's, run as the owner or admin login: no app role may delete facts or read event payloads.
"""

from __future__ import annotations

from collections.abc import Sequence
from datetime import datetime
from uuid import UUID

from sqlalchemy import (
    BigInteger,
    Boolean,
    Date,
    DateTime,
    Integer,
    RowMapping,
    Text,
    Uuid,
    bindparam,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.ext.asyncio import AsyncConnection

from cotraining.app.ports import ForfeitRecord
from cotraining.app.stats.mapper import StoredEvent
from cotraining.domain.badges import Badge, BadgeAward, BadgeOwner
from cotraining.domain.game_facts import (
    GameFact,
    PactCompletedFact,
    SessionMissedFact,
    SessionVerifiedFact,
    WeekClosedFact,
)
from cotraining.domain.xp import XpEntry, XpKind
from cotraining.settings import Settings

_TS = DateTime(timezone=True)

_LOCK = text("SELECT pg_advisory_xact_lock(hashtext(:key))")
_LOCK_SHARED = text("SELECT pg_advisory_xact_lock_shared(hashtext(:key))")
# The replay takes it exclusive before it reads the events; every live projection writer takes
# it shared before the pact lock (round 3, F-m3).
_REPLAY_KEY = "projections:replay"

_FACT_COLUMNS = (
    "seq, kind, pact_id, session_id, owner_id, verifier_id, week_start, is_rescue, due_at, "
    "started_at, submitted_at, at, snap_count, succeeded, rescue_count, length_weeks"
)
_INSERT_FACT = text(
    f"INSERT INTO game_facts ({_FACT_COLUMNS}) VALUES (:seq, :kind, :pact_id, :session_id, "  # noqa: S608 - constant column list
    ":owner_id, :verifier_id, :week_start, :is_rescue, :due_at, :started_at, :submitted_at, "
    ":at, :snap_count, :succeeded, :rescue_count, :length_weeks) "
    "ON CONFLICT (seq) DO NOTHING RETURNING seq"
).bindparams(
    bindparam("pact_id", type_=Uuid()),
    bindparam("session_id", type_=Uuid()),
    bindparam("owner_id", type_=Uuid()),
    bindparam("verifier_id", type_=Uuid()),
    bindparam("week_start", type_=Date()),
    bindparam("is_rescue", type_=Boolean()),
    bindparam("due_at", type_=_TS),
    bindparam("started_at", type_=_TS),
    bindparam("submitted_at", type_=_TS),
    bindparam("at", type_=_TS),
    bindparam("snap_count", type_=Integer()),
    bindparam("succeeded", type_=Boolean()),
    bindparam("rescue_count", type_=Integer()),
    bindparam("length_weeks", type_=Integer()),
)
_PACT_FACTS = text(
    f"SELECT {_FACT_COLUMNS} FROM game_facts WHERE pact_id = :pact_id ORDER BY seq"  # noqa: S608 - constant column list
).bindparams(bindparam("pact_id", type_=Uuid()))
_USER_FACTS = text(
    f"SELECT {_FACT_COLUMNS} FROM game_facts "  # noqa: S608 - constant column list
    "WHERE owner_id = :user_id OR verifier_id = :user_id ORDER BY seq"
).bindparams(bindparam("user_id", type_=Uuid()))

_DELETE_XP = text("DELETE FROM xp_entries WHERE pact_id = :pact_id").bindparams(
    bindparam("pact_id", type_=Uuid())
)
_INSERT_XP = text(
    "INSERT INTO xp_entries (pact_id, kind, subject_id, xp, earned_by) "
    "VALUES (:pact_id, :kind, :subject_id, :xp, :earned_by)"
).bindparams(bindparam("pact_id", type_=Uuid()), bindparam("earned_by", type_=Text()))
_XP = text(
    "SELECT kind, subject_id, xp, earned_by FROM xp_entries WHERE pact_id = :pact_id "
    "ORDER BY kind, subject_id"
).bindparams(bindparam("pact_id", type_=Uuid()))

_DELETE_BADGES = text(
    "DELETE FROM badge_awards WHERE owner_kind = :owner_kind AND owner_id = :owner_id"
)
_INSERT_BADGE = text(
    "INSERT INTO badge_awards (badge, owner_kind, owner_id, at, seq) "
    "VALUES (:badge, :owner_kind, :owner_id, :at, :seq)"
).bindparams(bindparam("at", type_=_TS))
_BADGES = text(
    "SELECT badge, owner_kind, owner_id, at, seq FROM badge_awards "
    "WHERE owner_kind = :owner_kind AND owner_id = ANY(:owner_ids) ORDER BY owner_id, badge"
)

# Never currency or amount_minor (E6-4): ct_api cannot read them.
_FORFEIT_COLUMNS = (
    "id, pact_id, pact_week_id, user_id, creditor_id, forfeit_text, created_at, settled_at, "
    "settled_by"
)
_FORFEITS = text(
    f"SELECT {_FORFEIT_COLUMNS} FROM forfeit_entries WHERE pact_id = :pact_id "  # noqa: S608 - constant column list
    "ORDER BY created_at, user_id"
).bindparams(bindparam("pact_id", type_=Uuid()))
_FORFEIT = text(
    f"SELECT {_FORFEIT_COLUMNS} FROM forfeit_entries WHERE id = :id"  # noqa: S608 - constant column list
).bindparams(bindparam("id", type_=Uuid()))
_SETTLE = text(
    "UPDATE forfeit_entries SET settled_at = :at, settled_by = :by "
    "WHERE id = :id AND settled_at IS NULL RETURNING id"
).bindparams(
    bindparam("id", type_=Uuid()), bindparam("by", type_=Uuid()), bindparam("at", type_=_TS)
)

_CLEAR = (
    text("DELETE FROM badge_awards"),
    text("DELETE FROM xp_entries"),
    text("DELETE FROM game_facts"),
)
_REPLAY_EVENTS = (
    text(
        "SELECT seq, type, pact_id, payload, occurred_at FROM domain_events "
        "WHERE seq > :after ORDER BY seq LIMIT :batch"
    )
    .bindparams(bindparam("after", type_=BigInteger()), bindparam("batch", type_=Integer()))
    .columns(seq=BigInteger(), type=Text(), pact_id=Uuid(), payload=JSONB(), occurred_at=_TS)
)
# Rows per query of the replay's read; not a rule. It bounds one query's result, not memory:
# ``read_events_for_replay`` returns every event in one list, which the replay folds whole.
_REPLAY_PAGE = 1000


def _fact_params(fact: GameFact) -> dict[str, object]:
    empty: dict[str, object] = {
        "session_id": None,
        "owner_id": None,
        "verifier_id": None,
        "week_start": None,
        "is_rescue": None,
        "due_at": None,
        "started_at": None,
        "submitted_at": None,
        "snap_count": None,
        "succeeded": None,
        "rescue_count": None,
        "length_weeks": None,
    }
    base = {**empty, "seq": fact.seq, "pact_id": UUID(fact.pact_id), "at": fact.at}
    match fact:
        case SessionVerifiedFact():
            return {
                **base,
                "kind": "session_verified",
                "session_id": UUID(fact.session_id),
                "owner_id": UUID(fact.owner_id),
                "verifier_id": None if fact.verifier_id is None else UUID(fact.verifier_id),
                "is_rescue": fact.is_rescue,
                "due_at": fact.due_at,
                "started_at": fact.started_at,
                "submitted_at": fact.submitted_at,
                "snap_count": fact.snap_count,
            }
        case SessionMissedFact():
            return {
                **base,
                "kind": "session_missed",
                "session_id": UUID(fact.session_id),
                "owner_id": UUID(fact.owner_id),
                "due_at": fact.due_at,
            }
        case WeekClosedFact():
            return {
                **base,
                "kind": "week_closed",
                "week_start": fact.week_start,
                "succeeded": fact.succeeded,
                "rescue_count": fact.rescue_count,
            }
        case PactCompletedFact():
            return {**base, "kind": "pact_completed", "length_weeks": fact.length_weeks}


def _fact(row: RowMapping) -> GameFact:
    kind = row["kind"]
    seq = int(row["seq"])
    pact_id = str(row["pact_id"])
    if kind == "session_verified":
        verifier = row["verifier_id"]
        return SessionVerifiedFact(
            seq=seq,
            pact_id=pact_id,
            session_id=str(row["session_id"]),
            owner_id=str(row["owner_id"]),
            verifier_id=None if verifier is None else str(verifier),
            is_rescue=bool(row["is_rescue"]),
            due_at=row["due_at"],
            started_at=row["started_at"],
            submitted_at=row["submitted_at"],
            verified_at=row["at"],
            snap_count=int(row["snap_count"]),
        )
    if kind == "session_missed":
        return SessionMissedFact(
            seq=seq,
            pact_id=pact_id,
            session_id=str(row["session_id"]),
            owner_id=str(row["owner_id"]),
            due_at=row["due_at"],
            missed_at=row["at"],
        )
    if kind == "week_closed":
        return WeekClosedFact(
            seq=seq,
            pact_id=pact_id,
            week_start=row["week_start"],
            closed_at=row["at"],
            succeeded=bool(row["succeeded"]),
            rescue_count=int(row["rescue_count"]),
        )
    return PactCompletedFact(
        seq=seq, pact_id=pact_id, length_weeks=int(row["length_weeks"]), completed_at=row["at"]
    )


def _forfeit(row: RowMapping) -> ForfeitRecord:
    return ForfeitRecord(
        id=row["id"],
        pact_id=row["pact_id"],
        pact_week_id=row["pact_week_id"],
        user_id=row["user_id"],
        creditor_id=row["creditor_id"],
        forfeit_text=row["forfeit_text"],
        created_at=row["created_at"],
        settled_at=row["settled_at"],
        settled_by=row["settled_by"],
    )


def _award(row: RowMapping) -> BadgeAward:
    return BadgeAward(
        badge=Badge(row["badge"]),
        owner_kind=BadgeOwner(row["owner_kind"]),
        owner_id=str(row["owner_id"]),
        at=row["at"],
        seq=int(row["seq"]),
    )


class SqlStatsStore:
    """Implements ``cotraining.app.ports.StatsStore`` on the unit of work's connection."""

    def __init__(self, connection: AsyncConnection, settings: Settings) -> None:
        self._connection = connection
        self._settings = settings

    @property
    def settings(self) -> Settings:
        return self._settings

    async def lock_replay(self) -> None:
        await self._connection.execute(_LOCK, {"key": _REPLAY_KEY})

    async def lock_projection(self) -> None:
        await self._connection.execute(_LOCK_SHARED, {"key": _REPLAY_KEY})

    async def lock_pact(self, pact_id: str) -> None:
        await self._connection.execute(_LOCK, {"key": f"pact:{pact_id}"})

    async def lock_user(self, user_id: str) -> None:
        await self._connection.execute(_LOCK, {"key": f"user:{user_id}"})

    async def insert_fact(self, fact: GameFact) -> bool:
        result = await self._connection.execute(_INSERT_FACT, _fact_params(fact))
        return result.first() is not None

    async def facts_for_pact(self, pact_id: str) -> Sequence[GameFact]:
        rows = await self._connection.execute(_PACT_FACTS, {"pact_id": UUID(pact_id)})
        return [_fact(row) for row in rows.mappings().all()]

    async def facts_for_user(self, user_id: str) -> Sequence[GameFact]:
        rows = await self._connection.execute(_USER_FACTS, {"user_id": UUID(user_id)})
        return [_fact(row) for row in rows.mappings().all()]

    async def replace_xp(self, pact_id: str, entries: Sequence[XpEntry]) -> None:
        await self._connection.execute(_DELETE_XP, {"pact_id": UUID(pact_id)})
        if entries:
            await self._connection.execute(
                _INSERT_XP,
                [
                    {
                        "pact_id": UUID(pact_id),
                        "kind": e.kind.value,
                        "subject_id": e.subject_id,
                        "xp": e.xp,
                        "earned_by": e.earned_by,
                    }
                    for e in entries
                ],
            )

    async def _replace_badges(
        self, owner_kind: BadgeOwner, owner_id: str, awards: Sequence[BadgeAward]
    ) -> None:
        await self._connection.execute(
            _DELETE_BADGES, {"owner_kind": owner_kind.value, "owner_id": owner_id}
        )
        if awards:
            await self._connection.execute(
                _INSERT_BADGE,
                [
                    {
                        "badge": a.badge.value,
                        "owner_kind": a.owner_kind.value,
                        "owner_id": a.owner_id,
                        "at": a.at,
                        "seq": a.seq,
                    }
                    for a in awards
                ],
            )

    async def replace_pact_badges(self, pact_id: str, awards: Sequence[BadgeAward]) -> None:
        await self._replace_badges(BadgeOwner.PACT, pact_id, awards)

    async def replace_user_badges(self, user_id: str, awards: Sequence[BadgeAward]) -> None:
        await self._replace_badges(BadgeOwner.USER, user_id, awards)

    async def xp_entries(self, pact_id: str) -> Sequence[XpEntry]:
        rows = await self._connection.execute(_XP, {"pact_id": UUID(pact_id)})
        return [
            XpEntry(
                kind=XpKind(row["kind"]),
                subject_id=row["subject_id"],
                xp=int(row["xp"]),
                earned_by=row["earned_by"],
            )
            for row in rows.mappings().all()
        ]

    async def badges(self, owner_kind: str, owner_ids: Sequence[str]) -> Sequence[BadgeAward]:
        if not owner_ids:
            return []
        params = {"owner_kind": owner_kind, "owner_ids": list(owner_ids)}
        rows = await self._connection.execute(_BADGES, params)
        return [_award(row) for row in rows.mappings().all()]

    async def forfeits(self, pact_id: UUID) -> Sequence[ForfeitRecord]:
        rows = await self._connection.execute(_FORFEITS, {"pact_id": pact_id})
        return [_forfeit(row) for row in rows.mappings().all()]

    async def forfeit(self, entry_id: UUID) -> ForfeitRecord | None:
        row = (await self._connection.execute(_FORFEIT, {"id": entry_id})).mappings().first()
        return None if row is None else _forfeit(row)

    async def settle_forfeit(self, entry_id: UUID, by: UUID, at: datetime) -> bool:
        result = await self._connection.execute(_SETTLE, {"id": entry_id, "by": by, "at": at})
        return result.first() is not None

    async def clear(self) -> None:
        for statement in _CLEAR:
            await self._connection.execute(statement)


async def read_events_for_replay(connection: AsyncConnection) -> list[StoredEvent]:
    """Every ``domain_events`` row in ``seq`` order, read in pages and returned as one list (the
    owner or admin login only: no app role reads the payloads).

    Only ``replay_projections`` calls it, as its reader, after it took ``lock_replay`` on the
    same connection: read without that lock, a live command may commit a fact between the read
    and the clear, and the replay would drop it."""
    events: list[StoredEvent] = []
    after = 0
    while True:
        params = {"after": after, "batch": _REPLAY_PAGE}
        rows = (await connection.execute(_REPLAY_EVENTS, params)).mappings().all()
        for row in rows:
            payload = row["payload"]
            events.append(
                StoredEvent(
                    seq=int(row["seq"]),
                    type=row["type"],
                    pact_id=row["pact_id"],
                    payload=payload if isinstance(payload, dict) else {},
                    occurred_at=row["occurred_at"],
                )
            )
        if len(rows) < _REPLAY_PAGE:
            return events
        after = events[-1].seq
