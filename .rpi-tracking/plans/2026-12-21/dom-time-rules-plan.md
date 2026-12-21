<!-- markdownlint-disable-file -->
<!-- skill: rpi-plan 1.1.0 | 9902e1db174e | workflow: wf-wave run wf-wave-wp2-event-store-roles | agent: plan:dom-time-rules -->
# Implementation Plan: dom-time-rules (pure time rules for planning)

**Research:** `.rpi-tracking/research/2026-12-21/dom-time-rules-research.md`
**Date:** 2026-12-21
**Task kind:** new - no time-rule module exists (research Start Gates; STAGE-INPUT `taskKind`)
Recurrence verdict: DOWN - deadlines and locks computed wrong across DST or half-hour zones go down because every planning rule converts local wall time through one shared zone function pinned by DST tests and a recorded negative control

Repository: worktree `C:/dev/af-wt/dom-time-rules` of `C:/dev/cotraining` (branch `run/dom-time-rules`, base commit 50b18a6). Commands come from that repository's `CLAUDE.md` and `services/api/AGENTS.md`, never the platform's. Every path below is relative to the worktree. Planned unattended: assumptions are logged under Open Decisions and in the result.

## Overview

Add two pure domain modules, `cotraining/domain/zone_time.py` and `cotraining/domain/planning_rules.py`, with test-first tests (DST in Europe/Copenhagen, the half-hour zones Asia/Kolkata and Australia/Adelaide, week and deadline edges) that compute plan lock, auto-plan, reschedule rules and deadlines in the pact's IANA zone from an injected `now`.

## Objectives

### User Requirements

- "Build the pure time rules in services/api/cotraining/domain/: plan lock, auto-plan, reschedule rules and deadlines, all computed in the user's IANA time zone from an injected `now` (zoneinfo from the standard library)." — Source: STAGE-INPUT task
- "Test first, including DST transitions (spring forward and fall back in Europe/Copenhagen), a zone with a non-whole-hour offset (for example Asia/Kolkata or Australia/Adelaide), week boundaries and deadline edges." — Source: STAGE-INPUT task; SPEC.md:108 AC-X5
- "No I/O, no new dependency (no hypothesis)." — Source: STAGE-INPUT task; services/api/AGENTS.md Boundaries
- "Settings keys by parameter from cotraining.settings, never literals; do not edit settings.py: a missing key becomes a parameter recorded in DECISIONS.md." — Source: STAGE-INPUT task
- "Record unattended decisions in docs/DECISIONS.md under a heading `W2 decisions (slice dom-time-rules, 2026-12-21)`." — Source: STAGE-INPUT task
- File ownership: new modules under `services/api/cotraining/domain/`, tests under `services/api/tests/domain/`; no edit to `domain/__init__.py`, `snap_window.py`, `settings.py`, `pyproject.toml`, `uv.lock`, `scripts/check.mjs` or anything outside `services/api` (`docs/DECISIONS.md` is the one named exception). — Source: STAGE-INPUT task
- Verification: `node scripts/check.mjs` exits 0; DST and non-whole-hour tests pass; negative control (naive UTC instead of zone-aware) makes a DST test fail, then restore. — Source: STAGE-INPUT task
- AC-3.1 to AC-3.4 as far as the rules go: lock at `plan_lock` in a non-UTC zone across DST, second run a no-op; no plan at lock means last week's days; at most `reschedules_per_user_per_week`, only before the slot starts, unapproved means the original stands. — Source: SPEC.md:144-147 (research Evidence, Delivery record)

### Derived Objectives

- The domain takes a `tzinfo` argument and never resolves a zone key itself (no tz-database I/O; this environment has none). — Derived from: research §Selected Approach, §Evidence last Codebase bullet
- A test-only rule-based `tzinfo` (`tests/domain/zones.py`) implements the real Copenhagen, Kolkata and Adelaide rules so the AC-X5 tests run here, with a `ZoneInfo` cross-check that runs wherever tz data exists. — Derived from: research §Selected Approach, Alternatives B and C
- One gap/overlap policy (PEP 495 `fold=0`): a nonexistent wall time shifts forward by the gap, an ambiguous one takes its first occurrence. — Derived from: research §Selected Approach point 1
- Every public function returns an aware UTC `datetime` and normalises its inputs to UTC before comparing or subtracting. — Derived from: research §Selected Approach point 9; Python's intra-zone arithmetic ignores offsets (Risks)
- No literal from `settings_default_values()` under `cotraining/` (the scan set includes 24, 60, 20, 6, 5, 4, 3, 2; 7 is absent); weekday indices come from the `Weekday` enum. — Derived from: research §Selected Approach point 3; settings.py:115-126

## Root Cause and Fix

N/A - new work: there is no defect; the slice adds rules that do not exist yet.

## Context

### Files this plan touches

- `services/api/tests/domain/zones.py` — add: test-only rule-based `tzinfo` zones (`COPENHAGEN`, `KOLKATA`, `ADELAIDE`)
- `services/api/tests/domain/test_zones.py` — add: tests of the test zones, plus the `ZoneInfo` cross-check (skips only when tz data is absent)
- `services/api/tests/domain/test_zone_time.py` — add: tests for `zone_time`
- `services/api/tests/domain/test_planning_rules.py` — add: tests for `planning_rules`
- `services/api/cotraining/domain/zone_time.py` — add: zone arithmetic
- `services/api/cotraining/domain/planning_rules.py` — add: plan lock, auto-plan, reschedule, deadlines
- `docs/DECISIONS.md` — modify: append the `W2 decisions (slice dom-time-rules, 2026-12-21)` section before `## David's decisions`
- `services/api/cotraining/domain/snap_window.py` — read-only reference (module shape, `_require_aware`)
- `services/api/cotraining/settings.py` — read-only reference (`Weekday`, `PlanLock`, `IntRange`, keys)
- `services/api/tests/fakes.py` — read-only reference (`FixedClock`)
- `services/api/tests/domain/test_snap_window.py` — read-only reference (test style)
- `services/api/tools/scan.py`, `services/api/tools/scan_allowlist.py` — read-only reference (what the scan flags)

### Standards to follow

- `CLAUDE.md` (worktree root) — commands; synthetic data only; D6 bounds; no remote.
- `services/api/AGENTS.md` — domain purity, test first with `tests/fakes.py`, the literal scan, no inline waivers.
- `services/api/pyproject.toml` — ruff E, F, W, I, B, UP, S at line length 100; `mypy --strict` over `cotraining`, `tools`, `tests`.
- `docs/DECISIONS.md` W0-W1b sections — decision section format: heading, the "Taken unattended on the plan's recommendation; David may override any of them." line, numbered bold-titled items.
- PEP 495 (`fold`) — gap and overlap semantics of `utcoffset`.

### External dependencies

- Python 3.12 standard library only: `datetime`, `zoneinfo` (cross-check test only), `dataclasses`, `enum`. No new package (task: no new dependency, no hypothesis).
- Install before checks (task: fresh worktree): `uv sync --project services/api` (already run by research) and `npm ci` at the root (needed by the contracts and mobile steps of `check.mjs`). `infra/verify.mjs` needs the Bicep CLI via `az bicep`; `az` is on PATH.

## Adjacent Code

- `services/api/cotraining/domain/snap_window.py:11-28` — has a private `_require_aware`; it does not change (owned by `dom-moment-draw`, forbidden here). `zone_time.require_aware` is a new public copy; folding the two is left to whoever absorbs `snap_window`.
- `services/api/cotraining/domain/__init__.py:1-7` — package docstring only, no re-exports; it does not change (forbidden). Callers import `cotraining.domain.zone_time` and `cotraining.domain.planning_rules` directly.
- `services/api/cotraining/settings.py:19-36,60-80` — `Weekday`, `PlanLock`, `IntRange` and the keys these rules read; read, never edited.
- `services/api/tools/scan.py:20-35` and `tools/scan_allowlist.py:15-23` — decide which literals and imports pass; not edited (outside ownership), so the code must pass them as they are.
- Other W2 slices — `dom-moment-draw` owns `snap_window.py`; the event-store and role slices own their own modules. This slice adds only new files, so no file overlaps.

## Simplest Version Considered

The smallest change is one module with `plan_lock_at` and the four deadline functions taking a `ZoneInfo` key, tested with `ZoneInfo`. It fails here: the project environment has no tz database (`ZoneInfoNotFoundError` for all three zones), and adding `tzdata` needs `pyproject.toml` and `uv.lock`, which this slice may not edit. So the plan adds (a) the `tzinfo`-argument contract, (b) a test-only rule zone so AC-X5's DST and half-hour tests run and the negative control is possible, and (c) the auto-plan and reschedule rules the task names. The zone arithmetic is a separate module because week close (WP5) and later slices reuse it (research Alternative D; a judgement).

## Implementation Checklist

### [ ] Phase 1: Test zones

<!-- parallelizable: false -->

- [ ] Step 1.1: Add `services/api/tests/domain/zones.py`: a `RuleZone(tzinfo)` class built from a standard offset, a daylight offset (or none) and a function giving a year's two transition instants in UTC; implement `utcoffset(dt)` honouring `dt.fold` (unique wall time: its offset; ambiguous wall time: `fold=0` gives the earlier occurrence, the larger offset; nonexistent wall time: `fold=0` gives the pre-transition standard offset, `fold=1` the daylight offset), `dst`, `tzname`, and an explicit `fromutc` (UTC instant plus the offset in force). Export `COPENHAGEN` (+01:00/+02:00, last Sunday of March 01:00 UTC to last Sunday of October 01:00 UTC), `ADELAIDE` (+09:30/+10:30, daylight from the first Sunday of October 02:00 standard local to the first Sunday of April 03:00 daylight local, the southern-hemisphere wrap across the new year), `KOLKATA` (+05:30, no daylight). Module docstring: test-only, mirrors IANA rules for 2025-2029, never imported by `cotraining`.
  - Why: research §Selected Approach (test-only rule zone), §Evidence (no tz data); user requirement: DST and non-whole-hour tests must pass
  - Success: `zones.py` imports; mypy strict passes on it
  - Validation: `uv run --directory services/api mypy`
- [ ] Step 1.2: Add `services/api/tests/domain/test_zones.py`: (a) known offsets at fixed synthetic instants, among them Copenhagen 2027-03-28 00:59:59Z +01:00 and 01:00:00Z +02:00, 2026-10-25 00:59:59Z +02:00 and 01:00:00Z +01:00, Adelaide 2026-10-03 16:29:59Z +09:30 and 16:30:00Z +10:30, Adelaide 2027-04-03 16:30:00Z +09:30, Kolkata +05:30 all year; (b) fold behaviour on Copenhagen 2027-03-28 02:30 (gap) and 2026-10-25 02:30 (overlap); (c) a `ZoneInfo` cross-check that, for each of the three keys, compares `utcoffset` of `RuleZone` and `ZoneInfo` on every hour and half hour from 2026-01-01 to 2028-12-31 UTC, calling `pytest.skip` with the reason "no tz database in this environment (DECISIONS W2 decision 1)" only when `ZoneInfo(key)` raises `ZoneInfoNotFoundError`.
  - Why: research §Selected Approach ("a `ZoneInfo` cross-check proves the production zone type agrees wherever tz data is present")
  - Success: (a) and (b) pass; (c) passes or skips with that reason, never fails
  - Validation: `uv run --directory services/api pytest tests/domain/test_zones.py`

### [ ] Phase 2: Zone arithmetic, test first

<!-- parallelizable: false -->

- [ ] Step 2.1: Add `services/api/tests/domain/test_zone_time.py` before the module exists and run it red. Cases: `require_aware` rejects a naive `datetime`; `local_to_utc` table (Copenhagen gap 2027-03-28 02:30 → 01:30Z = 03:30 local; overlap 2026-10-25 02:30 → 00:30Z, first occurrence; ordinary 2026-12-21 10:00 → 09:00Z; Kolkata 2026-12-21 00:00 → 2026-12-20 18:30Z; Adelaide 2026-10-04 02:30 gap → 2026-10-03 17:00Z; Adelaide 2027-04-04 02:30 overlap → 2027-04-03 16:00Z); `week_start` and `week_end` for `now` in an ordinary week, in the spring-forward week (end − start = 167 h) and the fall-back week (169 h); a `now` of Sunday 23:59:59 local and Monday 00:00:00 local in Copenhagen; a `now` that is Monday locally but Sunday in UTC (Kolkata Monday 2026-12-21 03:00 local = Sunday 21:30Z) and the reverse for a zone west of UTC built from `timezone(timedelta(hours=-5))`; `next_day_start` across the two Copenhagen transition days (23 h and 25 h days); every result is UTC (`result.utcoffset() == timedelta(0)`).
  - Why: user requirement (test first; DST; non-whole-hour; week boundaries); research §Selected Approach points 1-2; services/api/AGENTS.md "Test first"
  - Success: the file fails with `ModuleNotFoundError` for `cotraining.domain.zone_time` before Step 2.2 (red recorded in the changes log)
  - Validation: `uv run --directory services/api pytest tests/domain/test_zone_time.py`
- [ ] Step 2.2: Add `services/api/cotraining/domain/zone_time.py`: `require_aware(value, name)`; `as_utc(value)` (aware check, then `.astimezone(UTC)`); `local_to_utc(day: date, at: time, tz: tzinfo) -> datetime` = `datetime.combine(day, at, tzinfo=tz)` (fold 0) then `.astimezone(UTC)`; `local_date(instant, tz) -> date`; `week_start_date(instant, tz)` = local date minus `timedelta(days=local.weekday())`; `week_start(instant, tz)` = `local_to_utc(week_start_date, time.min, tz)`; `week_end(instant, tz)` = `local_to_utc(week_start_date + timedelta(weeks=1), time.min, tz)`; `next_day_start(day, tz)` = `local_to_utc(day + timedelta(days=1), time.min, tz)`; `weekday_of(day) -> Weekday` via `list(Weekday)[day.weekday()]`; `date_in_week(week_start_day, weekday)` = start day plus `timedelta(days=list(Weekday).index(weekday))`. No integer literal other than 0 and 1; no `time` module import (`from datetime import time` only); module docstring states the fold-0 policy and "add to the date, never to a local aware datetime".
  - Why: research §Selected Approach points 1-3 and Implementation impact
  - Success: Step 2.1's tests pass; `python -m tools.scan` reports nothing for this file
  - Validation: `uv run --directory services/api pytest tests/domain/test_zone_time.py` and `uv run --directory services/api python -m tools.scan`

### [ ] Phase 3: Planning rules, test first

<!-- parallelizable: false -->

- [ ] Step 3.1: Add `services/api/tests/domain/test_planning_rules.py` before the module exists and run it red. Groups:
  - Plan lock: `plan_lock_at` for the week starting 2027-03-29 in Copenhagen is Sunday 2027-03-28 20:00 CEST = 18:00Z (the spring-forward day), and for the week starting 2026-10-26 is 2026-10-25 20:00 CET = 19:00Z (the fall-back day); each converts back to exactly 20:00 local; Adelaide on 2026-10-04 (its spring-forward day) = 09:30Z; Kolkata = 14:30Z; a `Settings(plan_lock=PlanLock(weekday=Weekday.SATURDAY, hour=9, minute=15))` override moves it (follows the setting); `decide_lock` gives `NOT_YET` at lock − 1 s, `LOCK` at lock and at lock + 1 s, `ALREADY_LOCKED` when `already_locked` is true (the AC-3.2 no-op on a second run).
  - Auto-plan: `slot_template(start_at, tz, label, tags)` round-trips weekday and local start; `auto_plan` with last-week templates more than, equal to, fewer than the target and none (truncation drops the latest; `shortfall` = target − placed, never negative; zero templates gives an empty plan and `shortfall` = target); a template at 02:30 on the Sunday of the spring-forward week placed at 03:30 local; output sorted by `start_at`; a target outside `settings.weekly_target_range` raises `ValueError`.
  - Reschedule: `check_reschedule` returns `ALLOWED`, or `SLOT_STARTED` at `now == slot_start` and after, `QUOTA_EXHAUSTED` at `used == reschedules_per_user_per_week` (and allowed one below, with a `Settings` override of 2 to prove it follows the setting), `NEW_IN_PAST` for `new_start <= now`, `NEW_OUTSIDE_WEEK` when the new start is at or after the next local Monday 00:00 (a new start one second before it is allowed); reasons checked in that order. `resolve_reschedule` returns the new start when approved at `slot_start − 1 s`, and the original when approved at `slot_start` or later (approval must be strictly before the slot starts) or not approved (`approved_at=None`).
  - Deadlines: `slot_overdue_at` = slot start + `callout_after_minutes`; `day_close_at` = the next local midnight, checked on both Copenhagen transition days and in Kolkata; `verify_deadline` = submitted + `verify_timeout_hours` as elapsed time (submitted 2026-10-24 22:00 CEST = 20:00Z ends 2026-10-25 20:00Z = 21:00 CET, not 22:00 local); `is_past(now, deadline)` true at the deadline and false one second before; `rescue_deadline` = missed + `rescue_window_hours`; `week_close_at(week_end, rescue_deadlines)` = the latest of the week end and every rescue deadline, and the week end when there are none; each follows a `Settings` override.
  - Every input fixture is a synthetic instant; naive inputs raise `ValueError`.
  - Why: user requirement (plan lock, auto-plan, reschedule, deadlines; test first); SPEC.md:144-147 AC-3.1 to 3.4; research §Selected Approach points 6-9; BRIEF.md:53-58, :304
  - Success: the file fails with `ModuleNotFoundError` for `cotraining.domain.planning_rules` before Step 3.2 (red recorded in the changes log)
  - Validation: `uv run --directory services/api pytest tests/domain/test_planning_rules.py`
- [ ] Step 3.2: Add `services/api/cotraining/domain/planning_rules.py`, importing from `zone_time` and `cotraining.settings`, `Settings` as the last positional argument (snap_window.py pattern):
  - `LockDecision` enum (`NOT_YET`, `LOCK`, `ALREADY_LOCKED`); `plan_lock_at(week_start_day: date, tz, settings)` = `local_to_utc(week_start_day − timedelta(days=len(Weekday) − list(Weekday).index(settings.plan_lock.weekday)), time(settings.plan_lock.hour, settings.plan_lock.minute), tz)`; `decide_lock(now, lock_at, already_locked) -> LockDecision`.
  - `SlotTemplate(weekday, local_start: time, label: str, tags: tuple[str, ...])` and `PlacedSlot(start_at: datetime, label, tags)` frozen dataclasses; `AutoPlan(slots: tuple[PlacedSlot, ...], shortfall: int)`; `slot_template(start_at, tz, label, tags)`; `auto_plan(last_week: Sequence[SlotTemplate], week_start_day, target, tz, settings) -> AutoPlan`.
  - `RescheduleCheck` enum (`ALLOWED`, `SLOT_STARTED`, `QUOTA_EXHAUSTED`, `NEW_IN_PAST`, `NEW_OUTSIDE_WEEK`); `check_reschedule(now, slot_start, new_start, used_this_week, tz, settings)`; `resolve_reschedule(slot_start, new_start, approved_at: datetime | None) -> datetime`.
  - `slot_overdue_at(slot_start, settings)`, `day_close_at(day, tz)`, `verify_deadline(submitted_at, settings)`, `rescue_deadline(missed_at, settings)`, `week_close_at(week_end, rescue_deadlines)`, `is_past(now, deadline)`.
  - Durations as `timedelta(minutes=settings.callout_after_minutes)` and `timedelta(hours=settings.verify_timeout_hours)` / `rescue_window_hours`; every result UTC; no literal other than 0 and 1.
  - Why: research §Selected Approach points 3-9 and Implementation impact; user requirement (settings keys by parameter)
  - Success: Step 3.1's tests pass; the scan reports nothing
  - Validation: `uv run --directory services/api pytest tests/domain/test_planning_rules.py` and `uv run --directory services/api python -m tools.scan`

### [ ] Phase 4: Decisions record

<!-- parallelizable: false -->

- [ ] Step 4.1: In `docs/DECISIONS.md`, insert `## W2 decisions (slice dom-time-rules, 2026-12-21)` after the W1b section and before `## David's decisions`, with the line "Taken unattended on the plan's recommendation; David may override any of them." and the numbered decisions: 1 tz data (domain takes a `tzinfo`; no tz database in the uv environment or, by its base image, the container; the integrator adds `tzdata` as a runtime dependency to `pyproject.toml` and `uv.lock`; until then the DST tests run on the test-only rule zones and the `ZoneInfo` cross-check skips); 2 lock week (the lock for week W is the last `plan_lock` instant before W's Monday 00:00); 3 half-open week, Monday 00:00 inclusive to next Monday 00:00 exclusive; 4 gap and overlap policy (fold 0); 5 elapsed versus wall-clock (verify, rescue and call-out are elapsed; week, day and lock are wall-clock); 6 reschedule (same pact week only, approval strictly before the slot starts, quota counts approved and pending requests); 7 auto-plan (truncate to the target dropping the latest, report a shortfall, invent no days); 8 missing keys (none was needed: the week-recap time and quiet hours are WP7 and not computed here; any future number without a key becomes a keyword parameter, never a literal or a `settings.py` edit).
  - Why: user requirement (record unattended decisions under that heading; missing key recorded); research §Open Decisions 1-6
  - Success: the heading exists exactly once; `test_layout.py` still passes
  - Validation: `grep -c "^## W2 decisions (slice dom-time-rules, 2026-12-21)$" docs/DECISIONS.md` prints 1

### [ ] Phase 5: Validation

<!-- parallelizable: false -->

- [ ] Step 5.1: Install if absent (`uv sync --project services/api`, `npm ci`), then run project-wide validation from the worktree root.
  - Commands: `node scripts/check.mjs` (exit 0); `uv run --directory services/api pytest tests/domain -q` (all pass; the cross-check may skip, with its reason)
- [ ] Step 5.2: Negative control. Copy `services/api/cotraining/domain/zone_time.py` to the scratchpad and record its sha256. Replace the body of `local_to_utc` with naive UTC (`return datetime.combine(day, at, tzinfo=UTC)`); run `uv run --directory services/api pytest tests/domain/test_planning_rules.py tests/domain/test_zone_time.py`; record that the Copenhagen DST lock tests and the Kolkata tests fail (name them in the changes log). Restore by copying the saved file back, because the file is untracked and `git checkout --` cannot restore it; confirm the sha256 matches the recorded one and rerun the two files green.
  - Why: user requirement (negative control); platform memory "Verify the verification step"
- [ ] Step 5.3: Fix minor issues inline (ruff format, import order, mypy annotations).
- [ ] Step 5.4: For anything beyond minor (a rule the spec contradicts, a scan finding that needs an allowlist entry, `check.mjs` red on a step this slice did not touch): stop, document it in the changes log, hand back to Review.

## Success Criteria

### Automated (scriptable — Implement runs the command)

- The whole check is green — Command: `node scripts/check.mjs` (exit 0) — Traces to: user requirement (verification)
- DST and non-whole-hour tests pass — Command: `uv run --directory services/api pytest tests/domain -q` — Traces to: user requirement; SPEC AC-X5
- No clock, random or settings literal in the new modules — Command: `uv run --directory services/api python -m tools.scan` (exit 0) — Traces to: user requirement (pure; settings by parameter); AC-X1, AC-X4
- Types strict — Command: `uv run --directory services/api mypy` (exit 0) — Traces to: pyproject.toml
- The negative control fails then recovers — Command: Step 5.2 sequence; red output then green, sha256 equal — Traces to: user requirement (negative control)
- Decisions heading present once — Command: `grep -c "^## W2 decisions (slice dom-time-rules, 2026-12-21)$" docs/DECISIONS.md` prints 1 — Traces to: user requirement
- Only owned paths changed — Command: `git -C C:/dev/af-wt/dom-time-rules status --porcelain` lists only the six new files under `services/api/`, `docs/DECISIONS.md` and `.rpi-tracking/` — Traces to: user requirement (file ownership)

### Manual (requires human verification — Review surfaces, Implement does not fake-pass)

- The `ZoneInfo` cross-check passes against real tz data — How to verify: after the integrator adds `tzdata` (W2 decision 1), run `uv run --directory services/api pytest tests/domain/test_zones.py -rs` and see no skip — Traces to: research §Open Decisions 1
- The rule choices match David's intent (lock week, reschedule scope, auto-plan shortfall, elapsed 24 h) — How to verify: David reads the W2 decisions in `docs/DECISIONS.md` — Traces to: research §Open Decisions 2-6

## Testing

Test first, per `services/api/AGENTS.md`: Phases 2 and 3 write each test file and run it red (missing module) before the module exists; the red run is recorded in the changes log. There is no existing behaviour to characterise: every file is new, and the existing suite (`test_snap_window.py`, `test_scan.py`, `test_layout.py`, the rest) must stay green unchanged under `node scripts/check.mjs`.

The suites are `tests/domain/test_zones.py` (the test zones themselves, plus the `ZoneInfo` cross-check), `tests/domain/test_zone_time.py` and `tests/domain/test_planning_rules.py`, all pure: fixed synthetic instants, `FixedClock` where a `now` is drawn, `Settings(...)` overrides to prove each rule follows its key. Edges: lock ± 1 s, deadline ± 1 s, week end ± 1 s, slot start ± 1 s, quota at and below the limit, both Copenhagen transition days, the Adelaide spring-forward day, Kolkata date crossings.

The negative control (Step 5.2) swaps the zone-aware conversion for naive UTC and must turn the Copenhagen DST and Kolkata tests red; the cross-check's own control is that it compares two independent implementations.

Why it was not caught: N/A - new work, no defect existed.

## Falsifiable Verification

- The lock for the week after Copenhagen's spring-forward day is 18:00Z, 20:00 local. Fails when: `test_planning_rules.py` reports a lock of 19:00Z (naive offset) or a local time other than 20:00.
- A Copenhagen week containing a DST change is 167 h (spring) or 169 h (autumn) long and ends at Monday 00:00 local. Fails when: `week_end − week_start` equals 168 h in either test, or the end converts to a local time other than 00:00.
- Half-hour zones place local midnight and the lock on the right UTC minute and date. Fails when: Kolkata Monday 00:00 is not 18:30Z on the previous Sunday, or the Adelaide lock on 2026-10-04 is not 09:30Z.
- The second lock run is a no-op. Fails when: `decide_lock(now, lock_at, already_locked=True)` returns anything but `ALREADY_LOCKED`.
- A reschedule after the slot started, or over the quota, is refused, and an unapproved request leaves the original. Fails when: `check_reschedule` returns `ALLOWED` at `now == slot_start` or at `used == reschedules_per_user_per_week`, or `resolve_reschedule(..., approved_at=None)` returns the new start.
- Each rule follows its settings key. Fails when: a test with a `Settings` override gets the default's result.
- The new modules carry no settings literal and no clock read. Fails when: `python -m tools.scan` prints a `LIT001`, `CR001` or `CR002` line for `zone_time.py` or `planning_rules.py`.
- The DST tests actually depend on the zone conversion. Fails when: the Step 5.2 naive-UTC swap leaves every test green.

## Bug Class and Guard

N/A - new work, not a bug fix; there is no defect class to count.

## Risks

- Aware datetimes sharing one non-UTC `tzinfo` compare and subtract as wall times, ignoring the offset (Python's intra-zone rule), so a DST week would measure 168 h — Mitigation: every public function normalises inputs with `as_utc` and returns UTC; the 167/169 h tests catch a regression.
- The test zone could encode a rule wrongly and agree with buggy code — Mitigation: fixed known-offset tests from published transition instants (Step 1.2 a), and the `ZoneInfo` cross-check wherever tz data exists; the mismatch is recorded as a manual criterion until `tzdata` lands.
- Production has no tz database, so `ZoneInfo(key)` fails at the first handler call — Mitigation: W2 decision 1 tells the integrator to add `tzdata`; this slice never calls `ZoneInfo` outside a test, so it cannot ship the failure.
- The literal scan rejects natural code (`* 60`, `weekday() == 6`, `timedelta(hours=24)`) — Mitigation: the plan names the allowed forms (`timedelta(weeks=1)`, enum indices, settings fields); the scan runs after each module step.
- `check.mjs` needs `npm ci` and the Bicep CLI in a fresh worktree — Mitigation: Step 5.1 installs; a red step this slice did not touch goes to Step 5.4, not into a workaround.
- The negative control's restore could silently fail (untracked file) — Mitigation: copy-back plus sha256 comparison and a green rerun (Step 5.2).
- A parallel W2 slice edits `docs/DECISIONS.md` too — Mitigation: insert a self-contained section before `## David's decisions`; a merge conflict there is two appends, resolved by keeping both.

## Open Decisions (resolve before implementing)

All are taken unattended on the recommendation below and recorded in `docs/DECISIONS.md` (Step 4.1); David may override any.

- tz data for the project environment (research OD 1) — Recommended: domain takes a `tzinfo`; tests use the test-only rule zones plus a `ZoneInfo` cross-check; the integrator adds `tzdata` as a runtime dependency after this slice lands. Impact if deferred: production pacts cannot resolve their zone; this slice's tests are unaffected.
- Which week a lock belongs to (research OD 2) — Recommended: the last `plan_lock` instant before the week's Monday 00:00 (Sunday 20:00 of the preceding week). Impact if deferred: none for code shape; the other reading would lock after most of the week's slots have passed.
- Reschedule counting and scope (research OD 3) — Recommended: quota counts approved and pending requests in the original slot's pact week (the caller passes `used_this_week`); the new start stays in the same pact week; approval counts only strictly before the original slot starts. Impact if deferred: the handler slice would re-decide it.
- Auto-plan with fewer or no prior slots (research OD 4) — Recommended: return a `shortfall`, invent no days; truncate by dropping the latest. Auto-plan applies when the user has no plan at lock (AC-3.3); a partial plan at lock is the handler's call. Impact if deferred: none here.
- Gap and overlap policy (research OD 5) — Recommended: fold 0 (gap shifts forward, overlap takes the first occurrence). Impact if deferred: none here.
- Elapsed versus wall-clock 24 h (research OD 6) — Recommended: verify, rescue and call-out windows are elapsed durations; week, day and lock are wall-clock. Impact if deferred: windows differ by an hour twice a year.
- Editing `docs/DECISIONS.md`, which lies outside `services/api` — Recommended: edit it, appending only the W2 section, because the task names it explicitly as the record. Impact if deferred: the decisions go unrecorded, against the task.

## Out of Scope

- `tzdata` in `pyproject.toml` / `uv.lock`, or a Dockerfile tz package — Reason: forbidden to this slice; the integrator's (W2 decision 1).
- Re-exports in `cotraining/domain/__init__.py` and any change to `snap_window.py` — Reason: forbidden by the task (other owners).
- New settings keys, `scan_allowlist.py` entries — Reason: `settings.py` is forbidden and allowlist edits are outside ownership; a missing key becomes a parameter.
- Handlers, the tick job, persistence, notifications (AC-3.3's notify), the Monday 07:00 recap and quiet hours — Reason: WP3 handlers, WP5 and WP7; research §Scope out.
- Rescue rules beyond `rescue_deadline` and week close (rescues per week, pause) — Reason: WP5 (research §Potential Next Research).
- A pact zone change mid-pact — Reason: unspecified; research §Potential Next Research.
- Any git commit, push or merge — Reason: the main session owns commits; D6 bounds, no remote.
