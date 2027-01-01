"""The export zip (W10, AC-9.2): ``README.txt`` and one JSON file per group, byte for byte the
same for the same data and instant.

Members are written in a fixed order with a fixed timestamp taken from the export's own
``created_at`` (never the wall clock), JSON with sorted keys, so a test can compare bytes. Every
string equal to the id of one of the user's pact partners is replaced by ``"partner"`` before it is
written: the export holds the user's data, not the partner's identifiers.
"""

from __future__ import annotations

import io
import json
import zipfile
from collections.abc import Mapping, Sequence
from datetime import datetime

from cotraining.app.ports import ExportData

GROUPS: tuple[str, ...] = (
    "profile",
    "sign_in",
    "devices",
    "pacts",
    "planning",
    "checkins",
    "game",
    "chat",
    "nudges",
    "snaps",
    "events",
)

PARTNER = "partner"

README = """CoTraining data export

This archive holds the data CoTraining keeps about your account, one JSON file per group:

- profile.json: your profile (address, name, time zone, language)
- sign_in.json: how you sign in (the provider only, never a token)
- devices.json: your registered devices (never the push token)
- pacts.json: the pacts you belong to and your membership in each
- planning.json: your weekly plans, planned sessions and reschedule requests
- checkins.json: your check-ins: start, end, verdict and dispute of each session
- game.json: your XP, badges and forfeit entries
- chat.json: the messages you wrote in your pacts' chats and the reactions you gave
- nudges.json: the nudges and call-outs you sent and received (sent_by_me says which)
- snaps.json: the snaps you took: which camera, their status and when (not the images yet)
- events.json: the events your own actions recorded

Your pact partner's identifiers are shown as "partner". Your partner's messages and reactions
are your partner's data and are not part of this export. The snap images themselves are not part
of this export yet; snaps.json lists them.
"""


def _redact(value: object, others: frozenset[str]) -> object:
    if isinstance(value, str):
        return PARTNER if value in others else value
    if isinstance(value, Mapping):
        return {str(k): _redact(v, others) for k, v in value.items()}
    if isinstance(value, list | tuple):
        return [_redact(v, others) for v in value]
    return value


def _member(name: str, created_at: datetime) -> zipfile.ZipInfo:
    info = zipfile.ZipInfo(
        name,
        date_time=(
            created_at.year,
            created_at.month,
            created_at.day,
            created_at.hour,
            created_at.minute,
            created_at.second,
        ),
    )
    info.compress_type = zipfile.ZIP_DEFLATED
    return info


def _json(rows: Sequence[Mapping[str, object]], others: frozenset[str]) -> bytes:
    return json.dumps(
        _redact(list(rows), others), sort_keys=True, indent=1, ensure_ascii=False
    ).encode()


def build_export(data: ExportData, created_at: datetime) -> bytes:
    """The zip of ``data`` as of ``created_at``; the same inputs give the same bytes."""
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        archive.writestr(_member("README.txt", created_at), README.encode())
        for group in GROUPS:
            rows = data.groups.get(group, ())
            archive.writestr(_member(f"{group}.json", created_at), _json(rows, data.others))
    return buffer.getvalue()
