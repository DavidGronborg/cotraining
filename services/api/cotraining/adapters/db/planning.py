"""The planning projection in SQL: ``cotraining.app.ports.PlanningStore`` over one connection.

Every statement runs on the unit of work's connection, so the rows a command writes commit or
roll back with its one event (AC-X2, W6). Plain ``text()`` statements with bound parameters; no
ORM. Runs as ``ct_api`` for the member commands and as ``ct_jobs`` for the tick's planning steps
(``cotraining.adapters.db.grants``, revision 0005): both read the pact, member and user columns
named below, insert weeks, plans and sessions and update a week's ``status`` and ``locked_at``;
only ``ct_api`` updates plans, sessions and reschedule requests, and only it deletes sessions.
``lock_week`` is ``SELECT ... FOR UPDATE`` on ``pact_weeks``: a member's plan and the tick's
auto-plan and lock of the same week serialise on that row.
"""

from __future__ import annotations

from collections.abc import Sequence
from datetime import date, datetime
from uuid import UUID

from sqlalchemy import ARRAY, Date, DateTime, RowMapping, Text, Uuid, bindparam, text
from sqlalchemy.ext.asyncio import AsyncConnection

from cotraining.app.ports import (
    PactWeekRecord,
    PlannedSessionRecord,
    PlanningMember,
    PlanningPact,
    RescheduleRecord,
    WeekPlanRecord,
)

_TS = DateTime(timezone=True)

_PACT = text(
    "SELECT id, status, timezone, starts_on, ends_at FROM pacts WHERE id = :id"
).bindparams(bindparam("id", type_=Uuid()))
_ACTIVE = text(
    "SELECT id, status, timezone, starts_on, ends_at FROM pacts WHERE status = 'active' ORDER BY id"
)
_MEMBERS = text(
    "SELECT m.user_id, m.weekly_target, u.display_name, u.timezone, u.locale "
    "FROM pact_members m JOIN users u ON u.id = m.user_id "
    "WHERE m.pact_id = :pact_id AND m.left_at IS NULL ORDER BY m.user_id"
).bindparams(bindparam("pact_id", type_=Uuid()))

_WEEK_COLUMNS = "id, pact_id, week_start, status, locks_at, locked_at, created_at"
_INSERT_WEEK = text(
    "INSERT INTO pact_weeks (id, pact_id, week_start, status, locks_at, locked_at, created_at) "
    "VALUES (:id, :pact_id, :week_start, :status, :locks_at, :locked_at, :created_at) "
    "ON CONFLICT (pact_id, week_start) DO NOTHING"
).bindparams(
    bindparam("id", type_=Uuid()),
    bindparam("pact_id", type_=Uuid()),
    bindparam("week_start", type_=Date()),
    bindparam("locks_at", type_=_TS),
    bindparam("locked_at", type_=_TS),
    bindparam("created_at", type_=_TS),
)
_WEEK = text(
    f"SELECT {_WEEK_COLUMNS} FROM pact_weeks "  # noqa: S608 - constant column list
    "WHERE pact_id = :pact_id AND week_start = :week_start"
).bindparams(bindparam("pact_id", type_=Uuid()), bindparam("week_start", type_=Date()))
_GET_WEEK = text(f"SELECT {_WEEK_COLUMNS} FROM pact_weeks WHERE id = :id").bindparams(  # noqa: S608 - constant column list
    bindparam("id", type_=Uuid())
)
_LOCK_WEEK = text(
    f"SELECT {_WEEK_COLUMNS} FROM pact_weeks WHERE id = :id FOR UPDATE"  # noqa: S608 - constant column list
).bindparams(bindparam("id", type_=Uuid()))
_SET_WEEK_STATUS = text(
    "UPDATE pact_weeks SET status = :status, locked_at = :locked_at WHERE id = :id"
).bindparams(bindparam("id", type_=Uuid()), bindparam("locked_at", type_=_TS))

_PLAN_COLUMNS = "pact_week_id, user_id, source, target, placed, planned_at"
_PLAN_BINDS = (
    bindparam("pact_week_id", type_=Uuid()),
    bindparam("user_id", type_=Uuid()),
    bindparam("planned_at", type_=_TS),
)
_PLANS = text(
    f"SELECT {_PLAN_COLUMNS} FROM week_plans WHERE pact_week_id = :id ORDER BY user_id"  # noqa: S608 - constant column list
).bindparams(bindparam("id", type_=Uuid()))
_INSERT_PLAN = text(
    f"INSERT INTO week_plans ({_PLAN_COLUMNS}) "  # noqa: S608 - constant column list
    "VALUES (:pact_week_id, :user_id, :source, :target, :placed, :planned_at)"
).bindparams(*_PLAN_BINDS)
_UPDATE_PLAN = text(
    "UPDATE week_plans SET source = :source, target = :target, placed = :placed, "
    "planned_at = :planned_at WHERE pact_week_id = :pact_week_id AND user_id = :user_id"
).bindparams(*_PLAN_BINDS)

_SESSION_COLUMNS = (
    "id, pact_week_id, user_id, scheduled_day, slot_start_at, label, tags, status, "
    "rescheduled_from, created_at"
)
_SESSIONS = text(
    f"SELECT {_SESSION_COLUMNS} FROM planned_sessions WHERE pact_week_id = :week_id "  # noqa: S608 - constant column list
    "AND (CAST(:user_id AS uuid) IS NULL OR user_id = :user_id) ORDER BY slot_start_at, id"
).bindparams(bindparam("week_id", type_=Uuid()), bindparam("user_id", type_=Uuid()))
_SESSION = text(
    f"SELECT {_SESSION_COLUMNS} FROM planned_sessions WHERE id = :id"  # noqa: S608 - constant column list
).bindparams(bindparam("id", type_=Uuid()))
_INSERT_SESSION = text(
    f"INSERT INTO planned_sessions ({_SESSION_COLUMNS}) VALUES (:id, :pact_week_id, :user_id, "  # noqa: S608 - constant column list
    ":scheduled_day, :slot_start_at, :label, :tags, :status, :rescheduled_from, :created_at)"
).bindparams(
    bindparam("id", type_=Uuid()),
    bindparam("pact_week_id", type_=Uuid()),
    bindparam("user_id", type_=Uuid()),
    bindparam("scheduled_day", type_=Date()),
    bindparam("slot_start_at", type_=_TS),
    bindparam("tags", type_=ARRAY(Text())),
    bindparam("rescheduled_from", type_=_TS),
    bindparam("created_at", type_=_TS),
)
_DELETE_SESSIONS = text(
    "DELETE FROM planned_sessions WHERE pact_week_id = :week_id AND user_id = :user_id"
).bindparams(bindparam("week_id", type_=Uuid()), bindparam("user_id", type_=Uuid()))
_MOVE_SESSION = text(
    "UPDATE planned_sessions SET slot_start_at = :slot_start_at, scheduled_day = :scheduled_day, "
    "rescheduled_from = :rescheduled_from WHERE id = :id"
).bindparams(
    bindparam("id", type_=Uuid()),
    bindparam("slot_start_at", type_=_TS),
    bindparam("scheduled_day", type_=Date()),
    bindparam("rescheduled_from", type_=_TS),
)

_RESCHEDULE_COLUMNS = (
    "id, planned_session_id, requested_by, new_start_at, status, requested_at, responded_by, "
    "responded_at"
)
_RESCHEDULES = text(
    f"SELECT {_RESCHEDULE_COLUMNS} FROM reschedule_requests "  # noqa: S608 - constant column list
    "WHERE planned_session_id = ANY(:ids) ORDER BY requested_at, id"
).bindparams(bindparam("ids", type_=ARRAY(Uuid())))
_INSERT_RESCHEDULE = text(
    f"INSERT INTO reschedule_requests ({_RESCHEDULE_COLUMNS}) VALUES (:id, "  # noqa: S608 - constant column list
    ":planned_session_id, :requested_by, :new_start_at, :status, :requested_at, :responded_by, "
    ":responded_at)"
).bindparams(
    bindparam("id", type_=Uuid()),
    bindparam("planned_session_id", type_=Uuid()),
    bindparam("requested_by", type_=Uuid()),
    bindparam("new_start_at", type_=_TS),
    bindparam("requested_at", type_=_TS),
    bindparam("responded_by", type_=Uuid()),
    bindparam("responded_at", type_=_TS),
)
_ANSWER_RESCHEDULE = text(
    "UPDATE reschedule_requests SET status = :status, responded_by = :responded_by, "
    "responded_at = :responded_at WHERE id = :id"
).bindparams(
    bindparam("id", type_=Uuid()),
    bindparam("responded_by", type_=Uuid()),
    bindparam("responded_at", type_=_TS),
)


def _week(row: RowMapping) -> PactWeekRecord:
    return PactWeekRecord(
        id=row["id"],
        pact_id=row["pact_id"],
        week_start=row["week_start"],
        status=row["status"],
        locks_at=row["locks_at"],
        created_at=row["created_at"],
        locked_at=row["locked_at"],
    )


def _plan(row: RowMapping) -> WeekPlanRecord:
    return WeekPlanRecord(
        pact_week_id=row["pact_week_id"],
        user_id=row["user_id"],
        source=row["source"],
        target=int(row["target"]),
        placed=int(row["placed"]),
        planned_at=row["planned_at"],
    )


def _session(row: RowMapping) -> PlannedSessionRecord:
    return PlannedSessionRecord(
        id=row["id"],
        pact_week_id=row["pact_week_id"],
        user_id=row["user_id"],
        scheduled_day=row["scheduled_day"],
        slot_start_at=row["slot_start_at"],
        label=row["label"],
        tags=tuple(str(tag) for tag in row["tags"]),
        status=row["status"],
        created_at=row["created_at"],
        rescheduled_from=row["rescheduled_from"],
    )


def _reschedule(row: RowMapping) -> RescheduleRecord:
    return RescheduleRecord(
        id=row["id"],
        planned_session_id=row["planned_session_id"],
        requested_by=row["requested_by"],
        new_start_at=row["new_start_at"],
        status=row["status"],
        requested_at=row["requested_at"],
        responded_by=row["responded_by"],
        responded_at=row["responded_at"],
    )


class SqlPlanningStore:
    """Implements ``cotraining.app.ports.PlanningStore`` on the unit of work's connection."""

    def __init__(self, connection: AsyncConnection) -> None:
        self._connection = connection

    async def _planning_pact(self, row: RowMapping) -> PlanningPact:
        members = (await self._connection.execute(_MEMBERS, {"pact_id": row["id"]})).mappings()
        return PlanningPact(
            id=row["id"],
            status=row["status"],
            timezone=row["timezone"],
            starts_on=row["starts_on"],
            ends_at=row["ends_at"],
            members=tuple(
                PlanningMember(
                    id=m["user_id"],
                    weekly_target=m["weekly_target"],
                    display_name=m["display_name"],
                    timezone=m["timezone"],
                    locale=m["locale"],
                )
                for m in members.all()
            ),
        )

    async def pact(self, pact_id: UUID) -> PlanningPact | None:
        row = (await self._connection.execute(_PACT, {"id": pact_id})).mappings().first()
        return None if row is None else await self._planning_pact(row)

    async def active_pacts(self) -> Sequence[PlanningPact]:
        rows = (await self._connection.execute(_ACTIVE)).mappings().all()
        return [await self._planning_pact(row) for row in rows]

    async def ensure_week(self, week: PactWeekRecord) -> PactWeekRecord:
        await self._connection.execute(
            _INSERT_WEEK,
            {
                "id": week.id,
                "pact_id": week.pact_id,
                "week_start": week.week_start,
                "status": week.status,
                "locks_at": week.locks_at,
                "locked_at": week.locked_at,
                "created_at": week.created_at,
            },
        )
        stored = await self.week(week.pact_id, week.week_start)
        if stored is None:  # pragma: no cover - the insert or a concurrent one wrote the row
            raise RuntimeError("pact_weeks row missing after insert")
        return stored

    async def lock_week(self, week_id: UUID) -> PactWeekRecord | None:
        row = (await self._connection.execute(_LOCK_WEEK, {"id": week_id})).mappings().first()
        return None if row is None else _week(row)

    async def week(self, pact_id: UUID, week_start: date) -> PactWeekRecord | None:
        params = {"pact_id": pact_id, "week_start": week_start}
        row = (await self._connection.execute(_WEEK, params)).mappings().first()
        return None if row is None else _week(row)

    async def get_week(self, week_id: UUID) -> PactWeekRecord | None:
        row = (await self._connection.execute(_GET_WEEK, {"id": week_id})).mappings().first()
        return None if row is None else _week(row)

    async def set_week_status(self, week_id: UUID, status: str, locked_at: datetime) -> None:
        await self._connection.execute(
            _SET_WEEK_STATUS, {"id": week_id, "status": status, "locked_at": locked_at}
        )

    async def week_plans(self, week_id: UUID) -> Sequence[WeekPlanRecord]:
        rows = (await self._connection.execute(_PLANS, {"id": week_id})).mappings().all()
        return [_plan(row) for row in rows]

    def _plan_params(self, plan: WeekPlanRecord) -> dict[str, object]:
        return {
            "pact_week_id": plan.pact_week_id,
            "user_id": plan.user_id,
            "source": plan.source,
            "target": plan.target,
            "placed": plan.placed,
            "planned_at": plan.planned_at,
        }

    async def insert_week_plan(self, plan: WeekPlanRecord) -> None:
        await self._connection.execute(_INSERT_PLAN, self._plan_params(plan))

    async def update_week_plan(self, plan: WeekPlanRecord) -> None:
        await self._connection.execute(_UPDATE_PLAN, self._plan_params(plan))

    async def sessions(
        self, week_id: UUID, user_id: UUID | None = None
    ) -> Sequence[PlannedSessionRecord]:
        params = {"week_id": week_id, "user_id": user_id}
        rows = (await self._connection.execute(_SESSIONS, params)).mappings().all()
        return [_session(row) for row in rows]

    async def insert_session(self, session: PlannedSessionRecord) -> None:
        await self._connection.execute(
            _INSERT_SESSION,
            {
                "id": session.id,
                "pact_week_id": session.pact_week_id,
                "user_id": session.user_id,
                "scheduled_day": session.scheduled_day,
                "slot_start_at": session.slot_start_at,
                "label": session.label,
                "tags": list(session.tags),
                "status": session.status,
                "rescheduled_from": session.rescheduled_from,
                "created_at": session.created_at,
            },
        )

    async def delete_sessions(self, week_id: UUID, user_id: UUID) -> int:
        result = await self._connection.execute(
            _DELETE_SESSIONS, {"week_id": week_id, "user_id": user_id}
        )
        return int(result.rowcount)

    async def session(self, session_id: UUID) -> PlannedSessionRecord | None:
        row = (await self._connection.execute(_SESSION, {"id": session_id})).mappings().first()
        return None if row is None else _session(row)

    async def move_session(
        self,
        session_id: UUID,
        slot_start_at: datetime,
        scheduled_day: date,
        rescheduled_from: datetime,
    ) -> None:
        await self._connection.execute(
            _MOVE_SESSION,
            {
                "id": session_id,
                "slot_start_at": slot_start_at,
                "scheduled_day": scheduled_day,
                "rescheduled_from": rescheduled_from,
            },
        )

    async def reschedules(self, session_ids: Sequence[UUID]) -> Sequence[RescheduleRecord]:
        if not session_ids:
            return []
        params = {"ids": list(session_ids)}
        rows = (await self._connection.execute(_RESCHEDULES, params)).mappings().all()
        return [_reschedule(row) for row in rows]

    async def insert_reschedule(self, request: RescheduleRecord) -> None:
        await self._connection.execute(
            _INSERT_RESCHEDULE,
            {
                "id": request.id,
                "planned_session_id": request.planned_session_id,
                "requested_by": request.requested_by,
                "new_start_at": request.new_start_at,
                "status": request.status,
                "requested_at": request.requested_at,
                "responded_by": request.responded_by,
                "responded_at": request.responded_at,
            },
        )

    async def answer_reschedule(
        self, request_id: UUID, status: str, responded_by: UUID, responded_at: datetime
    ) -> None:
        await self._connection.execute(
            _ANSWER_RESCHEDULE,
            {
                "id": request_id,
                "status": status,
                "responded_by": responded_by,
                "responded_at": responded_at,
            },
        )
