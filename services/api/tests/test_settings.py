"""The settings module: every config key of BRIEF, SPEC 6A and TECH-SPEC 5, typed, defaulted."""

import dataclasses

import pytest

from cotraining.settings import (
    DEFAULTS,
    IntRange,
    NotifySchedule,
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
    # BRIEF Gamification: game projections (E6-1 to E6-3)
    "xp_session_verified": (int, 10),
    "xp_fast_proof_bonus": (int, 5),
    "fast_proof_minutes": (int, 30),
    "xp_verification_given": (int, 3),
    "fast_verification_hours": (int, 2),
    "xp_rescue_session": (int, 20),
    "xp_perfect_week": (int, 25),
    "xp_pact_completed": (int, 100),
    "level_xp_base": (int, 100),
    "level_exponent": (float, 1.5),
    "reliability_scale": (int, 100),
    "badge_pact_weeks": (int, 4),
    "badge_streak_weeks": (int, 10),
    "badge_verifications_given": (int, 50),
    # Operational (W0)
    "job_heartbeat_seconds": (int, 5),
    # Identity (W3)
    "access_token_minutes": (int, 15),
    "refresh_token_days": (int, 30),
    "refresh_family_max_days": (int, 90),
    "opaque_token_bytes": (int, 32),
    "signing_key_min_bytes": (int, 32),
    "dev_signin_passphrase_min_chars": (int, 24),
    "magic_link_requests_per_address": (int, 3),
    "magic_link_requests_per_client": (int, 10),
    "magic_link_request_window_minutes": (int, 60),
    "email_send_timeout_seconds": (int, 10),
    "display_name_max_chars": (int, 50),
    "device_field_max_chars": (int, 200),
    "dev_signin_failures_per_window": (int, 5),
    "credential_field_max_chars": (int, 8192),
    # Pact (W4, wp2-pact-api)
    "pact_members": (int, 2),
    "pact_length_weeks_default": (int, 4),
    "pact_length_weeks_range": (IntRange, IntRange(min=1, max=12)),
    "invite_days": (int, 14),
    "forfeit_text_max_chars": (int, 200),
    "invite_requests_per_client": (int, 10),
    "invite_request_window_minutes": (int, 60),
    # Outbox (W5, wp7-outbox-pushsender)
    "quiet_hours_start_minute": (int, 1320),
    "quiet_hours_end_minute": (int, 420),
    "outbox_max_attempts": (int, 5),
    "outbox_backoff_base_seconds": (int, 60),
    "outbox_backoff_cap_seconds": (int, 3600),
    "outbox_drain_batch": (int, 50),
    "push_batch_max": (int, 100),
    "push_receipt_ids_max": (int, 1000),
    "push_request_timeout_seconds": (int, 10),
    "push_receipt_min_age_seconds": (int, 900),
    "push_receipt_max_age_seconds": (int, 86400),
    # Planning (W6, wp3-planning-api)
    "plan_label_max_chars": (int, 80),
    "plan_tags_max": (int, 5),
    "plan_tag_max_chars": (int, 32),
    # Check-in (W7, wp5-manual-checkin-api)
    "reproof_limit": (int, 1),
    "dispute_reason_max_chars": (int, 200),
    # Spike S-2 (W8, wp4-spike-s2-hosted)
    "spike_s2_frame_max_bytes": (int, 256),
    "spike_s2_connections_max": (int, 4),
    "spike_s2_connection_max_seconds": (int, 10800),
    # Trust (W10, wp9-report-block-admin)
    "report_review_hours": (int, 24),
    "admin_token_minutes": (int, 15),
    # Erasure, export, retention (W10, wp9-erasure-export-retention)
    "erasure_completion_days": (int, 30),
    "erasure_batch": (int, 10),
    "export_ttl_hours": (int, 24),
    "retention_outbox_days": (int, 30),
    "retention_invite_grace_days": (int, 30),
    "retention_magic_link_grace_hours": (int, 24),
    "retention_batch": (int, 500),
    # Erasure, export, retention rework round 2 (W10, wp9-erasure-export-retention-r2)
    "erasure_settle_seconds": (int, 60),
    "export_reuse_minutes": (int, 60),
    "retention_max_pages": (int, 5),
    # W12b (wp10-admin-metrics-crash): beta metrics windows
    "metrics_survival_days": (int, 28),
    "metrics_renewal_window_hours": (int, 168),
    # Triggers and nudges (W12a, wp7-triggers-nudges): one nested key, proposals
    "notify_schedule": (
        NotifySchedule,
        NotifySchedule(
            plan_reminder_minutes=(720, 1080),
            slot_lead_minutes=30,
            day_ending_minute=1200,
            verify_reminder_hours=(4, 20),
            rescue_expiring_lead_hours=4,
            week_closed_minute=420,
            week_closed_late_hours=24,
        ),
    ),
}


def test_exactly_the_expected_keys() -> None:
    names = [f.name for f in dataclasses.fields(Settings)]
    assert sorted(names) == sorted(EXPECTED)
    # 39 spec keys + 14 game keys + 14 identity keys + job_heartbeat_seconds + 7 pact keys
    # (identity: 13 of W3 + email_send_timeout_seconds of W14d)
    # + 6 outbox keys + 3 planning keys + 2 check-in keys + 3 spike keys + 2 trust keys
    # + 10 erasure keys + 2 metrics keys (W12b) + 1 notify schedule key (W12a)
    # + 5 push keys (W14c), + 1 email sender key (W14d)
    assert len(names) == 109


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


@pytest.mark.parametrize("key", ["erasure_settle_seconds", "export_reuse_minutes"])
def test_round_two_windows_are_not_negative(key: str) -> None:
    assert getattr(DEFAULTS, key) >= 0


def test_retention_reads_at_least_one_page() -> None:
    assert DEFAULTS.retention_max_pages >= 1


def test_the_notify_schedule_is_flattened_into_the_literal_scan_set() -> None:
    # Its minutes of the day join the scan's reference set, as plan_lock's hour does (W12a).
    values = settings_default_values()
    for number in (720, 1080, 1200, 420, 30, 4, 20, 24):
        assert number in values
    schedule = DEFAULTS.notify_schedule
    assert list(schedule.plan_reminder_minutes) == sorted(schedule.plan_reminder_minutes)
    assert list(schedule.verify_reminder_hours) == sorted(schedule.verify_reminder_hours)
    assert schedule.verify_reminder_hours[-1] < DEFAULTS.verify_timeout_hours
    assert schedule.rescue_expiring_lead_hours < DEFAULTS.rescue_window_hours
