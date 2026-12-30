"""The pair chat's pure rules (W12a, wp4b-pair-chat-api; AC-4.14)."""

from __future__ import annotations

import base64

import pytest

from cotraining.domain.chat import (
    WRITABLE_PACT_STATUSES,
    InvalidCursor,
    InvalidMessage,
    ReactionCode,
    TimelineKind,
    can_write,
    clamp_limit,
    decode_cursor,
    encode_cursor,
    normalise_text,
)
from cotraining.domain.pact import PactStatus


def test_the_kinds_and_reaction_codes_are_closed_lists() -> None:
    assert [k.value for k in TimelineKind] == ["message", "reaction"]
    assert [c.value for c in ReactionCode] == ["thumbs_up", "strong", "clap", "heart"]


@pytest.mark.parametrize("status", [s.value for s in PactStatus])
def test_a_member_writes_while_the_pact_is_open(status: str) -> None:
    assert can_write(status) is (status in {"pending", "active", "paused"})


def test_the_writable_statuses_are_pact_statuses() -> None:
    assert {s.value for s in PactStatus} >= WRITABLE_PACT_STATUSES
    assert not can_write("unknown")


@pytest.mark.parametrize("seq", [0, 1, 42, 2**62])
def test_a_cursor_round_trips(seq: int) -> None:
    raw = encode_cursor(seq)
    assert decode_cursor(raw) == seq
    assert raw != str(seq)  # opaque: never the bare number


def test_a_cursor_is_url_safe() -> None:
    raw = encode_cursor(2**62)
    assert all(ch.isalnum() or ch in "-_" for ch in raw)


@pytest.mark.parametrize(
    "raw",
    [
        "",
        "not base64 !",
        base64.urlsafe_b64encode(b"v2:5").decode().rstrip("="),
        base64.urlsafe_b64encode(b"v1:-5").decode().rstrip("="),
        base64.urlsafe_b64encode(b"v1:abc").decode().rstrip("="),
        base64.urlsafe_b64encode(b"v1:").decode().rstrip("="),
        base64.urlsafe_b64encode(b"v1:1.5").decode().rstrip("="),
        base64.urlsafe_b64encode(b"\xff\xfe").decode().rstrip("="),
        "a" * 200,
    ],
)
def test_a_malformed_cursor_is_refused(raw: str) -> None:
    with pytest.raises(InvalidCursor):
        decode_cursor(raw)


def test_a_negative_seq_cannot_be_encoded() -> None:
    with pytest.raises(ValueError):
        encode_cursor(-1)


@pytest.mark.parametrize(
    ("requested", "expected"),
    [(None, 50), (1, 1), (50, 50), (100, 100), (101, 100), (0, 1), (-3, 1)],
)
def test_the_page_size_is_clamped(requested: int | None, expected: int) -> None:
    assert clamp_limit(requested, default=50, maximum=100) == expected


def test_a_message_is_stripped_and_capped() -> None:
    assert normalise_text("  hello  ", 10) == "hello"
    assert normalise_text("x" * 10, 10) == "x" * 10


@pytest.mark.parametrize("raw", ["", "   ", "\n\t", "x" * 11, "a\x00b"])
def test_an_empty_long_or_nul_message_is_refused(raw: str) -> None:
    with pytest.raises(InvalidMessage):
        normalise_text(raw, 10)
