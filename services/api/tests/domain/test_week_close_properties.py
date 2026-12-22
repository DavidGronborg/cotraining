"""Property-based tests for the AC-5.7 invariants (E5-6), over generated event sequences replayed
through the landed planned-session, snap-moment and pact-week machines. Synthetic ids and
instants only.

Hypothesis's ``settings`` is imported as ``hsettings``: ``settings`` here is the domain's.
Every property runs derandomized, so the chain is reproducible.
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from datetime import date, datetime, timedelta

from hypothesis import event, example, given
from hypothesis import settings as hsettings
from hypothesis import strategies as st

from cotraining.domain.pact_week import PactWeekState, WeekOutcome, WeekStatus
from cotraining.domain.planned_session import (
    Dispute,
    End,
    ExpireDispute,
    MarkMissed,
    PlannedSessionState,
    Rescue,
    SessionCommand,
    SessionStatus,
    Start,
    decide,
)
from cotraining.domain.snap_moment import TERMINAL as MOMENT_TERMINAL
from cotraining.domain.snap_moment import (
    Capture,
    CaptureFailed,
    ExpireWindow,
    MarkNotReached,
    MomentCaptured,
    MomentCommand,
    MomentCommandKind,
    MomentMissed,
    MomentStatus,
    SecretInstant,
    SnapMomentState,
    Trigger,
)
from cotraining.domain.snap_moment import decide as decide_moment
from cotraining.domain.state_machine import Decision, RefusalReason, Refused, Transitioned
from cotraining.domain.streak import fold_streak, next_streak
from cotraining.domain.verdict import auto_verdict, snap_counts_consistent, verdict_due
from cotraining.domain.week_close import (
    MemberTally,
    close_week,
    rescue_available,
    validate_tallies,
    week_outcome,
)
from cotraining.settings import Settings
from tests.domain.machine_samples import BASE, REPROOF_LIMIT, SETTINGS, A, B

PROFILE = hsettings(max_examples=200, deadline=None, derandomize=True)
MEMBERS = (A, B)
TARGETS = st.integers(SETTINGS.weekly_target_range.min, SETTINGS.weekly_target_range.max)
SLOT = st.sampled_from(["verified", "missed", "submitted", "disputed", "due"])
WEEK_END = BASE + timedelta(days=7)
RESCUE_MINUTES = st.integers(0, 2 * SETTINGS.rescue_window_hours * 60)


def _due(member: str, partner: str, index: int, day_offset: int) -> PlannedSessionState:
    due_at = BASE + timedelta(days=day_offset)
    return PlannedSessionState(
        session_id=f"session-{member}-{index}",
        owner_id=member,
        partner_id=partner,
        status=SessionStatus.DUE,
        due_at=due_at,
        day_ends_at=due_at + timedelta(hours=17),
    )


def _ok(state: PlannedSessionState, command: SessionCommand) -> PlannedSessionState:
    result = decide(state, command, SETTINGS, reproof_limit=REPROOF_LIMIT)
    assert isinstance(result, Transitioned), result
    return result.state


def _play_slot(state: PlannedSessionState, kind: str) -> PlannedSessionState:
    """Drive one due session to the slot's outcome through the real machine."""
    if kind == "due":
        return state
    if kind == "missed":
        return _ok(state, MarkMissed(at=state.day_ends_at))
    started = state.due_at
    ended = started + timedelta(minutes=SETTINGS.session_min_minutes)
    state = _ok(_ok(state, Start(consent=True, at=started)), End(at=ended))
    if kind == "verified":
        assert state.ended_at is not None
        result = auto_verdict(
            state,
            state.ended_at + timedelta(hours=SETTINGS.verify_timeout_hours),
            SETTINGS,
            reproof_limit=REPROOF_LIMIT,
        )
        assert isinstance(result, Transitioned)
        return result.state
    if kind == "disputed":
        return _ok(state, Dispute(actor_id=state.partner_id, reason="synthetic reason", at=ended))
    return state


def _assert_second_run_is_a_noop[S, E](first: Decision[S, E], second: Decision[S, E]) -> None:
    """A job step run twice: the second run is refused, keeps the state and emits nothing; a
    refused first run is repeated exactly (AC-5.7, AC-X3)."""
    assert isinstance(second, Refused)
    assert second.state == first.state
    if isinstance(first, Refused):
        assert second == first
    else:
        assert len(first.events) == 1
        assert second.reason is RefusalReason.TERMINAL_STATE


@dataclass(frozen=True, slots=True, kw_only=True)
class Replay:
    sessions: tuple[PlannedSessionState, ...]
    accepted_rescues: int


def _replay(
    slots: dict[str, list[str]],
    attempts: list[tuple[int, int]],
    settings: Settings,
) -> Replay:
    sessions: list[PlannedSessionState] = []
    for owner in MEMBERS:
        partner = B if owner == A else A
        for i, kind in enumerate(slots[owner]):
            sessions.append(_play_slot(_due(owner, partner, i, i), kind))
    used = 0
    for pick, minutes in attempts:
        missed = [i for i, s in enumerate(sessions) if s.status is SessionStatus.MISSED]
        if not missed:
            break
        i = missed[pick % len(missed)]
        target = sessions[i]
        assert target.missed_at is not None
        result = decide(
            target,
            Rescue(
                rescue_available=rescue_available(used, settings),
                at=target.missed_at + timedelta(minutes=minutes),
            ),
            settings,
            reproof_limit=REPROOF_LIMIT,
        )
        if isinstance(result, Transitioned):
            used += 1
            sessions[i] = result.state
    return Replay(sessions=tuple(sessions), accepted_rescues=used)


def _tallies(
    sessions: tuple[PlannedSessionState, ...], targets: dict[str, int]
) -> list[MemberTally]:
    return [
        MemberTally(
            member_id=m,
            target=targets[m],
            verified=sum(
                1 for s in sessions if s.owner_id == m and s.status is SessionStatus.VERIFIED
            ),
            rescued=sum(
                1 for s in sessions if s.owner_id == m and s.status is SessionStatus.RESCUED
            ),
        )
        for m in MEMBERS
    ]


member_slots = st.fixed_dictionaries({m: st.lists(SLOT, max_size=6) for m in MEMBERS})
member_targets = st.fixed_dictionaries({m: TARGETS for m in MEMBERS})
rescue_attempts = st.lists(st.tuples(st.integers(0, 11), RESCUE_MINUTES), max_size=5)


# 1. success iff every member's verified plus rescued meets target ---


@PROFILE
@given(
    targets=member_targets,
    verified=st.fixed_dictionaries({m: st.integers(0, 7) for m in MEMBERS}),
    rescuer=st.sampled_from([None, *MEMBERS]),
)
def test_success_iff_every_member_meets_target(
    targets: dict[str, int], verified: dict[str, int], rescuer: str | None
) -> None:
    tallies = [
        MemberTally(
            member_id=m,
            target=targets[m],
            verified=verified[m],
            rescued=1 if m == rescuer else 0,
        )
        for m in MEMBERS
    ]
    expected = all(t.verified + t.rescued >= t.target for t in tallies)
    assert (week_outcome(tallies, SETTINGS) is WeekOutcome.SUCCEEDED) is expected


# 2. at most rescues_per_week rescues, over replayed sequences ---


@PROFILE
@given(
    slots=member_slots,
    targets=member_targets,
    attempts=rescue_attempts,
    rescues_per_week=st.integers(0, 3),
)
def test_a_replayed_week_never_exceeds_its_rescues(
    slots: dict[str, list[str]],
    targets: dict[str, int],
    attempts: list[tuple[int, int]],
    rescues_per_week: int,
) -> None:
    settings = replace(SETTINGS, rescues_per_week=rescues_per_week)
    replay = _replay(slots, attempts, settings)
    rescued = sum(1 for s in replay.sessions if s.status is SessionStatus.RESCUED)
    assert replay.accepted_rescues == rescued
    assert rescued <= settings.rescues_per_week
    tallies = _tallies(replay.sessions, targets)
    validate_tallies(tallies, settings)
    expected = all(t.total >= t.target for t in tallies)
    assert (week_outcome(tallies, settings) is WeekOutcome.SUCCEEDED) is expected


# 3. every job step is idempotent when run twice: close_week, auto_verdict, MarkMissed and
# ExpireDispute here; the snap-moment steps ExpireWindow and MarkNotReached in property 5 ---


def _locked_week() -> PactWeekState:
    return PactWeekState(
        pact_id="pact-demo-1",
        week_start=date(2026, 3, 2),
        status=WeekStatus.LOCKED,
        locks_at=BASE - timedelta(hours=11),
    )


@PROFILE
@given(
    slots=member_slots,
    targets=member_targets,
    attempts=rescue_attempts,
    now_minutes=st.integers(-48 * 60, 96 * 60),
    deadline_minutes=st.lists(st.integers(-24 * 60, 48 * 60), max_size=2),
)
def test_week_close_twice_changes_nothing_the_second_time(
    slots: dict[str, list[str]],
    targets: dict[str, int],
    attempts: list[tuple[int, int]],
    now_minutes: int,
    deadline_minutes: list[int],
) -> None:
    replay = _replay(slots, attempts, SETTINGS)
    tallies = _tallies(replay.sessions, targets)
    now = WEEK_END + timedelta(minutes=now_minutes)
    deadlines = [WEEK_END + timedelta(minutes=m) for m in deadline_minutes]
    state = _locked_week()

    def close(s: PactWeekState) -> object:
        return close_week(
            s, tallies, now=now, week_end_at=WEEK_END, rescue_deadlines=deadlines, settings=SETTINGS
        )

    first = close(state)
    ready = max([WEEK_END, *deadlines])
    if now < ready:
        assert isinstance(first, Refused)
        assert first.state == state
        assert close(first.state) == first
        return
    assert isinstance(first, Transitioned)
    assert len(first.events) == 1
    second = close(first.state)
    assert isinstance(second, Refused)
    assert second.state == first.state


@PROFILE
@given(ended_minutes=st.integers(0, 600), now_minutes=st.integers(-48 * 60, 96 * 60))
def test_auto_verdict_twice_changes_nothing_the_second_time(
    ended_minutes: int, now_minutes: int
) -> None:
    session = _due(A, B, 0, 0)
    started = session.due_at
    submitted = _ok(
        _ok(session, Start(consent=True, at=started)),
        End(at=started + timedelta(minutes=SETTINGS.session_min_minutes + ended_minutes)),
    )
    assert submitted.ended_at is not None
    now = submitted.ended_at + timedelta(minutes=now_minutes)
    first = auto_verdict(submitted, now, SETTINGS, reproof_limit=REPROOF_LIMIT)
    second = auto_verdict(first.state, now, SETTINGS, reproof_limit=REPROOF_LIMIT)
    assert isinstance(second, Refused)
    assert second.state == first.state
    if isinstance(first, Refused):
        assert second == first


@PROFILE
@given(
    slots=member_slots,
    attempts=rescue_attempts,
    offset_minutes=st.integers(-12 * 60, 12 * 60),
)
def test_session_job_steps_twice_change_nothing_the_second_time(
    slots: dict[str, list[str]],
    attempts: list[tuple[int, int]],
    offset_minutes: int,
) -> None:
    replay = _replay(slots, attempts, SETTINGS)
    for session in replay.sessions:
        at = session.day_ends_at + timedelta(minutes=offset_minutes)
        job_steps: tuple[SessionCommand, ...] = (MarkMissed(at=at), ExpireDispute(at=at))
        for command in job_steps:
            first = decide(session, command, SETTINGS, reproof_limit=REPROOF_LIMIT)
            second = decide(first.state, command, SETTINGS, reproof_limit=REPROOF_LIMIT)
            event(f"{command.kind} on {session.status}: {type(first).__name__}")
            _assert_second_run_is_a_noop(first, second)


# 4. the streak is +1 on success and 0 on failure ---


@PROFILE
@given(outcomes=st.lists(st.sampled_from(list(WeekOutcome)), max_size=60))
def test_the_streak_counts_trailing_successes(outcomes: list[WeekOutcome]) -> None:
    trailing = 0
    for outcome in reversed(outcomes):
        if outcome is not WeekOutcome.SUCCEEDED:
            break
        trailing += 1
    assert fold_streak(outcomes) == trailing
    count = 0
    for outcome in outcomes:
        after = next_streak(count, outcome)
        assert after == (count + 1 if outcome is WeekOutcome.SUCCEEDED else 0)
        count = after


# 5. missed_count plus snap_count equals drawn, over replayed snap-moment sequences, including
# none drawn (D8) ---

MOMENT_COMMANDS: dict[MomentCommandKind, type[MomentCommand]] = {
    MomentCommandKind.TRIGGER: Trigger,
    MomentCommandKind.CAPTURE: Capture,
    MomentCommandKind.CAPTURE_FAILED: CaptureFailed,
    MomentCommandKind.EXPIRE_WINDOW: ExpireWindow,
    MomentCommandKind.MARK_NOT_REACHED: MarkNotReached,
}
moment_step = st.tuples(
    st.sampled_from(list(MomentCommandKind)),
    st.integers(-60, 3 * SETTINGS.snap_window_seconds),
)
# One generated command script per drawn moment; an empty list is a session with no moment drawn,
# the manual check-in of cotraining-D8.
moment_scripts = st.lists(st.lists(moment_step, max_size=5), max_size=6)
SESSION_ENDS = BASE + timedelta(hours=1)


def _moment(index: int) -> SnapMomentState:
    return SnapMomentState(
        moment_id=f"moment-demo-{index}",
        session_id="session-demo-1",
        status=MomentStatus.SCHEDULED,
        fire_at=SecretInstant(BASE + timedelta(minutes=5 * (index + 1))),
    )


@PROFILE
@example(scripts=[])
@given(scripts=moment_scripts)
def test_drawn_moments_end_captured_or_missed_exactly_once(
    scripts: list[list[tuple[MomentCommandKind, int]]],
) -> None:
    drawn = len(scripts)
    emitted: list[object] = []
    for index, script in enumerate(scripts):
        state = _moment(index)
        fire_at = state.fire_at.reveal()
        for kind, offset_seconds in script:
            command = MOMENT_COMMANDS[kind](at=fire_at + timedelta(seconds=offset_seconds))
            result = decide_moment(state, command, SETTINGS)
            if isinstance(result, Refused):
                assert result.state == state
            else:
                emitted.extend(result.events)
            state = result.state
        # The session ends: the job marks a scheduled moment not reached and expires an open
        # window. Each job step runs twice; the second run changes nothing.
        closes_at = max(SESSION_ENDS, state.window_ends_at or SESSION_ENDS)
        job_steps: tuple[MomentCommand, ...] = (
            MarkNotReached(at=closes_at),
            ExpireWindow(at=closes_at),
        )
        for job_step in job_steps:
            first = decide_moment(state, job_step, SETTINGS)
            second = decide_moment(first.state, job_step, SETTINGS)
            _assert_second_run_is_a_noop(first, second)
            if isinstance(first, Transitioned):
                emitted.extend(first.events)
            state = first.state
        assert state.status in MOMENT_TERMINAL
        event(f"moment ends {state.status}")
    snap_count = sum(1 for e in emitted if isinstance(e, MomentCaptured))
    missed_count = sum(1 for e in emitted if isinstance(e, MomentMissed))
    event(f"drawn={drawn}")
    assert snap_counts_consistent(snap_count=snap_count, missed_count=missed_count, drawn=drawn)


# 6. verdict_due agrees with the machine on the verify boundary (F-M4) ---


@PROFILE
@given(ended_minutes=st.integers(0, 600), now_offset_us=st.integers(-(10**11), 10**11))
def test_verdict_due_iff_the_machine_auto_approves(ended_minutes: int, now_offset_us: int) -> None:
    session = _due(A, B, 0, 0)
    started = session.due_at
    submitted = _ok(
        _ok(session, Start(consent=True, at=started)),
        End(at=started + timedelta(minutes=SETTINGS.session_min_minutes + ended_minutes)),
    )
    assert submitted.ended_at is not None
    deadline = submitted.ended_at + timedelta(hours=SETTINGS.verify_timeout_hours)
    now: datetime = deadline + timedelta(microseconds=now_offset_us)
    due = verdict_due(submitted, now, SETTINGS)
    result = auto_verdict(submitted, now, SETTINGS, reproof_limit=REPROOF_LIMIT)
    assert due is isinstance(result, Transitioned)
