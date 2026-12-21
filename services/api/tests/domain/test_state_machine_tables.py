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
# "A" is a declared transition, "-" is illegal_transition, "T" is terminal_state; any other cell is
# the refusal reason's value.
PINNED: dict[str, tuple[tuple[str, ...], dict[str, tuple[str, ...]]]] = {
    "pact": (
        ("sign", "request_pause", "consent_pause", "resume", "complete", "leave", "renew"),
        {
            "pending": ("A", "-", "-", "-", "-", "A", "-"),
            "active": ("already_signed", "A", "A", "-", "A", "A", "-"),
            "paused": ("-", "-", "-", "A", "-", "A", "-"),
            "completed": ("T", "T", "T", "T", "T", "T", "A"),
            "ended": ("T", "T", "T", "T", "T", "T", "A"),
        },
    ),
    "pact_week": (
        ("lock", "close"),
        {
            "planning": ("A", "-"),
            "locked": ("-", "A"),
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
        ),
        {
            "planned": ("A", "-", "-", "-", "-", "-", "-", "-", "-"),
            "due": ("-", "A", "-", "-", "-", "-", "-", "A", "-"),
            "live": ("-", "-", "A", "-", "-", "-", "-", "live_session", "-"),
            "submitted": ("-", "-", "-", "A", "A", "A", "-", "-", "-"),
            "disputed": ("-", "A", "-", "-", "-", "-", "A", "-", "-"),
            "verified": ("T", "T", "T", "T", "T", "T", "T", "T", "T"),
            "missed": ("T", "T", "T", "T", "T", "T", "T", "T", "A"),
            "rescued": ("T", "T", "T", "T", "T", "T", "T", "T", "T"),
        },
    ),
    "snap_moment": (
        ("trigger", "capture", "capture_failed", "expire_window", "mark_not_reached"),
        {
            "scheduled": ("A", "-", "-", "-", "A"),
            "triggered": ("-", "A", "A", "A", "-"),
            "captured": ("T", "T", "T", "T", "T"),
            "missed": ("T", "T", "T", "T", "T"),
        },
    ),
    "media_asset": (
        ("upload_completed", "processing_succeeded", "processing_failed", "retry", "expire"),
        {
            "pending_upload": ("A", "-", "-", "-", "-"),
            "processing": ("-", "A", "A", "-", "-"),
            "ready": ("-", "-", "-", "-", "A"),
            "failed": ("-", "-", "-", "A", "A"),
            "expired": ("T", "T", "T", "T", "T"),
        },
    ),
}
_CELL = {"-": "illegal_transition", "T": "terminal_state"}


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
    assert actual == rows


def test_the_pinned_tables_cover_every_machine() -> None:
    assert set(PINNED) == {m.name for m in MACHINES}


def test_the_five_machines_have_160_pairs() -> None:
    assert len(PAIRS) == 35 + 8 + 72 + 20 + 25


@pytest.mark.parametrize(
    ("machine", "status", "kind"),
    PAIRS,
    ids=[f"{m.name}-{s.value}-{k.value}" for m, s, k in PAIRS],
)
def test_pair(machine: MachineCase, status: Any, kind: Any) -> None:
    state = machine.sample_state(status)
    command = machine.sample_command(kind, state)
    result = machine.decide(state, command)  # an undeclared pair raises UndeclaredPairError
    rule = machine.rules[(status, kind)]
    if isinstance(rule, Deny):
        assert isinstance(result, Refused)
        assert result.reason is rule.reason
        assert result.state is state
    else:
        assert isinstance(result, Transitioned), result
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
        rule = machine.rules[(state.status, kind)]
        result = machine.decide(state, command)
        if isinstance(result, Refused):
            assert result.state is state
        else:
            assert isinstance(result, Transitioned)
            assert isinstance(rule, Allow), (state.status, kind)
            assert len(result.events) == 1
            assert result.events[0].at == command.at
            state = result.state
            visited.add(state.status)
    assert len(visited) > 1
