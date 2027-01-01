"""The export zip (W10, AC-9.2): deterministic bytes, every group, no partner id; since W12n the
chat and nudges files too, and a README that names every file."""

from __future__ import annotations

import io
import json
import uuid
import zipfile
from datetime import UTC, datetime

from cotraining.app.export.builder import GROUPS, PARTNER, README, build_export
from cotraining.app.ports import ExportData

AT = datetime(2026, 12, 28, 9, 30, tzinfo=UTC)
A = uuid.UUID(int=1)
B = uuid.UUID(int=2)


def _data() -> ExportData:
    return ExportData(
        user_id=A,
        groups={
            "profile": [{"record": "profile", "id": str(A), "display_name": "user-synthetic-a"}],
            "pacts": [{"record": "pact", "id": "pact-demo-1", "created_by_me": True}],
            "chat": [
                {
                    "record": "chat_message",
                    "id": "item-demo-1",
                    "pact_id": "pact-demo-1",
                    "seq": 3,
                    "body": "text-synthetic-of-a",
                }
            ],
            "nudges": [
                {
                    "record": "nudge",
                    "id": "nudge-demo-1",
                    "kind": "nudge",
                    "sent_by_me": False,
                    "session_id": str(B),
                }
            ],
            "events": [
                {
                    "record": "event",
                    "seq": 7,
                    "type": "session_verified",
                    "payload": {"by": str(A), "owner_id": str(B), "nested": [str(B)]},
                }
            ],
        },
        others=frozenset({str(B)}),
    )


def _files(blob: bytes) -> dict[str, bytes]:
    with zipfile.ZipFile(io.BytesIO(blob)) as archive:
        return {name: archive.read(name) for name in archive.namelist()}


def test_the_same_data_and_instant_give_the_same_bytes() -> None:
    assert build_export(_data(), AT) == build_export(_data(), AT)


def test_every_group_and_the_readme_in_a_fixed_order() -> None:
    with zipfile.ZipFile(io.BytesIO(build_export(_data(), AT))) as archive:
        names = archive.namelist()
        stamps = {info.date_time for info in archive.infolist()}
    assert names == ["README.txt", *(f"{group}.json" for group in GROUPS)]
    assert stamps == {(2026, 12, 28, 9, 30, 0)}  # the export's instant, never the wall clock


def test_no_partner_id_is_written_anywhere() -> None:
    files = _files(build_export(_data(), AT))
    assert all(str(B).encode() not in content for content in files.values())
    events = json.loads(files["events.json"])
    assert events[0]["payload"] == {"by": str(A), "owner_id": PARTNER, "nested": [PARTNER]}
    assert json.loads(files["profile.json"])[0]["id"] == str(A)
    assert json.loads(files["devices.json"]) == []
    assert json.loads(files["nudges.json"])[0]["session_id"] == PARTNER
    assert json.loads(files["chat.json"])[0]["body"] == "text-synthetic-of-a"


def test_the_readme_names_every_file() -> None:
    assert all(f"{group}.json" in README for group in GROUPS)
    assert "partner's messages and reactions" in README
    assert "not part of this export" in README


def test_the_snaps_file_lists_the_users_snaps_without_a_blob_name() -> None:
    # W14a (wp4-media-pipeline): metadata only; the store never selects a blob column.
    data = _data()
    snap = {
        "record": "snap",
        "id": "snap-demo-1",
        "planned_session_id": "session-demo-1",
        "side": "back",
        "status": "ready",
    }
    groups = {**data.groups, "snaps": [snap]}
    blob = build_export(ExportData(user_id=A, groups=groups, others=data.others), AT)
    rows = json.loads(_files(blob)["snaps.json"])
    assert rows == [snap]
    assert "snaps.json" in README
