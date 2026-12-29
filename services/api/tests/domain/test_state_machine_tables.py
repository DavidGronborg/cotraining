"""The exhaustive transition-table test for the five domain machines (SPEC AC-2.6, AC-X2, AC-X3).

Every ``(status, command kind)`` pair of every machine is declared exactly once, as an ``Allow``
or a ``Deny``; a declared refusal refuses with its reason, keeps the state and emits nothing; a
declared transition with sample inputs emits exactly one event. A seeded random walk checks the
same invariants along reachable paths.
"""

from __future__ import annotations

from dataclasses import replace
from datetime import timedelta
from itertools import product
from typing import Any

import pytest

from cotraining.domain.state_machine import Allow, Deny, Refused, Transitioned
from tests.domain.machine_samples import MACHINES, MachineCase
from tests.fakes import SeededRandom

PAIRS = [
    (machine, status, kind)
    for machine in MACHINES
    for status, kind in product(machine.statuses, machine.kinds)
]


@pytest.mark.parametrize("machine", MACHINES, ids=[m.name for m in MACHINES])
def test_table_is_complete(machine: MachineCase) -> None:
    declared = set(machine.rules)
    expected = set(product(machine.statuses, machine.kinds))
    assert declared - expected == set(), "pairs outside the machine's enums"
    assert expected - declared == set(), "undeclared (status, command) pairs"
    assert all(isinstance(rule, Allow | Deny) for rule in machine.rules.values())


# The expected tables, written out by hand from SPEC 6A, BRIEF:252-259 and the W2 decisions, so a
# changed rule fails here even when the module's own RULES would agree with itself (review F-m4).
# "A:<status>" is a declared transition and the status the sample command reaches from the sample
# state (machine_samples.py; other branches are the per-machine tests'); "-" is
# illegal_transition, "T" is terminal_state; any other cell is the refusal reason's value. The
# pair test and the walk take every expectation from here, never from a module's RULES (review
# F-m9, F-m10).
PINNED: dict[str, tuple[tuple[str, ...], dict[str, tuple[str, ...]]]] = {
    "pact": (
        ("sign", "request_pause", "consent_pause", "resume", "complete", "leave", "renew"),
        {
            "pending": ("A:pending", "-", "-", "-", "-", "A:ended", "-"),
            "active": (
                "already_signed",
                "A:active",
                "A:paused",
                "-",
                "A:completed",
                "A:ended",
                "-",
            ),
            "paused": ("-", "-", "-", "A:active", "-", "A:ended", "-"),
            "completed": ("T", "T", "T", "T", "T", "T", "A:completed"),
            "ended": ("T", "T", "T", "T", "T", "T", "A:ended"),
        },
    ),
    "pact_week": (
        ("lock", "close"),
        {
            "planning": ("A:locked", "-"),
            "locked": ("-", "A:succeeded"),
            "succeeded": ("T", "T"),
            "failed": ("T", "T"),
        },
    ),
    "planned_session": (
        (
            "become_due",
            "start",
            "end",
            "approve",
            "auto_approve",
            "dispute",
            "expire_dispute",
            "mark_missed",
            "rescue",
            "end_for_pact",
        ),
        {
            "planned": ("A:due", "-", "-", "-", "-", "-", "-", "-", "-", "-"),
            "due": ("-", "A:live", "-", "-", "-", "-", "-", "A:missed", "-", "-"),
            "live": ("-", "-", "A:submitted", "-", "-", "-", "-", "live_session", "-", "A:missed"),
            "submitted": (
                "-",
                "-",
                "-",
                "A:verified",
                "A:verified",
                "A:disputed",
                "-",
                "-",
                "-",
                "-",
            ),
            "disputed": ("-", "A:live", "-", "-", "-", "-", "A:missed", "-", "-", "-"),
            "verified": ("T", "T", "T", "T", "T", "T", "T", "T", "T", "T"),
            "missed": ("T", "T", "T", "T", "T", "T", "T", "T", "A:rescued", "T"),
            "rescued": ("T", "T", "T", "T", "T", "T", "T", "T", "T", "T"),
        },
    ),
    "snap_moment": (
        ("trigger", "capture", "capture_failed", "expire_window", "mark_not_reached"),
        {
            "scheduled": ("A:triggered", "-", "-", "-", "A:missed"),
            "triggered": ("-", "A:captured", "A:missed", "A:missed", "-"),
            "captured": ("T", "T", "T", "T", "T"),
            "missed": ("T", "T", "T", "T", "T"),
        },
    ),
    "media_asset": (
        ("upload_completed", "processing_succeeded", "processing_failed", "retry", "expire"),
        {
            "pending_upload": ("A:processing", "-", "-", "-", "-"),
            "processing": ("-", "A:ready", "A:failed", "-", "-"),
            "ready": ("-", "-", "-", "-", "A:expired"),
            "failed": ("-", "-", "-", "A:processing", "A:expired"),
            "expired": ("T", "T", "T", "T", "T"),
        },
    ),
}
_CELL = {"-": "illegal_transition", "T": "terminal_state"}


def _pinned(machine: MachineCase, status: Any, kind: Any) -> str:
    """The hand-written cell for one pair."""
    kinds, rows = PINNED[machine.name]
    return rows[status.value][kinds.index(kind.value)]


def _kind(cell: str) -> str:
    """A cell without its pinned target: ``"A"`` for a transition, else the refusal cell."""
    return "A" if cell.startswith("A:") else cell


def _expected_reason(cell: str) -> str:
    return _CELL.get(cell, cell)


def _cell(rule: Any) -> str:
    if rule is None:
        return "undeclared"
    if isinstance(rule, Allow):
        return "A"
    reason: str = rule.reason.value
    return {v: k for k, v in _CELL.items()}.get(reason, reason)


@pytest.mark.parametrize("machine", MACHINES, ids=[m.name for m in MACHINES])
def test_rules_match_the_pinned_table(machine: MachineCase) -> None:
    kinds, rows = PINNED[machine.name]
    assert [k.value for k in machine.kinds] == list(kinds)
    assert [s.value for s in machine.statuses] == list(rows)
    actual = {
        status.value: tuple(_cell(machine.rules.get((status, kind))) for kind in machine.kinds)
        for status in machine.statuses
    }
    assert actual == {status: tuple(_kind(cell) for cell in row) for status, row in rows.items()}


@pytest.mark.parametrize("machine", MACHINES, ids=[m.name for m in MACHINES])
def test_every_pinned_transition_names_a_status(machine: MachineCase) -> None:
    statuses = {s.value for s in machine.statuses}
    _, rows = PINNED[machine.name]
    for row in rows.values():
        for cell in row:
            assert cell != "A", "a pinned transition must name its target status"
            if cell.startswith("A:"):
                assert cell.removeprefix("A:") in statuses, cell


def test_the_pinned_tables_cover_every_machine() -> None:
    assert set(PINNED) == {m.name for m in MACHINES}


def test_the_five_machines_have_168_pairs() -> None:
    # planned_session: 8 statuses x 10 kinds since EndForPact (W10, wp9-report-block-admin).
    assert len(PAIRS) == 35 + 8 + 80 + 20 + 25


@pytest.mark.parametrize(
    ("machine", "status", "kind"),
    PAIRS,
    ids=[f"{m.name}-{s.value}-{k.value}" for m, s, k in PAIRS],
)
def test_pair(machine: MachineCase, status: Any, kind: Any) -> None:
    state = machine.sample_state(status)
    command = machine.sample_command(kind, state)
    result = machine.decide(state, command)  # an undeclared pair raises UndeclaredPairError
    cell = _pinned(machine, status, kind)
    if not cell.startswith("A:"):
        assert isinstance(result, Refused), result
        assert result.reason.value == _expected_reason(cell)
        assert result.state is state
        assert not hasattr(result, "events")
    else:
        assert isinstance(result, Transitioned), result
        assert result.state.status.value == cell.removeprefix("A:")
        assert len(result.events) == 1
        assert result.events[0].at == command.at
        assert result.events[0].at.tzinfo is not None


@pytest.mark.parametrize("machine", MACHINES, ids=[m.name for m in MACHINES])
def test_terminal_statuses_refuse_everything(machine: MachineCase) -> None:
    assert machine.terminal
    for status, kind in product(machine.terminal, machine.kinds):
        if (status, kind) in machine.terminal_exceptions:
            assert isinstance(machine.rules[(status, kind)], Allow)
        else:
            assert isinstance(machine.rules[(status, kind)], Deny), (status, kind)


STEPS = 200


@pytest.mark.parametrize("machine", MACHINES, ids=[m.name for m in MACHINES])
@pytest.mark.parametrize("seed", range(20))
def test_seeded_random_walk(machine: MachineCase, seed: int) -> None:
    rng = SeededRandom(seed)
    state = machine.sample_state(machine.start)
    visited = {state.status}
    for _ in range(STEPS):
        if state.status in machine.terminal and rng.randbelow(2) == 0:
            state = machine.sample_state(machine.statuses[rng.randbelow(len(machine.statuses))])
        kind = machine.kinds[rng.randbelow(len(machine.kinds))]
        command = machine.sample_command(kind, state)
        if rng.randbelow(4) == 0:  # sometimes too early, so guards refuse too
            command = replace(command, at=command.at - timedelta(days=1))
        cell = _pinned(machine, state.status, kind)
        result = machine.decide(state, command)
        if not cell.startswith("A:"):
            assert isinstance(result, Refused), (state.status, kind)
            assert result.reason.value == _expected_reason(cell)
            assert result.state is state
        elif isinstance(result, Refused):  # a declared transition may still refuse on a guard
            assert result.state is state
        else:
            assert isinstance(result, Transitioned)
            assert len(result.events) == 1
            assert result.events[0].at == command.at
            state = result.state
            visited.add(state.status)
    assert len(visited) > 1
