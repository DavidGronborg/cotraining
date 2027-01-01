"""The live channel's signals: a closed table from a committed event to what the channel says.

Pure (W14e, wp4-live-channel; THREAT-MODEL T23, ARCHITECTURE 4). ``signals_for`` maps an event
type to

- a ``LiveSignal``: one client frame and the topics (``pact:<id>``, ``session:<id>``) whose
  subscribers receive it. Today the only frame is ``session.state {session_id, pact_id, status}``;
  its status comes from the event type through a closed map, never from a payload field, and each
  id is read by its named key and normalised as a UUID, so nothing else in a payload (a moment's
  ``fire_at``, a blob URL, a later key) can reach a frame;
- an ``AccessSignal``: never sent to a client, it tells every replica's hub to re-check the
  subscriptions of these users and pacts (a block, an erasure request, a pact ending).

A new frame is one row here and one test in ``tests/app/test_live_signals.py``, never a call in a
handler. ``publish`` is what ``run_command`` calls between the projection and the commit: one
``pg_notify`` on ``LIVE_CHANNEL`` per signal, so a rolled-back command publishes nothing.
``decode`` re-validates every payload a listener receives and answers ``None`` to anything else.
"""

from __future__ import annotations

import json
import uuid
from collections.abc import Mapping
from dataclasses import dataclass
from typing import TYPE_CHECKING

from cotraining.domain.pact import PactEventKind
from cotraining.domain.planned_session import TERMINAL, SessionEventKind, SessionStatus

if TYPE_CHECKING:  # run_command imports this module: the event types are annotations only
    from cotraining.app.events import JsonValue, NewEvent
    from cotraining.app.ports import UnitOfWork

LIVE_CHANNEL = "ct_live"
"""The one Postgres channel of the live channel (Alternative C rejected: no per-id channels)."""
PG_NOTIFY_MAX_BYTES = 8000
"""Postgres refuses a ``NOTIFY`` payload of this many bytes or more (PostgreSQL 16 docs)."""
PAYLOAD_VERSION = 1

SESSION_STATE = "session.state"
SESSION_FRAME_KEYS = frozenset({"type", "session_id", "pact_id", "status"})
PACT_TOPIC = "pact"
SESSION_TOPIC = "session"

USER_BLOCKED = "user_blocked"  # cotraining.app.pact.commands.PactService.block
USER_ERASURE_REQUESTED = "user_erasure_requested"  # cotraining.app.erasure.commands
RESCUE_CLAIMED = "rescue_claimed"  # cotraining.app.checkin.rescue

_SESSION_STATUS: Mapping[str, SessionStatus] = {
    SessionEventKind.SESSION_STARTED.value: SessionStatus.LIVE,
    SessionEventKind.SESSION_SUBMITTED.value: SessionStatus.SUBMITTED,
    SessionEventKind.SESSION_VERIFIED.value: SessionStatus.VERIFIED,
    SessionEventKind.SESSION_DISPUTED.value: SessionStatus.DISPUTED,
    SessionEventKind.SESSION_MISSED.value: SessionStatus.MISSED,
    SessionEventKind.SESSION_RESCUED.value: SessionStatus.RESCUED,
    RESCUE_CLAIMED: SessionStatus.DUE,  # the new rescue row, due now (AC-5.6)
}
_PACT_ENDINGS = frozenset({PactEventKind.PACT_ENDED.value, PactEventKind.PACT_COMPLETED.value})
_STATUSES = frozenset(s.value for s in SessionStatus)
TERMINAL_STATUSES = frozenset(s.value for s in TERMINAL)
"""After a frame with one of these, the session's subscriptions are dropped (the session ended)."""

MAPPED_TYPES = frozenset({*_SESSION_STATUS, *_PACT_ENDINGS, USER_BLOCKED, USER_ERASURE_REQUESTED})


@dataclass(frozen=True, slots=True)
class LiveSignal:
    """One client frame and the topics whose subscribers receive it."""

    topics: tuple[str, ...]
    frame: Mapping[str, str]


@dataclass(frozen=True, slots=True)
class AccessSignal:
    """Re-check the subscriptions of these users and pacts on every replica; never a frame."""

    user_ids: frozenset[uuid.UUID]
    pact_ids: frozenset[uuid.UUID]


type Signal = LiveSignal | AccessSignal


def pact_topic(pact_id: uuid.UUID) -> str:
    return f"{PACT_TOPIC}:{pact_id}"


def session_topic(session_id: uuid.UUID) -> str:
    return f"{SESSION_TOPIC}:{session_id}"


def _uuid(value: object) -> uuid.UUID | None:
    if not isinstance(value, str):
        return None
    try:
        return uuid.UUID(value)
    except ValueError:
        return None


def _uuids(value: JsonValue | None) -> frozenset[uuid.UUID]:
    if not isinstance(value, list):
        return frozenset()
    found = (_uuid(v) for v in value)
    return frozenset(u for u in found if u is not None)


def session_state(session_id: uuid.UUID, pact_id: uuid.UUID, status: str) -> LiveSignal:
    frame = {
        "type": SESSION_STATE,
        "session_id": str(session_id),
        "pact_id": str(pact_id),
        "status": status,
    }
    return LiveSignal(topics=(session_topic(session_id), pact_topic(pact_id)), frame=frame)


def signals_for(event: NewEvent) -> tuple[Signal, ...]:
    """What the live channel says about ``event``: the closed table above; ``()`` otherwise."""
    status = _SESSION_STATUS.get(event.type)
    if status is not None:
        session_id = _uuid(event.payload.get("session_id"))
        if session_id is None or event.pact_id is None:
            return ()
        return (session_state(session_id, event.pact_id, status.value),)
    if event.type == USER_BLOCKED:
        users = {event.actor_id, _uuid(event.payload.get("blocked_id"))}
        pacts = set(_uuids(event.payload.get("pact_ids")))
        if event.pact_id is not None:
            pacts.add(event.pact_id)
        return (
            AccessSignal(
                user_ids=frozenset(u for u in users if u is not None), pact_ids=frozenset(pacts)
            ),
        )
    if event.type == USER_ERASURE_REQUESTED:
        user = event.actor_id or _uuid(event.payload.get("user_id"))
        if user is None:
            return ()
        return (AccessSignal(user_ids=frozenset({user}), pact_ids=frozenset()),)
    if event.type in _PACT_ENDINGS and event.pact_id is not None:
        return (AccessSignal(user_ids=frozenset(), pact_ids=frozenset({event.pact_id})),)
    return ()


def encode(signal: Signal) -> str:
    """The ``ct_live`` payload of ``signal``: compact JSON, sorted, ids as strings."""
    body: dict[str, JsonValue]
    if isinstance(signal, LiveSignal):
        body = {
            "v": PAYLOAD_VERSION,
            "topics": list(signal.topics),
            "frame": dict(signal.frame),
        }
    else:
        body = {
            "v": PAYLOAD_VERSION,
            "access": {
                "user_ids": [str(u) for u in sorted(signal.user_ids)],
                "pact_ids": [str(p) for p in sorted(signal.pact_ids)],
            },
        }
    return json.dumps(body, separators=(",", ":"), sort_keys=True)


def split_for_payload(signal: Signal) -> tuple[Signal, ...]:
    """``signal`` as payloads under ``PG_NOTIFY_MAX_BYTES``: an access signal naming many pacts is
    split by pact (each part keeps every user), so a block is never refused by ``NOTIFY``'s cap."""
    if len(encode(signal).encode("utf-8")) < PG_NOTIFY_MAX_BYTES:
        return (signal,)
    if not isinstance(signal, AccessSignal) or len(signal.pact_ids) <= 1:
        raise ValueError("a live signal does not fit one notification")
    pacts = sorted(signal.pact_ids)
    half = len(pacts) >> 1
    left = AccessSignal(user_ids=signal.user_ids, pact_ids=frozenset(pacts[:half]))
    right = AccessSignal(user_ids=signal.user_ids, pact_ids=frozenset(pacts[half:]))
    return split_for_payload(left) + split_for_payload(right)


async def publish(uow: UnitOfWork, event: NewEvent) -> None:
    """Queue the signals of ``event`` in ``uow``'s transaction (delivered on commit only)."""
    for signal in signals_for(event):
        for part in split_for_payload(signal):
            await uow.notify(LIVE_CHANNEL, encode(part))


def _topic(value: object) -> str | None:
    if not isinstance(value, str):
        return None
    kind, sep, rest = value.partition(":")
    if not sep or kind not in (PACT_TOPIC, SESSION_TOPIC):
        return None
    parsed = _uuid(rest)
    return None if parsed is None or str(parsed) != rest else value


def _frame(value: object) -> Mapping[str, str] | None:
    if not isinstance(value, dict) or set(value) != SESSION_FRAME_KEYS:
        return None
    if value.get("type") != SESSION_STATE or value.get("status") not in _STATUSES:
        return None
    session_id, pact_id = _uuid(value.get("session_id")), _uuid(value.get("pact_id"))
    if session_id is None or pact_id is None:
        return None
    return session_state(session_id, pact_id, str(value["status"])).frame


def decode(text: str) -> Signal | None:
    """The signal a ``ct_live`` payload carries; ``None`` for anything malformed or unknown."""
    try:
        body = json.loads(text)
    except ValueError:
        return None
    if not isinstance(body, dict) or body.get("v") != PAYLOAD_VERSION:
        return None
    if set(body) == {"v", "topics", "frame"}:
        raw_topics = body["topics"]
        frame = _frame(body["frame"])
        if not isinstance(raw_topics, list) or not raw_topics or frame is None:
            return None
        topics = tuple(_topic(t) for t in raw_topics)
        if any(t is None for t in topics):
            return None
        return LiveSignal(topics=tuple(t for t in topics if t is not None), frame=frame)
    if set(body) == {"v", "access"}:
        access = body["access"]
        if not isinstance(access, dict) or set(access) != {"user_ids", "pact_ids"}:
            return None
        users, pacts = access["user_ids"], access["pact_ids"]
        if not isinstance(users, list) or not isinstance(pacts, list):
            return None
        user_ids, pact_ids = _uuids(users), _uuids(pacts)
        if len(user_ids) != len(users) or len(pact_ids) != len(pacts):
            return None
        return AccessSignal(user_ids=user_ids, pact_ids=pact_ids)
    return None
