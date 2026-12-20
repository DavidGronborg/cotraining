Source: delivery/cotraining/design/TECH-SPEC.md section 3, ADR-01

# ADR 0001: Moment scheduler: delayed queue message and a moment job

- **Status:** Proposed, for David at the architecture gate (it changes SPEC section 5's service list: a third job and a second queue).

## Context

AC-4.7 needs a moment to trigger within `snap_trigger_tolerance_seconds` (15) of a secret time, also when no phone is connected; the brief's only scheduler (`tick`) runs every 5 minutes; nothing may be always on without David's approval.

## Decision

At Start the API draws the moments (pure function, CSPRNG) and stores `fire_at` in a column the API role can write but not read. For each moment it puts `{moment_id}` on `moment-fires` with visibility `fire_at - moment_wake_lead_seconds` (90). A `moment` job execution starts on the message, reads `fire_at` (job role), sleeps until it, performs the conditional transition `scheduled -> triggered` (first writer wins, AC-X3), notifies, waits `foreground_ack_seconds` for an ack, otherwise sends the snap-now push, stays until the window plus grace to process the pair, and exits. `fire_at` replaces SPEC 6A's `drawn_offset_s` (same secret, stored as an instant).

## Consequences

Nothing always on; precision depends on job start latency staying under the lead (S-2). A late start is detected (`triggered_at - fire_at` is logged as a metric) and the window always runs from the actual trigger. The `Scheduler` port has a second adapter, `PgScheduler`, used locally and by the hybrid fallback.

## Confirmation

S-2 (50 fires within 15 s); AC-4.6 and AC-4.7 tests; a test that the API role cannot `SELECT fire_at`.
