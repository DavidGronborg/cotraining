"""Pact values, results and refusals (W4, wp2-pact-api)."""

from __future__ import annotations

import enum
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date, datetime
from uuid import UUID


class PactHandlerCode(enum.StrEnum):
    """Refusals the handlers add to the domain's ``RefusalReason`` (W4 decision 6)."""

    AWAITING_PARTNER = "awaiting_partner"  # a pact needs both members before anyone signs
    PARTNER_LEFT = "partner_left"  # an ended pact has one member left: it cannot renew
    PACT_FULL = "pact_full"  # a pact already has both members: no further invite
    LENGTH_OUT_OF_RANGE = "length_out_of_range"  # outside ``pact_length_weeks_range``
    NO_PARTNER = "no_partner"  # a block needs a partner to block (W10)
    WEEKS_OPEN = "weeks_open"  # a pact completes only once all its weeks have closed (W12a)


class PactNotFound(Exception):
    """No such pact for this caller: absent, or the caller is not (or no longer) a member."""


class InviteNotFound(Exception):
    """The code is unknown, expired, used, the caller's own, or its pact is no longer open.

    One refusal for every case, so a caller learns nothing about a code it does not hold.
    """


class InviteRateLimited(Exception):
    """Too many invite previews from one client inside the window (THREAT-MODEL T10)."""


class PactConflict(Exception):
    """A command the pact's state refuses. ``code`` is a ``RefusalReason`` or a
    ``PactHandlerCode`` value, stable for clients (W4 decision 6)."""

    def __init__(self, code: str) -> None:
        super().__init__(code)
        self.code = code


@dataclass(frozen=True, slots=True)
class DueReport:
    """The tick's completion step (W12a): how many pacts completed, and the exception class names
    of the pacts whose command failed, never a message."""

    done: int
    failures: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class MemberView:
    user_id: UUID
    display_name: str | None
    joined_at: datetime
    signed_at: datetime | None
    weekly_target: int | None
    left_at: datetime | None


@dataclass(frozen=True, slots=True)
class PactView:
    """``GET /v1/pacts/{pact_id}``: the pact and its members."""

    id: UUID
    status: str
    created_by: UUID
    created_at: datetime
    timezone: str
    length_weeks: int
    forfeit_text: str | None
    starts_on: date | None
    ends_at: datetime | None
    activated_at: datetime | None
    pause_requested_by: UUID | None
    paused_until: datetime | None
    renewed_at: datetime | None
    renewed_from: UUID | None
    members: Sequence[MemberView]


@dataclass(frozen=True, slots=True)
class IssuedInvite:
    """The plain code exists only in this result; the store keeps its SHA-256."""

    invite_id: UUID
    pact_id: UUID
    code: str
    expires_at: datetime


@dataclass(frozen=True, slots=True)
class ProposedTerms:
    length_weeks: int
    forfeit_text: str | None


@dataclass(frozen=True, slots=True)
class InvitePreview:
    """Exactly what the invite page shows (AC-2.2): no id, no address, no other field."""

    inviter_display_name: str | None
    reliability: int
    terms: ProposedTerms
