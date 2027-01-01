"""The one typed settings object: every config key of BRIEF, SPEC 6A and TECH-SPEC section 5.

This module is the only place a numeric rule may be written as a literal (AC-X1). Domain code
receives a ``Settings`` instance as an argument; ``tools/scan.py`` fails the check when one of
these defaults appears as a literal anywhere else under ``cotraining/``.

W0 settings are code defaults only: no environment override exists until a slice needs one.
"""

from __future__ import annotations

import dataclasses
import enum
from dataclasses import dataclass, field


class Weekday(enum.Enum):
    """A day of the week by name, so no weekday index joins the literal-scan set."""

    MONDAY = "monday"
    TUESDAY = "tuesday"
    WEDNESDAY = "wednesday"
    THURSDAY = "thursday"
    FRIDAY = "friday"
    SATURDAY = "saturday"
    SUNDAY = "sunday"


@dataclass(frozen=True, slots=True, kw_only=True)
class PlanLock:
    """A weekly instant in the pact's own timezone."""

    weekday: Weekday
    hour: int
    minute: int


@dataclass(frozen=True, slots=True, kw_only=True)
class IntRange:
    """An inclusive integer range."""

    min: int
    max: int


@dataclass(frozen=True, slots=True, kw_only=True)
class NotifySchedule:
    """When the schedule-driven pushes fall due (BRIEF Notifications table, SPEC 6A; W12a).

    Minutes of the day are minutes after local midnight in the pact's zone; leads and offsets are
    elapsed time. Each reminder has a catch-up bound: it is skipped once the next phase of its
    cause has begun (DECISIONS W12a, wp7-triggers-nudges). Every value is a proposal.
    """

    plan_reminder_minutes: tuple[int, ...]  # plan not set: on the plan lock's day, these times
    slot_lead_minutes: int  # slot starting: this long before the slot
    day_ending_minute: int  # day ending without proof: this time on the session's day
    verify_reminder_hours: tuple[int, ...]  # verification pending: this long after the proof
    rescue_expiring_lead_hours: int  # rescue expiring: this long before the window ends
    week_closed_minute: int  # week closed: this time on the Monday after the week
    week_closed_late_hours: int  # week closed: not sent once this long past its due instant


@dataclass(frozen=True, slots=True, kw_only=True)
class Settings:
    """All domain numbers in one frozen object."""

    # --- BRIEF: Config defaults (BRIEF:288-302); video_max_seconds is retired (SPEC:362) ---
    plan_lock: PlanLock = field(
        default_factory=lambda: PlanLock(weekday=Weekday.SUNDAY, hour=20, minute=0)
    )  # BRIEF:290 Sunday 20:00 pact time
    weekly_target_range: IntRange = field(
        default_factory=lambda: IntRange(min=1, max=6)
    )  # BRIEF:291
    upload_max_mb: int = 50  # BRIEF:293, capped by snap_max_mb for snaps (SPEC:362)
    verify_timeout_hours: int = 24  # BRIEF:294
    rescue_window_hours: int = 24  # BRIEF:295
    rescues_per_week: int = 1  # BRIEF:296
    reschedules_per_user_per_week: int = 1  # BRIEF:297
    pause_max_days: int = 14  # BRIEF:298
    nudges_per_day: int = 3  # BRIEF:299
    callout_after_minutes: int = 60  # BRIEF:300
    media_retention_days: int = 90  # BRIEF:301
    reliability_window_weeks: int = 8  # BRIEF:302

    # --- SPEC 6A: Config defaults (SPEC:345-360) ---
    snaps_per_session_min: int = 2  # SPEC:347
    snaps_per_session_max: int = 3  # SPEC:347
    snap_window_seconds: int = 120  # SPEC:348 background prompt window
    snap_edge_margin_minutes: int = 5  # SPEC:349
    snap_min_gap_minutes: int = 5  # SPEC:350
    snap_trigger_tolerance_seconds: int = 15  # SPEC:351
    dual_capture_max_gap_ms: int = 1500  # SPEC:352 sequential fallback
    snap_max_mb: int = 8  # SPEC:353
    session_min_minutes: int = 15  # SPEC:354
    session_max_hours: int = 4  # SPEC:355
    session_grace_minutes: int = 15  # SPEC:356 auto-end after the intended length
    live_snap_target_seconds: int = 10  # SPEC:357
    chat_message_max_chars: int = 500  # SPEC:358
    streak_risk_hours: int = 24  # SPEC:359
    streak_milestones: tuple[int, ...] = (2, 4, 8, 12, 26, 52)  # SPEC:360 weeks

    # --- TECH-SPEC section 5 (TECH-SPEC:118-130) ---
    # Superseded by moment_start_budget_seconds (W15b); kept for S-2's old rows.
    moment_wake_lead_seconds: int = 90  # TECH:120 job start latency budget (ADR-01)
    foreground_ack_seconds: int = 5  # TECH:121
    snap_upload_grace_seconds: int = 60  # TECH:122
    # The moment job (W15b, wp4-moment-job): see docs/DECISIONS.md W15b; proposals.
    moment_wake_interval_seconds: int = 300  # W15b decision 3: the tick's cron period (*/5)
    moment_start_budget_seconds: int = 60  # W15b decision 3: a woken execution starts within it
    moment_horizon_seconds: int = 360  # W15b decision 3: interval + start budget
    moment_late_catchup_seconds: int = 90  # W15b decision 3, W15f r2: this late still fires
    moment_wait_step_seconds: int = 1  # W15b decision 1: the in-process wait's bounded step
    moment_reread_seconds: int = 5  # W15f: the running pass re-reads the due window this often
    moment_pass_margin_seconds: int = 30  # W15f: a pass ends this long before replicaTimeout
    moment_wake_ttl_seconds: int = 30  # W15b decision 12: the doorbell message's time to live
    moment_replica_timeout_seconds: int = 600  # W15b decision 3: infra/main.bicep momentJob
    moment_queue_name: str = "moment-fires"  # W15b decision 12: infra/main.bicep var momentQueue
    upload_sas_minutes: int = 5  # TECH:123
    read_sas_minutes: int = 5  # TECH:124
    magic_link_minutes: int = 15  # TECH:125
    snap_max_pixels: int = 4_000_000  # TECH:126 decode cap (T11)
    snap_display_px: int = 1600  # TECH:127
    snap_thumb_px: int = 320  # TECH:127
    ws_heartbeat_seconds: int = 25  # TECH:128
    ws_max_connections_per_user: int = 3  # TECH:129 (T11)
    uploads_lifecycle_days: int = 1  # TECH:130 quarantine container

    # --- Media pipeline (W14a, wp4-media-pipeline): see docs/DECISIONS.md W14a; proposals ---
    snap_content_types: tuple[str, ...] = ("image/jpeg",)  # PATTERNS:83 client re-encodes to JPEG
    media_max_attempts: int = 3  # PATTERNS:54 a snap fails visibly after three tries (AC-4.3)
    media_claim_lease_seconds: int = 300  # infra media job replicaTimeout: a stale claim is retaken
    media_batch_max: int = 10  # W14a decision: snaps one media claim takes, and claims per run
    snap_jpeg_quality: int = 85  # W14a decision: the renditions' JPEG quality
    sas_start_skew_seconds: int = 60  # W14a decision: a SAS starts this early (clock skew)
    delegation_key_minutes: int = 60  # W14a decision: a user-delegation key is reused this long
    storage_request_timeout_seconds: int = 5  # W14a decision: one queue REST call's timeout
    media_retry_backoff_seconds: int = 30  # W14a rework r2 (F-M1): a released snap waits this long
    media_run_budget_seconds: int = (
        150  # W14a rework r2 (F-m6): no new claim after this, < replicaTimeout
    )

    # --- BRIEF Gamification: game projections (E6-1 to E6-3; SPEC AC-6.1 to AC-6.3) ---
    xp_session_verified: int = 10  # BRIEF:77 session verified
    xp_fast_proof_bonus: int = 5  # BRIEF:78 proof within fast_proof_minutes of slot start
    fast_proof_minutes: int = 30  # BRIEF:78
    xp_verification_given: int = 3  # BRIEF:79 verification within fast_verification_hours
    fast_verification_hours: int = 2  # BRIEF:79
    xp_rescue_session: int = 20  # BRIEF:80
    xp_perfect_week: int = 25  # BRIEF:81 both hit target, zero rescues
    xp_pact_completed: int = 100  # BRIEF:82 pact completed at full length
    level_xp_base: int = 100  # BRIEF:69, AC-6.1 level N needs base x N^exponent XP
    level_exponent: float = 1.5  # BRIEF:69, AC-6.1
    reliability_scale: int = 100  # AC-6.2 reliability is an integer 0 to scale
    badge_pact_weeks: int = 4  # BRIEF:71 4-week pact completed
    badge_streak_weeks: int = 10  # BRIEF:71 10-week streak
    badge_verifications_given: int = 50  # BRIEF:71 50 verifications given

    # --- Operational (W0): not a spec key; see docs/DECISIONS.md W0 decision 5 ---
    job_heartbeat_seconds: int = 5  # idle workers' heartbeat interval

    # --- Identity (W3, wp1-identity-api): see docs/DECISIONS.md W3 ---
    access_token_minutes: int = 15  # TECH-SPEC:20 JWT access lifetime
    refresh_token_days: int = 30  # W3 decision 4: sliding refresh lifetime
    refresh_family_max_days: int = 90  # W3 decision 4: absolute cap of one refresh family
    opaque_token_bytes: int = 32  # W3 decision 4: random bytes in a refresh or magic-link token
    signing_key_min_bytes: int = 32  # W3 decision 2: shortest accepted HS256 signing key
    dev_signin_passphrase_min_chars: int = 24  # W3 decision 9: shortest dev sign-in passphrase
    magic_link_requests_per_address: int = 3  # W3 decision 8: per address per window
    magic_link_requests_per_client: int = 10  # W3 decision 8: per client address per window
    magic_link_request_window_minutes: int = 60  # W3 decision 8: rate-limit window
    email_send_timeout_seconds: int = 10  # W14d: one ACS Email send, then it counts as failed
    display_name_max_chars: int = 50  # W3 decision 15: PATCH /me display name cap
    device_field_max_chars: int = 200  # W3 decision 15: device string field cap
    dev_signin_failures_per_window: int = 5  # W3 decision 9: failed dev sign-ins per window
    credential_field_max_chars: int = 8192  # W3 decision 20: ID token, token, passphrase cap

    # --- Pact (W4, wp2-pact-api): see docs/DECISIONS.md W4 (wp2-pact-api); proposals ---
    pact_members: int = 2  # W4 decision 11: a pact is two partners (BRIEF, AC-2.1)
    pact_length_weeks_default: int = 4  # W4 decision 11: BRIEF:40, AC-2.3 default length
    pact_length_weeks_range: IntRange = field(
        default_factory=lambda: IntRange(min=1, max=12)
    )  # W4 decision 11: accepted pact lengths in weeks (proposal)
    invite_days: int = 14  # W4 decision 11: an invite code's lifetime (proposal)
    forfeit_text_max_chars: int = 200  # W4 decision 11: forfeit text cap (proposal)
    invite_requests_per_client: int = 10  # W4 decision 11: invite previews per client per window
    invite_request_window_minutes: int = 60  # W4 decision 11: invite preview rate-limit window

    # --- Outbox (W5, wp7-outbox-pushsender): see docs/DECISIONS.md W5 (wp7); proposals ---
    quiet_hours_start_minute: int = 1320  # W5 decision 8: 22:00, minutes after local midnight
    quiet_hours_end_minute: int = 420  # W5 decision 8: 07:00, minutes after local midnight
    outbox_max_attempts: int = 5  # W5 decision 4: send attempts before a message is given up
    outbox_backoff_base_seconds: int = 60  # W5 decision 4: first retry delay, doubled per attempt
    outbox_backoff_cap_seconds: int = 3600  # W5 decision 4: the longest retry delay
    outbox_drain_batch: int = 50  # W5 decision 4: messages one drain pass sends at most

    # --- Push delivery (W14c, wp7-expo-push-sender): see docs/DECISIONS.md W14c; Expo's limits ---
    push_batch_max: int = 100  # W14c decision 2: Expo's messages per send request
    push_receipt_ids_max: int = 1000  # W14c decision 9: Expo's ids per getReceipts request
    push_request_timeout_seconds: int = 10  # W14c decision 1: one HTTPS request's timeout
    push_receipt_min_age_seconds: int = 900  # W14c decision 9: Expo: check receipts after ~15 min
    push_receipt_max_age_seconds: int = 86400  # W14c decision 9: Expo clears receipts after 24 h

    # --- Planning (W6, wp3-planning-api): see docs/DECISIONS.md W6 (wp3); proposals ---
    plan_label_max_chars: int = 80  # W6 decision 9: a planned session's label cap (proposal)
    plan_tags_max: int = 5  # W6 decision 9: preset tags per planned session (proposal)
    plan_tag_max_chars: int = 32  # W6 decision 9: one tag's length cap (proposal)

    # --- Check-in (W7, wp5-manual-checkin-api): see docs/DECISIONS.md W7 (wp5); proposals ---
    reproof_limit: int = 1  # AC-4.15: re-proofs a disputed session gets (W7 decision 9)
    dispute_reason_max_chars: int = 200  # W7 decision 9: a dispute reason's length cap (proposal)

    # --- Spike S-2 (W8, wp4-spike-s2-hosted): see docs/DECISIONS.md W8 (wp4-spike-s2-hosted) ---
    spike_s2_frame_max_bytes: int = 256  # W8 spike-s2 decision 2: largest echoed frame, bytes
    spike_s2_connections_max: int = 4  # W8 spike-s2 decision 2: open spike sockets per process
    spike_s2_connection_max_seconds: int = 10800  # W8 spike-s2 decision 2: 3 h cap per socket

    # --- Live channel (W14e, wp4-live-channel; ARCHITECTURE 4, T11): see docs/DECISIONS.md W14e;
    # proposals. ws_heartbeat_seconds and ws_max_connections_per_user above are TECH-SPEC keys ---
    ws_auth_timeout_seconds: int = 5  # ARCHITECTURE 4: an unauthenticated socket closes (proposal)
    ws_idle_seconds: int = 75  # no client frame for three heartbeats closes the socket (proposal)
    ws_max_frame_bytes: int = 2048  # largest client frame, also uvicorn's ws_max_size (proposal)
    ws_rate_frames: int = 20  # client frames allowed per rate window (proposal)
    ws_rate_window_seconds: int = 10  # the sliding window of ws_rate_frames (proposal)
    ws_max_subscriptions: int = 8  # topics one socket may follow at once (proposal)
    ws_listen_retry_seconds: int = 5  # the LISTEN connection's retry and probe interval (proposal)

    # --- Trust (W10, wp9-report-block-admin): see docs/DECISIONS.md W10 decisions ---
    report_review_hours: int = 24  # SPEC:220 AC-9.1: a report is reviewed within 24 hours
    admin_token_minutes: int = 15  # ARCHITECTURE 6: the admin token's lifetime, no refresh
    # --- Erasure, export, retention (W10, wp9-erasure-export-retention): see docs/DECISIONS.md
    # W10 (wp9-erasure-export-retention); proposals ---
    erasure_completion_days: int = 30  # AC-9.2: DELETE /me completes within 30 days (W10 item 2)
    erasure_batch: int = 10  # W10 decision 2: erasure requests one beat completes at most
    export_ttl_hours: int = 24  # W10 decision 2: how long an export zip is readable (proposal)
    retention_outbox_days: int = 30  # W10 decision 2: a sent or given-up push row (proposal)
    retention_invite_grace_days: int = 30  # W10 decision 2: unaccepted invite after expiry
    retention_magic_link_grace_hours: int = 24  # W10 decision 2: magic link after its expiry
    retention_batch: int = 500  # W10 decision 2: rows one retention step deletes at most
    # Rework round 2 (W10, wp9-erasure-export-retention-r2); proposals:
    erasure_settle_seconds: int = 60  # a request completes no sooner: an in-flight call lands first
    export_reuse_minutes: int = 60  # a ready export this young is returned again; 0 builds anew
    retention_max_pages: int = 5  # pages of held rows one retention step looks past (proposal)

    # --- Beta metrics (W12b, wp10-admin-metrics-crash; AC-10.2): see docs/DECISIONS.md W12b ---
    metrics_survival_days: int = 28  # BRIEF:385 week-4 pact survival: a pact alive at day 28
    metrics_renewal_window_hours: int = 168  # BRIEF:389 renewal rate: renewed within 7 days of end

    # --- Triggers and nudges (W12a, wp7-triggers-nudges): see docs/DECISIONS.md W12a; proposals
    notify_schedule: NotifySchedule = field(
        default_factory=lambda: NotifySchedule(
            plan_reminder_minutes=(720, 1080),  # BRIEF:338 Sunday 12:00 and 18:00
            slot_lead_minutes=30,  # BRIEF:340 30 min before slot
            day_ending_minute=1200,  # BRIEF:347 20:00 on session day
            verify_reminder_hours=(4, 20),  # BRIEF:344 4 h and 20 h after proof
            rescue_expiring_lead_hours=4,  # BRIEF:349 4 h before expiry
            week_closed_minute=420,  # BRIEF:350 Monday 07:00
            week_closed_late_hours=24,  # W12a catch-up bound (proposal)
        )
    )  # slot overdue reuses callout_after_minutes (BRIEF:346 60 min after slot start)


DEFAULTS = Settings()


def _numbers(value: object) -> set[int | float]:
    if isinstance(value, bool):
        return set()
    if isinstance(value, int | float):
        return {value}
    if isinstance(value, tuple | list):
        out: set[int | float] = set()
        for item in value:
            out |= _numbers(item)
        return out
    if dataclasses.is_dataclass(value) and not isinstance(value, type):
        out = set()
        for f in dataclasses.fields(value):
            out |= _numbers(getattr(value, f.name))
        return out
    return set()


def settings_default_values() -> frozenset[int | float]:
    """Every number in the default settings, flattened; the literal scan's reference set."""
    return frozenset(_numbers(DEFAULTS))
