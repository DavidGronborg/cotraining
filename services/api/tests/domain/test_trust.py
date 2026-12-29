"""The pure trust rules (AC-9.1): the 24-hour review target and the closed code lists."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

from cotraining.domain.trust import (
    HoldSubjectKind,
    ReportOutcome,
    ReportReason,
    ReportStatus,
    ReportTargetKind,
    due_at,
    is_overdue,
)
from cotraining.settings import DEFAULTS

FILED = datetime(2026, 12, 28, 9, 30, tzinfo=UTC)


def test_due_at_is_the_review_target_after_filing() -> None:
    assert DEFAULTS.report_review_hours == 24
    assert due_at(FILED, DEFAULTS) == FILED + timedelta(hours=24)


def test_overdue_from_the_due_instant_on_never_before() -> None:
    due = due_at(FILED, DEFAULTS)
    assert is_overdue(due, due - timedelta(seconds=1)) is False
    assert is_overdue(due, due) is True
    assert is_overdue(due, due + timedelta(days=1)) is True


def test_code_lists_equal_the_migration_checks() -> None:
    # The CHECK literals of revision 0009 (ck_reports_target_kind, _reason, _status, _outcome,
    # ck_legal_holds_subject_kind): a value added here needs a revision that widens the CHECK.
    assert {k.value for k in ReportTargetKind} == {"profile", "session"}
    assert {r.value for r in ReportReason} == {"harassment", "unsafe", "other"}
    assert {s.value for s in ReportStatus} == {"open", "closed"}
    assert {o.value for o in ReportOutcome} == {"no_action", "action_taken"}
    assert {h.value for h in HoldSubjectKind} == {"report_target"}


def test_no_snap_or_chat_target_before_the_wp4_gate() -> None:
    # D6, cotraining-D9: snaps and chat messages do not exist yet.
    assert "snap" not in {k.value for k in ReportTargetKind}
    assert "chat_message" not in {k.value for k in ReportTargetKind}
