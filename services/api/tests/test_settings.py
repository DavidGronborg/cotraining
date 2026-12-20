"""The settings module: every config key of BRIEF, SPEC 6A and TECH-SPEC 5, typed, defaulted."""

import dataclasses

import pytest

from cotraining.settings import (
    DEFAULTS,
    IntRange,
    PlanLock,
    Settings,
    Weekday,
    settings_default_values,
)

# key -> (type, default). Sources: BRIEF:288-302, SPEC:345-360, TECH-SPEC:118-130.
EXPECTED: dict[str, tuple[type, object]] = {
    # BRIEF: Config defaults (video_max_seconds is retired by SPEC 6A)
    "plan_lock": (PlanLock, PlanLock(weekday=Weekday.SUNDAY, hour=20, minute=0)),
    "weekly_target_range": (IntRange, IntRange(min=1, max=6)),
    "upload_max_mb": (int, 50),
    "verify_timeout_hours": (int, 24),
    "rescue_window_hours": (int, 24),
    "rescues_per_week": (int, 1),
    "reschedules_per_user_per_week": (int, 1),
    "pause_max_days": (int, 14),
    "nudges_per_day": (int, 3),
    "callout_after_minutes": (int, 60),
    "media_retention_days": (int, 90),
    "reliability_window_weeks": (int, 8),
    # SPEC 6A
    "snaps_per_session_min": (int, 2),
    "snaps_per_session_max": (int, 3),
    "snap_window_seconds": (int, 120),
    "snap_edge_margin_minutes": (int, 5),
    "snap_min_gap_minutes": (int, 5),
    "snap_trigger_tolerance_seconds": (int, 15),
    "dual_capture_max_gap_ms": (int, 1500),
    "snap_max_mb": (int, 8),
    "session_min_minutes": (int, 15),
    "session_max_hours": (int, 4),
    "session_grace_minutes": (int, 15),
    "live_snap_target_seconds": (int, 10),
    "chat_message_max_chars": (int, 500),
    "streak_risk_hours": (int, 24),
    "streak_milestones": (tuple, (2, 4, 8, 12, 26, 52)),
    # TECH-SPEC section 5
    "moment_wake_lead_seconds": (int, 90),
    "foreground_ack_seconds": (int, 5),
    "snap_upload_grace_seconds": (int, 60),
    "upload_sas_minutes": (int, 5),
    "read_sas_minutes": (int, 5),
    "magic_link_minutes": (int, 15),
    "snap_max_pixels": (int, 4_000_000),
    "snap_display_px": (int, 1600),
    "snap_thumb_px": (int, 320),
    "ws_heartbeat_seconds": (int, 25),
    "ws_max_connections_per_user": (int, 3),
    "uploads_lifecycle_days": (int, 1),
    # Operational (W0)
    "job_heartbeat_seconds": (int, 5),
}


def test_exactly_the_expected_keys() -> None:
    names = [f.name for f in dataclasses.fields(Settings)]
    assert sorted(names) == sorted(EXPECTED)
    assert len(names) == 40  # 39 spec keys + job_heartbeat_seconds


@pytest.mark.parametrize("key", sorted(EXPECTED))
def test_each_key_has_its_type_and_default(key: str) -> None:
    expected_type, expected_default = EXPECTED[key]
    value = getattr(Settings(), key)
    assert type(value) is expected_type
    assert value == expected_default


def test_retired_key_is_absent() -> None:
    assert not hasattr(Settings(), "video_max_seconds")


def test_settings_is_frozen() -> None:
    with pytest.raises(dataclasses.FrozenInstanceError):
        DEFAULTS.snap_window_seconds = 1  # type: ignore[misc]


def test_defaults_is_the_default_instance() -> None:
    assert DEFAULTS == Settings()


def test_default_values_are_the_flattened_numbers() -> None:
    values = settings_default_values()
    for number in (20, 0, 1, 6, 50, 24, 120, 1500, 4_000_000, 26, 52, 5):
        assert number in values
    assert all(isinstance(v, int | float) and not isinstance(v, bool) for v in values)
    assert "sunday" not in values  # type: ignore[comparison-overlap]
