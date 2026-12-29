"""The export zip (W10, AC-9.2): deterministic bytes, every group, no partner id."""

from __future__ import annotations

import io
import json
import uuid
import zipfile
from datetime import UTC, datetime

from cotraining.app.export.builder import GROUPS, PARTNER, build_export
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
