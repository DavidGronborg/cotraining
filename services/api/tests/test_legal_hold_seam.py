"""THE LEGAL-HOLD SEAM (W10 decision 5), a wiring test since round 4 (wp9-erasure-export-retention).

Revision 0009 (slice wp9-report-block-admin) built ``legal_holds``; round 4 wired
``cotraining.adapters.legal_hold.SqlLegalHold`` over it in ``cotraining.composition.legal_hold``.
This test fails whenever a migration mentions ``legal_hold`` (the column, or the ``legal_holds``
table) while composition wires anything but ``SqlLegalHold``, so no stub can come back and leave
held data to erasure and retention silently. The adapter's reads are tested against the database
in ``tests/db/test_legal_hold_store.py``.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from cotraining import composition
from cotraining.adapters.db.engine import create_engine
from cotraining.adapters.legal_hold import SqlLegalHold
from cotraining.app.ports import LegalHold
from tests.fakes import StubLegalHold

VERSIONS = Path(__file__).resolve().parents[1] / "alembic" / "versions"
# A synthetic URL: building the engine connects to nothing.
SYNTHETIC_URL = "postgresql+asyncpg://user-synthetic@127.0.0.1/x"


def _mentions_legal_hold(versions: Path) -> list[str]:
    return sorted(
        path.name
        for path in versions.glob("*.py")
        if "legal_hold" in path.read_text(encoding="utf-8").lower()
    )


def check_seam(versions: Path, hold: LegalHold) -> None:
    """Raise when a migration has a legal hold while ``hold`` is not the SQL adapter."""
    found = _mentions_legal_hold(versions)
    if found and not isinstance(hold, SqlLegalHold):
        raise AssertionError(
            f"migrations {found} introduce a legal hold, but composition.legal_hold() wires "
            f"{type(hold).__name__}: wire SqlLegalHold (W10 decision 5, round 4)"
        )


async def test_composition_wires_the_sql_legal_hold() -> None:
    engine = create_engine(SYNTHETIC_URL)
    try:
        hold = composition.legal_hold(engine)
        assert isinstance(hold, SqlLegalHold)
        assert _mentions_legal_hold(VERSIONS), "no migration has the hold: the seam tests nothing"
        check_seam(VERSIONS, hold)
    finally:
        await engine.dispose()


def test_the_seam_fails_on_a_stub_once_a_migration_mentions_a_legal_hold(tmp_path: Path) -> None:
    # The negative control: a stub wired beside a migration that has the hold.
    (tmp_path / "0009_reports_blocks.py").write_text(
        "CREATE TABLE legal_holds (subject_kind text, subject_id uuid)\n", encoding="utf-8"
    )
    with pytest.raises(AssertionError, match="StubLegalHold"):
        check_seam(tmp_path, StubLegalHold())
