"""The shared core of the five domain state machines (SPEC AC-2.6, 6A State machines).

Each machine declares a ``RULES`` table that maps every ``(status, command kind)`` pair to either
an ``Allow`` (a pure apply function, which may still refuse on a guard) or a ``Deny`` (a typed
refusal). ``decide_by_table`` looks the pair up: an illegal transition is a returned ``Refused``
value that keeps the state unchanged and emits no event, never a silent no-op; a pair missing from
the table is a programmer error and raises ``UndeclaredPairError``.

Pure: no I/O, no clock, no random. Time arrives on the command as an aware ``at``; every
datetime on the state must be aware too, or ``decide_by_table`` raises ``ValueError``.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from dataclasses import dataclass, fields, is_dataclass
from datetime import datetime
from enum import StrEnum
from typing import Any, Protocol


class RefusalReason(StrEnum):
    """Why a command was refused. The HTTP layer maps these to status codes later."""

    ILLEGAL_TRANSITION = "illegal_transition"
    TERMINAL_STATE = "terminal_state"
    NOT_A_MEMBER = "not_a_member"
    ALREADY_SIGNED = "already_signed"
    TARGET_OUT_OF_RANGE = "target_out_of_range"
    NO_PAUSE_REQUEST = "no_pause_request"
    OWN_PAUSE_REQUEST = "own_pause_request"
    LIVE_SESSION = "live_session"
    TOO_EARLY = "too_early"
    WINDOW_CLOSED = "window_closed"
    CONSENT_REQUIRED = "consent_required"
    OWNER_CANNOT_VERIFY = "owner_cannot_verify"
    REASON_REQUIRED = "reason_required"
    REPROOF_LIMIT_REACHED = "reproof_limit_reached"
    NO_RESCUE_AVAILABLE = "no_rescue_available"
    ALREADY_RENEWED = "already_renewed"


@dataclass(frozen=True, slots=True, kw_only=True)
class Transitioned[S, E]:
    """A legal command: the new state and the domain events it emitted (one per command)."""

    state: S
    events: tuple[E, ...]


@dataclass(frozen=True, slots=True, kw_only=True)
class Refused[S]:
    """A refused command: the state is the input state, unchanged, and no event is emitted."""

    state: S
    reason: RefusalReason
    detail: str


type Decision[S, E] = Transitioned[S, E] | Refused[S]


@dataclass(frozen=True, slots=True, kw_only=True)
class Allow[S, C, X, E]:
    """A declared transition. ``apply`` receives the state, the command and the machine's
    context (its settings and parameters); it may return a guard ``Refused``."""

    apply: Callable[[S, C, X], Decision[S, E]]


@dataclass(frozen=True, slots=True, kw_only=True)
class Deny:
    """A declared refusal."""

    reason: RefusalReason


type Rule[S, C, X, E] = Allow[S, C, X, E] | Deny


class UndeclaredPairError(LookupError):
    """A ``(status, command kind)`` pair is missing from a machine's table: a programmer error."""


class _HasStatus(Protocol):
    @property
    def status(self) -> StrEnum: ...


class _IsCommand(Protocol):
    @property
    def kind(self) -> StrEnum: ...

    @property
    def at(self) -> datetime: ...


def require_aware(value: datetime, name: str) -> None:
    """Raise ``ValueError`` when ``value`` is a naive datetime."""
    if value.tzinfo is None or value.utcoffset() is None:
        raise ValueError(f"{name} must be timezone-aware")


def _require_aware_state(state: object) -> None:
    """Raise ``ValueError`` when a dataclass state holds a naive datetime field."""
    if not is_dataclass(state):
        return
    for f in fields(state):
        value = getattr(state, f.name)
        if isinstance(value, datetime):
            require_aware(value, f"state.{f.name}")


def expect[T](value: object, cls: type[T]) -> T:
    """Narrow a command to the class its kind declares; a mismatch is a programmer error."""
    if not isinstance(value, cls):
        raise TypeError(f"expected {cls.__name__}, got {type(value).__name__}")
    return value


def decide_by_table[S: _HasStatus, C: _IsCommand, X, E](
    rules: Mapping[Any, Rule[S, C, X, E]],
    state: S,
    command: C,
    context: X,
) -> Decision[S, E]:
    """Look up ``(state.status, command.kind)`` and apply the declared rule.

    ``rules`` is keyed by each machine's own enums; ``Any`` is the key type because ``Mapping`` is
    invariant in its key and the core cannot name every machine's ``(Status, CommandKind)``.
    """
    require_aware(command.at, "at")
    _require_aware_state(state)
    key = (state.status, command.kind)
    try:
        rule = rules[key]
    except KeyError:
        raise UndeclaredPairError(
            f"({state.status}, {command.kind}) is not declared in the transition table"
        ) from None
    if isinstance(rule, Deny):
        return Refused(
            state=state,
            reason=rule.reason,
            detail=f"{state.status} does not accept {command.kind}",
        )
    return rule.apply(state, command, context)
