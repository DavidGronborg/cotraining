"""The live channel's signal table (W14e, wp4-live-channel; THREAT-MODEL T23, ARCHITECTURE 4).

Pure: a committed event becomes ``session.state`` frames or an internal access signal by a closed
table. A frame carries ids and states only, read by named key and normalised as a UUID, so a
payload key the table does not name (a ``fire_at``, a blob URL, a moment id) can never reach it.
"""

from __future__ import annotations

import json
import uuid
from collections.abc import Mapping

import pytest

from cotraining.app.events import JsonValue, NewEvent
from cotraining.app.live import signals
from cotraining.app.live.signals import (
    LIVE_CHANNEL,
    PG_NOTIFY_MAX_BYTES,
    SESSION_FRAME_KEYS,
    AccessSignal,
    LiveSignal,
    decode,
    encode,
    pact_topic,
    session_topic,
    signals_for,
)
from cotraining.domain.pact import PactEventKind
from cotraining.domain.planned_session import SessionEventKind

PACT = uuid.UUID("00000000-0000-7000-8000-00000000a001")
SESSION = uuid.UUID("00000000-0000-7000-8000-00000000b001")
OWNER = uuid.UUID("00000000-0000-7000-8000-00000000c001")
PARTNER = uuid.UUID("00000000-0000-7000-8000-00000000c002")
OTHER_PACT = uuid.UUID("00000000-0000-7000-8000-00000000a002")

# Keys a payload may carry today or later that must never reach a frame (T23, T7).
LEAKY: Mapping[str, JsonValue] = {
    "fire_at": "2026-12-28T07:12:00+00:00",
    "blob_url": "https://synthetic.example.test/snap.jpg",
    "moment_id": str(uuid.UUID(int=7)),
    "window_ends_at": "2026-12-28T07:12:10+00:00",
    "owner_id": str(OWNER),
    "mode": "manual",
}

SESSION_KINDS = {
    SessionEventKind.SESSION_STARTED.value: "live",
    SessionEventKind.SESSION_SUBMITTED.value: "submitted",
    SessionEventKind.SESSION_VERIFIED.value: "verified",
    SessionEventKind.SESSION_DISPUTED.value: "disputed",
    SessionEventKind.SESSION_MISSED.value: "missed",
    SessionEventKind.SESSION_RESCUED.value: "rescued",
    "rescue_claimed": "due",
}

ENDINGS = (PactEventKind.PACT_ENDED, PactEventKind.PACT_COMPLETED)

# Every other event type of the codebase: none publishes a frame or an access signal.
UNMAPPED = sorted(
    {
        SessionEventKind.SESSION_BECAME_DUE.value,
        *(k.value for k in PactEventKind if k not in ENDINGS),
        "pact_created",
        "invite_issued",
        "invite_accepted",
        "week_planned",
        "plan_auto_set",
        "week_locked",
        "week_closed",
        "reschedule_requested",
        "reschedule_approved",
        "reschedule_declined",
        "chat_message_sent",
        "chat_reaction_added",
        "nudge_sent",
        "call_out_sent",
        "report_filed",
        "report_closed",
        "legal_hold_placed",
        "legal_hold_released",
        "forfeit_settled",
        "data_export_requested",
        "user_erased",
        "admin_signed_in",
        "user_signed_up",
    }
)


def _session_event(kind: str, **extra: JsonValue) -> NewEvent:
    payload: dict[str, JsonValue] = {"pact_id": str(PACT), "session_id": str(SESSION)}
    payload.update(extra)
    return NewEvent(type=kind, pact_id=PACT, actor_id=OWNER, payload=payload)


@pytest.mark.parametrize(("kind", "status"), sorted(SESSION_KINDS.items()))
def test_a_session_event_is_one_session_state_frame_of_ids_and_its_status(
    kind: str, status: str
) -> None:
    (signal,) = signals_for(_session_event(kind, **LEAKY))
    assert isinstance(signal, LiveSignal)
    assert dict(signal.frame) == {
        "type": "session.state",
        "session_id": str(SESSION),
        "pact_id": str(PACT),
        "status": status,
    }
    assert set(signal.frame) == SESSION_FRAME_KEYS
    assert signal.topics == (session_topic(SESSION), pact_topic(PACT))


@pytest.mark.parametrize("kind", sorted(SESSION_KINDS))
def test_no_extra_payload_value_reaches_a_frame(kind: str) -> None:
    (signal,) = signals_for(_session_event(kind, **LEAKY))
    text = encode(signal)
    for key, value in LEAKY.items():
        if key == "owner_id":
            continue  # an id, but not one the table names: absent as a key
        assert key not in text
        assert str(value) not in text


@pytest.mark.parametrize("bad", [None, "", "not-a-uuid", 7, ["x"], {"x": 1}])
def test_a_session_event_without_a_valid_session_id_publishes_nothing(bad: JsonValue) -> None:
    event = NewEvent(
        type=SessionEventKind.SESSION_STARTED.value,
        pact_id=PACT,
        actor_id=OWNER,
        payload={"session_id": bad},
    )
    assert signals_for(event) == ()


def test_a_session_event_without_a_pact_publishes_nothing() -> None:
    event = NewEvent(
        type=SessionEventKind.SESSION_STARTED.value,
        pact_id=None,
        actor_id=OWNER,
        payload={"session_id": str(SESSION)},
    )
    assert signals_for(event) == ()


def test_a_block_is_an_access_signal_for_both_people_and_every_ended_pact() -> None:
    event = NewEvent(
        type="user_blocked",
        pact_id=PACT,
        actor_id=OWNER,
        payload={
            "pact_id": str(PACT),
            "user_id": str(OWNER),
            "blocked_id": str(PARTNER),
            "ended_session_ids": [str(SESSION)],
            "pact_ids": [str(PACT), str(OTHER_PACT)],
        },
    )
    assert signals_for(event) == (
        AccessSignal(user_ids=frozenset({OWNER, PARTNER}), pact_ids=frozenset({PACT, OTHER_PACT})),
    )


def test_an_erasure_request_is_an_access_signal_for_the_user() -> None:
    event = NewEvent(
        type="user_erasure_requested",
        pact_id=None,
        actor_id=OWNER,
        payload={"user_id": str(OWNER)},
    )
    assert signals_for(event) == (AccessSignal(user_ids=frozenset({OWNER}), pact_ids=frozenset()),)


@pytest.mark.parametrize("kind", [k.value for k in ENDINGS])
def test_a_pact_ending_is_an_access_signal_for_the_pact(kind: str) -> None:
    event = NewEvent(type=kind, pact_id=PACT, actor_id=OWNER, payload={"pact_id": str(PACT)})
    assert signals_for(event) == (AccessSignal(user_ids=frozenset(), pact_ids=frozenset({PACT})),)


@pytest.mark.parametrize("kind", UNMAPPED)
def test_every_other_event_type_publishes_nothing(kind: str) -> None:
    event = NewEvent(
        type=kind, pact_id=PACT, actor_id=OWNER, payload={"session_id": str(SESSION), **LEAKY}
    )
    assert signals_for(event) == ()


def test_the_unmapped_list_and_the_table_are_disjoint() -> None:
    assert not set(UNMAPPED) & set(signals.MAPPED_TYPES)
    assert set(SESSION_KINDS) <= set(signals.MAPPED_TYPES)


def _cases() -> list[LiveSignal | AccessSignal]:
    many = frozenset(uuid.UUID(int=n) for n in range(1, 21))
    return [
        *(s for kind in SESSION_KINDS for s in signals_for(_session_event(kind))),
        AccessSignal(user_ids=frozenset({OWNER, PARTNER}), pact_ids=frozenset({PACT})),
        AccessSignal(user_ids=frozenset({OWNER}), pact_ids=frozenset()),
        AccessSignal(user_ids=frozenset(), pact_ids=many),
    ]


@pytest.mark.parametrize("signal", _cases())
def test_round_trip_and_the_size_bound(signal: LiveSignal | AccessSignal) -> None:
    text = encode(signal)
    assert len(text.encode("utf-8")) < PG_NOTIFY_MAX_BYTES
    assert decode(text) == signal
    assert json.loads(text)["v"] == 1


def test_a_large_access_signal_is_split_below_the_bound() -> None:
    many = frozenset(uuid.UUID(int=n) for n in range(1, 400))
    parts = signals.split_for_payload(AccessSignal(user_ids=frozenset({OWNER}), pact_ids=many))
    assert len(parts) > 1
    assert all(isinstance(p, AccessSignal) for p in parts)
    access = [p for p in parts if isinstance(p, AccessSignal)]
    assert all(len(encode(p).encode("utf-8")) < PG_NOTIFY_MAX_BYTES for p in parts)
    assert frozenset().union(*(p.pact_ids for p in access)) == many
    assert all(OWNER in p.user_ids for p in access)


GARBAGE = [
    "",
    "null",
    "[]",
    "{}",
    "not json",
    '{"v":2,"topics":[],"frame":{}}',
    '{"v":1}',
    '{"v":1,"topics":"pact:x","frame":{}}',
    json.dumps(
        {"v": 1, "topics": [f"pact:{PACT}"], "frame": {"type": "session.state", "fire_at": "x"}}
    ),
    json.dumps(
        {
            "v": 1,
            "topics": [f"pact:{PACT}"],
            "frame": {
                "type": "session.state",
                "session_id": str(SESSION),
                "pact_id": str(PACT),
                "status": "live",
                "blob_url": "https://synthetic.example.test/x",
            },
        }
    ),
    json.dumps(
        {
            "v": 1,
            "topics": [f"pact:{PACT}"],
            "frame": {
                "type": "session.state",
                "session_id": str(SESSION),
                "pact_id": str(PACT),
                "status": "exploded",
            },
        }
    ),
    json.dumps(
        {
            "v": 1,
            "topics": ["chat:everyone"],
            "frame": {
                "type": "session.state",
                "session_id": str(SESSION),
                "pact_id": str(PACT),
                "status": "live",
            },
        }
    ),
    json.dumps({"v": 1, "access": {"user_ids": ["nope"], "pact_ids": []}}),
    json.dumps({"v": 1, "access": {"user_ids": []}}),
]


@pytest.mark.parametrize("text", GARBAGE)
def test_decode_refuses_anything_malformed(text: str) -> None:
    assert decode(text) is None


def test_the_channel_is_one_fixed_identifier() -> None:
    assert LIVE_CHANNEL == "ct_live"
