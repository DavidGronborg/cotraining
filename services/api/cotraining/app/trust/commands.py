"""Reports and the admin queue (W10, wp9-report-block-admin; AC-9.1, ARCHITECTURE 6).

``ReportService.file`` is a member's report on a target they can reach: ``profile`` is the other
current member of a pact the reporter is a current member of, or a person the reporter blocked or
who blocked the reporter (a ``blocks`` row in either direction: review F-M2, W11b decision 1),
``session`` a partner's session the reporter may see and that
has a check-in (``started_at`` set), including one from a pact the reporter left by blocking its
owner (W10 decision 19). Anything else answers one 404 (AC-X7). A report carries a reason code and
never free text; it lands in the admin queue with its 24-hour review target (``due_at``). A
second report by the same reporter on the same open target with the same reason writes nothing
and returns the first one's receipt; another reason is its own report (W10 decision 3). No outbox
row: nobody is pushed (D6).

``AdminService`` is the admin queue behind the admin claim: list, read, close with an outcome, and
place or release a legal hold on the report's target. Each command writes one event; payloads
carry ids and codes only.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import replace
from uuid import UUID

from cotraining.app.events import JsonValue, NewEvent, run_command
from cotraining.app.ports import (
    Clock,
    IdSource,
    LegalHoldRecord,
    ReportRecord,
    UnitOfWork,
)
from cotraining.app.trust.model import (
    AdminReportView,
    ReportNotFound,
    ReportReceipt,
    ReportTargetNotFound,
    TrustCode,
    TrustConflict,
)
from cotraining.domain.pact_week import WeekStatus
from cotraining.domain.trust import (
    HoldSubjectKind,
    ReportOutcome,
    ReportReason,
    ReportStatus,
    ReportTargetKind,
    due_at,
    is_overdue,
)
from cotraining.settings import Settings

REPORT_FILED = "report_filed"
REPORT_CLOSED = "report_closed"
LEGAL_HOLD_PLACED = "legal_hold_placed"
LEGAL_HOLD_RELEASED = "legal_hold_released"


class _Duplicate(Exception):
    """Raised inside the handler when the reporter already has an open report on the target."""


def _event(
    kind: str, pact_id: UUID | None, actor_id: UUID, report_id: UUID, **payload: JsonValue
) -> NewEvent:
    body: dict[str, JsonValue] = {"report_id": str(report_id), "user_id": str(actor_id)}
    if pact_id is not None:
        body["pact_id"] = str(pact_id)
    body.update(payload)
    return NewEvent(type=kind, pact_id=pact_id, actor_id=actor_id, payload=body)


async def _profile_pact(uow: UnitOfWork, reporter_id: UUID, target_id: UUID) -> UUID:
    """The pact through which ``target_id`` is the reporter's current partner, the pact the
    reporter's block on ``target_id`` ended, or the pact the target's block on the reporter ended
    (W11b decision 1), in that order; 404 otherwise.

    A block ends the blocker's membership, so without the last two paths a member who blocks first
    could never report the person they blocked (review F-M2), and the blocked person could never
    report the blocker. A ``blocks`` row in either direction is the evidence that the two were
    partners; it names the pact the report belongs to. Without one, a stranger, an unknown id and
    a member who left without a block answer the same 404."""
    if target_id == reporter_id:
        raise ReportTargetNotFound
    for pact in await uow.pacts.list_pacts_for(reporter_id):
        if await uow.pacts.find_membership(pact.id, target_id) is not None:
            return pact.id
    block = await uow.trust.find_block(reporter_id, target_id)
    if block is not None:
        return block.pact_id
    reverse = await uow.trust.find_block(target_id, reporter_id)
    if reverse is not None:
        return reverse.pact_id
    raise ReportTargetNotFound


async def _blocked_from_pact(
    uow: UnitOfWork, reporter_id: UUID, owner_id: UUID, pact_id: UUID
) -> bool:
    """Whether the reporter blocked ``owner_id`` and was a member of ``pact_id`` (current or
    left): the block ended the reporter's membership, not their claim to report (decision 19)."""
    if await uow.trust.find_block(reporter_id, owner_id) is None:
        return False
    return any(m.user_id == reporter_id for m in await uow.pacts.members(pact_id))


async def _session_pact(uow: UnitOfWork, reporter_id: UUID, session_id: UUID) -> UUID:
    """The pact of a partner's checked-in session the reporter may see; 404 otherwise.

    The rule of ``PlanningService`` (a partner's session once its week has locked, W6), narrowed
    to the partner's sessions with a check-in: a report is about what the partner submitted. A
    reporter who blocked the session's owner is no longer a current member of the pacts the block
    ended, so a member row in the session's pact plus their block on its owner stands in for the
    current membership (block then report, W10 decision 19); a member who left without blocking
    gets the same 404 as a stranger."""
    store = uow.planning
    session = await store.session(session_id)
    week = None if session is None else await store.get_week(session.pact_week_id)
    pact = None if week is None else await store.pact(week.pact_id)
    if (
        session is None
        or week is None
        or pact is None
        or session.user_id == reporter_id
        or week.status == WeekStatus.PLANNING.value
        or session.started_at is None
    ):
        raise ReportTargetNotFound
    if pact.member(reporter_id) is None and not await _blocked_from_pact(
        uow, reporter_id, session.user_id, pact.id
    ):
        raise ReportTargetNotFound
    return pact.id


class ReportService:
    """A member files a report (AC-9.1)."""

    def __init__(
        self,
        *,
        uow_factory: Callable[[], UnitOfWork],
        clock: Clock,
        ids: IdSource,
        settings: Settings,
    ) -> None:
        self._uow_factory = uow_factory
        self._clock = clock
        self._ids = ids
        self._settings = settings

    async def file(
        self,
        user_id: UUID,
        target_kind: ReportTargetKind,
        target_id: UUID,
        reason: ReportReason,
    ) -> ReportReceipt:
        """Report ``target_id``: one row in the admin queue and one ``report_filed`` event.

        A duplicate (the same reporter, target and reason already open) answers the open
        report's receipt, also when this call lost the insert race to it. When that open report
        closed before it could be read back, the report is filed after all, in a second pass. That
        pass is the last: a duplicate that loses again to a report that closed again answers 404
        (``ReportTargetNotFound``; W10 decision 20, corrected in W11b decision 2)."""
        report_id = self._ids.new_id()

        async def handler(uow: UnitOfWork) -> tuple[ReportReceipt, NewEvent]:
            now = self._clock.now()
            if target_kind is ReportTargetKind.PROFILE:
                pact_id = await _profile_pact(uow, user_id, target_id)
            else:
                pact_id = await _session_pact(uow, user_id, target_id)
            if await uow.trust.find_open_report(
                user_id, target_kind.value, target_id, reason.value
            ):
                raise _Duplicate
            record = ReportRecord(
                id=report_id,
                reporter_id=user_id,
                target_kind=target_kind.value,
                target_id=target_id,
                pact_id=pact_id,
                reason=reason.value,
                status=ReportStatus.OPEN.value,
                created_at=now,
                due_at=due_at(now, self._settings),
            )
            if not await uow.trust.insert_report(record):
                raise _Duplicate  # lost a race with the same reporter's concurrent report
            event = _event(
                REPORT_FILED,
                pact_id,
                user_id,
                report_id,
                target_kind=target_kind.value,
                target_id=str(target_id),
                reason=reason.value,
            )
            return ReportReceipt(id=report_id), event

        async def attempt() -> ReportReceipt | None:
            """The receipt of this pass, or ``None`` when the duplicate it met has closed."""
            try:
                receipt, _ = await run_command(self._uow_factory, self._clock, handler)
            except _Duplicate:
                async with self._uow_factory() as uow:
                    found = await uow.trust.find_open_report(
                        user_id, target_kind.value, target_id, reason.value
                    )
                return None if found is None else ReportReceipt(id=found.id)
            return receipt

        receipt = await attempt()
        if receipt is None:  # the open report closed in between: file this one after all
            receipt = await attempt()
        if receipt is None:  # lost twice, to reports that closed: bounded, never a loop
            raise ReportTargetNotFound
        return receipt


def _view(report: ReportRecord, held: set[tuple[str, UUID]], clock: Clock) -> AdminReportView:
    open_ = report.status == ReportStatus.OPEN.value
    return AdminReportView(
        id=report.id,
        target_kind=report.target_kind,
        target_id=report.target_id,
        pact_id=report.pact_id,
        reason=report.reason,
        status=report.status,
        created_at=report.created_at,
        due_at=report.due_at,
        overdue=open_ and is_overdue(report.due_at, clock.now()),
        on_hold=(HoldSubjectKind.REPORT_TARGET.value, report.target_id) in held,
        closed_at=report.closed_at,
        outcome=report.outcome,
    )


def _held(holds: Sequence[LegalHoldRecord]) -> set[tuple[str, UUID]]:
    return {(h.subject_kind, h.subject_id) for h in holds}


class AdminService:
    """The admin queue (ARCHITECTURE 6): metadata only, every command one event."""

    def __init__(
        self,
        *,
        uow_factory: Callable[[], UnitOfWork],
        clock: Clock,
        ids: IdSource,
        settings: Settings,
    ) -> None:
        self._uow_factory = uow_factory
        self._clock = clock
        self._ids = ids
        self._settings = settings

    async def queue(self) -> list[AdminReportView]:
        """Open reports first, oldest due first, then closed ones, newest first."""
        async with self._uow_factory() as uow:
            reports = await uow.trust.queue()
            held = _held(await uow.trust.active_holds())
        return [_view(r, held, self._clock) for r in reports]

    async def get(self, report_id: UUID) -> AdminReportView:
        async with self._uow_factory() as uow:
            report = await uow.trust.report(report_id)
            if report is None:
                raise ReportNotFound
            held = _held(await uow.trust.active_holds())
        return _view(report, held, self._clock)

    async def close(
        self, admin_id: UUID, report_id: UUID, outcome: ReportOutcome
    ) -> AdminReportView:
        """Close an open report with an outcome; a closed one answers 409 ``report_closed``."""

        async def handler(uow: UnitOfWork) -> tuple[None, NewEvent]:
            now = self._clock.now()
            report = await uow.trust.lock_report(report_id)
            if report is None:
                raise ReportNotFound
            if report.status != ReportStatus.OPEN.value:
                raise TrustConflict(TrustCode.REPORT_CLOSED.value)
            await uow.trust.close_report(
                replace(
                    report,
                    status=ReportStatus.CLOSED.value,
                    closed_at=now,
                    closed_by=admin_id,
                    outcome=outcome.value,
                )
            )
            event = _event(
                REPORT_CLOSED, report.pact_id, admin_id, report_id, outcome=outcome.value
            )
            return None, event

        await run_command(self._uow_factory, self._clock, handler)
        return await self.get(report_id)

    async def place_hold(self, admin_id: UUID, report_id: UUID) -> AdminReportView:
        """Freeze the report's target (ARCHITECTURE 6: "the freeze is an event").

        A closed report may be held too, and this is deliberate (W10 decision 20): the hold
        preserves evidence keyed by the target, not by the report's status (decision 11), and a
        legal request can arrive after the review has closed the report."""
        hold_id = self._ids.new_id()
        kind = HoldSubjectKind.REPORT_TARGET.value

        async def handler(uow: UnitOfWork) -> tuple[None, NewEvent]:
            now = self._clock.now()
            report = await uow.trust.lock_report(report_id)
            if report is None:
                raise ReportNotFound
            hold = LegalHoldRecord(
                id=hold_id,
                report_id=report_id,
                subject_kind=kind,
                subject_id=report.target_id,
                placed_by=admin_id,
                placed_at=now,
            )
            if not await uow.trust.insert_hold(hold):
                raise TrustConflict(TrustCode.HOLD_ACTIVE.value)
            event = _event(
                LEGAL_HOLD_PLACED,
                report.pact_id,
                admin_id,
                report_id,
                hold_id=str(hold_id),
                subject_kind=kind,
                subject_id=str(report.target_id),
            )
            return None, event

        await run_command(self._uow_factory, self._clock, handler)
        return await self.get(report_id)

    async def release_hold(self, admin_id: UUID, report_id: UUID) -> AdminReportView:
        """Release the active hold on the report's target; none answers 409 ``no_hold``."""
        kind = HoldSubjectKind.REPORT_TARGET.value

        async def handler(uow: UnitOfWork) -> tuple[None, NewEvent]:
            now = self._clock.now()
            report = await uow.trust.lock_report(report_id)
            if report is None:
                raise ReportNotFound
            hold = await uow.trust.active_hold(kind, report.target_id)
            if hold is None:
                raise TrustConflict(TrustCode.NO_HOLD.value)
            await uow.trust.release_hold(replace(hold, released_at=now, released_by=admin_id))
            event = _event(
                LEGAL_HOLD_RELEASED,
                report.pact_id,
                admin_id,
                report_id,
                hold_id=str(hold.id),
                subject_kind=kind,
                subject_id=str(report.target_id),
            )
            return None, event

        await run_command(self._uow_factory, self._clock, handler)
        return await self.get(report_id)
