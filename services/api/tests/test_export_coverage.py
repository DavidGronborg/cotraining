"""The data export covers the personal-data map (W12n, slice wp9-export-chat-messages; AC-9.2).

Every table of ``cotraining.app.erasure.model.PERSONAL_DATA_MAP`` is either exported, named in
``cotraining.adapters.db.export.EXPORTED`` with the export group that reads it, or excused, named
in ``NOT_EXPORTED`` with a reason. A later slice that adds a mapped table and leaves it out of the
export fails here until it says which. A claimed read is checked against the SQL the store runs
for that group (whole word), and a claimed group against the zip's file list, so an entry cannot
claim a read that does not happen. Pure: no database (the erasure guard in
``tests/db/test_erasure_coverage.py`` already keeps the map equal to the schema).
"""

from __future__ import annotations

import re
from collections.abc import Collection, Mapping

from cotraining.adapters.db.export import EXPORT_READS, EXPORTED, NOT_EXPORTED
from cotraining.app.erasure.model import PERSONAL_DATA_MAP
from cotraining.app.export.builder import GROUPS


def export_gaps(
    tables: Collection[str],
    exported: Mapping[str, tuple[str, str]],
    excused: Mapping[str, str],
    groups: Collection[str],
    reads: Mapping[str, str],
) -> list[str]:
    """One message per coverage problem, sorted; empty when the export covers ``tables``."""
    gaps: list[str] = []
    for table in tables:
        if table not in exported and table not in excused:
            gaps.append(f"{table}: not exported and no reason")
    for table in set(exported) & set(excused):
        gaps.append(f"{table}: both exported and excused")
    for table in (set(exported) | set(excused)) - set(tables):
        gaps.append(f"{table}: not a table of the personal-data map")
    for table, (group, name) in exported.items():
        if group not in groups:
            gaps.append(f"{table}: group {group} is not a file of the export")
        elif not re.search(rf"\b{re.escape(name)}\b", reads.get(group, "")):
            gaps.append(f"{table}: group {group} does not read {name}")
    for table, reason in excused.items():
        if not reason.strip():
            gaps.append(f"{table}: excused without a reason")
    return sorted(gaps)


def _gaps(
    *,
    tables: Collection[str] | None = None,
    exported: Mapping[str, tuple[str, str]] | None = None,
    excused: Mapping[str, str] | None = None,
) -> list[str]:
    return export_gaps(
        set(PERSONAL_DATA_MAP) if tables is None else tables,
        EXPORTED if exported is None else exported,
        NOT_EXPORTED if excused is None else excused,
        GROUPS,
        EXPORT_READS,
    )


def test_every_personal_data_table_is_exported_or_excused() -> None:
    assert _gaps() == [], (
        "a PERSONAL_DATA_MAP table needs an entry in cotraining.adapters.db.export.EXPORTED "
        "(the group that reads it) or NOT_EXPORTED (why not)"
    )


def test_the_store_reads_every_builder_group() -> None:
    assert set(EXPORT_READS) == set(GROUPS)


# --- negative controls: each adds exactly its one gap to the real tree's gaps -----------------


def _planted(
    *,
    tables: Collection[str] | None = None,
    exported: Mapping[str, tuple[str, str]] | None = None,
    excused: Mapping[str, str] | None = None,
) -> set[str]:
    """The gaps a planted case adds to the real tree's, so a new mapped table breaks no control."""
    return set(_gaps(tables=tables, exported=exported, excused=excused)) - set(_gaps())


def test_a_mapped_table_left_out_is_reported() -> None:
    exported = {t: v for t, v in EXPORTED.items() if t != "timeline_items"}
    assert _planted(exported=exported) == {"timeline_items: not exported and no reason"}


def test_a_new_mapped_table_is_reported() -> None:
    tables = {*PERSONAL_DATA_MAP, "t_synthetic"}
    assert _planted(tables=tables) == {"t_synthetic: not exported and no reason"}


def test_a_group_the_zip_has_no_file_for_is_reported() -> None:
    exported = {**EXPORTED, "partner_nudges": ("nowhere", "partner_nudges")}
    assert _planted(exported=exported) == {
        "partner_nudges: group nowhere is not a file of the export"
    }


def test_a_claimed_read_must_be_a_whole_word_of_the_sql() -> None:
    exported = {**EXPORTED, "partner_nudges": ("nudges", "partner_nudge")}
    assert _planted(exported=exported) == {
        "partner_nudges: group nudges does not read partner_nudge"
    }


def test_a_blank_reason_is_reported() -> None:
    excused = {**NOT_EXPORTED, "refresh_tokens": " "}
    assert _planted(excused=excused) == {"refresh_tokens: excused without a reason"}


def test_a_table_both_exported_and_excused_is_reported() -> None:
    excused = {**NOT_EXPORTED, "users": "synthetic reason"}
    assert _planted(excused=excused) == {"users: both exported and excused"}
