<!-- markdownlint-disable-file -->
<!-- skill: rpi-research 1.1.0 | e8878b30dd5a | workflow: wf-wave run wf-wave-wp2-event-store-roles | agent: research:dom-time-rules -->
# Research: dom-time-rules (pure time rules for planning)

**Commit:** 50b18a6cf79f6139ca74c41e6d9dc32fe64701a4
**Branch:** run/dom-time-rules
**Repo:** cotraining (worktree C:/dev/af-wt/dom-time-rules of C:/dev/cotraining)
**Date:** 2026-12-21

CoTraining BUILD wave W2, slice `dom-time-rules` (WP3, AC-X5; decision cotraining-D6). Build pure domain functions in `services/api/cotraining/domain/` for plan lock, auto-plan, reschedule rules and deadlines, all computed in the pact's IANA zone from an injected `now`, test first, with DST and non-whole-hour tests. No I/O, no new dependency, no edit to `settings.py`, `domain/__init__.py`, `snap_window.py`, `pyproject.toml`, `uv.lock` or `scripts/check.mjs`. This research fixes the rules, the module shape and the one blocking environment fact (no tz database; see Evidence and Open Decisions 1).

## Scope and Success Criteria

- Scope in: week bounds, plan-lock instant and lock decision, auto-plan placement, reschedule eligibility and resolution, and the calendar deadlines that WP3 and WP5 need (slot overdue, day close, verify timeout, rescue deadline, week close). Tests under `services/api/tests/domain/`. A `W2 decisions (slice dom-time-rules, 2026-12-21)` section in `docs/DECISIONS.md`.
- Scope out: handlers, the tick job, persistence, notifications and their quiet hours (WP7), the Monday 07:00 recap send time (a notification rule, WP7), `domain/__init__.py` re-exports, any settings key edit.
- Assumptions (nobody can be asked):
  - A1. The "week" of a pact is Monday 00:00 (inclusive) to next Monday 00:00 (exclusive) in the pact zone (BRIEF.md:38 "Monday 00:00 to Sunday 23:59", read as a half-open interval so 23:59:30 is not lost).
  - A2. The plan for week W locks at `plan_lock` on the last such weekday before W's Monday (Sunday 20:00 of the preceding week); see Open Decision 2.
  - A3. Elapsed-time rules (`verify_timeout_hours`, `rescue_window_hours`, `callout_after_minutes`) are exact durations added to a UTC instant; calendar rules (week, day, lock) are wall-clock in the pact zone.
  - A4. The pact zone is passed to the domain as a `tzinfo` (or an IANA key resolved by one small helper), never read from the environment.
- Success criteria for this research:
  - the planner can begin without re-investigating the settings keys, the literal scan or the tz-data situation;
  - the selected approach is supported by cited evidence.

### Start Gates

- Already shipped: NO - `node scripts/already-shipped.mjs --slug dom-time-rules --term dom-time-rules --term plan_lock --term auto_plan --repo C:/dev/af-wt/dom-time-rules` exited 1 with 23 hits. Dispositioned: the pickaxe hits (739d8fd wp0-skeleton) and all `head-file` and `worktree-file` hits are `.rpi-tracking/research/2026-12-20/wp0-skeleton-research.md` and `plans/2026-12-20/wp0-skeleton-plan.md`, which only name this slice in the wave plan and quote the `plan_lock` setting: related (the settings key), not the same change. No commit, branch or worktree tracking file holds a `dom-time-rules` implementation: `services/api/cotraining/domain/` holds only `__init__.py` and `snap_window.py` (read today).
- Task kind: new - STAGE-INPUT `taskKind` is `new`; no time-rule module exists.
- Premise: N/A - new work; there is no behaviour to confirm. (The settings facts the task rests on are confirmed below under Evidence.)

## Research Questions

1. Which settings keys exist for the rules, and which needed numbers are missing (so they become parameters)?
2. What does the literal scan flag, and which natural implementations (24, 60, weekday indices) would it reject?
3. Can the stdlib `zoneinfo` resolve Europe/Copenhagen, Asia/Kolkata and Australia/Adelaide in this environment and in the image?
4. What do SPEC and BRIEF say the rules are, and where are they silent?
5. What module shape and test pattern match the existing domain code?

## Selected Approach

**Two small pure modules taking an injected `tzinfo`, a half-open local week, one gap/overlap policy, and `Settings` by argument; tests built on a test-only rule-based `tzinfo` plus a `ZoneInfo` cross-check that runs when tz data exists.**

**Rationale:** The domain contract is "time as a `datetime` argument, numbers in a `Settings` argument" (services/api/AGENTS.md:21; domain/__init__.py:1-7), and `snap_window.py:11-28` is the shape to mirror (`_require_aware`, `settings` last). Passing a `tzinfo` keeps the domain free of tz-database I/O, which is also the only way to make AC-X5's tests run here: this environment has no tz database (Evidence, Codebase, last bullet) and the fix (the `tzdata` package) needs `pyproject.toml` and `uv.lock`, which this slice may not edit. A test-only zone implementing the real EU and Adelaide transition rules exercises exactly the same `datetime` machinery (`utcoffset` with `fold`) that `ZoneInfo` does, so the DST, non-whole-hour and negative-control checks are real; a `ZoneInfo` cross-check proves the production zone type agrees wherever tz data is present.

**Pattern reference:** services/api/cotraining/domain/snap_window.py:11-28 (module shape, `_require_aware`, settings as last argument); services/api/tests/domain/test_snap_window.py:1-40 (test style, `FixedClock`, `Settings(...)` overrides); services/api/tests/fakes.py:9-19 (`FixedClock`).

**Implementation impact (preview, not a plan):**

- New `services/api/cotraining/domain/zone_time.py`: `require_aware`, `local_to_utc(date, time, tz)` with the gap/overlap policy, `week_start(now, tz)`, `week_end`, `next_day_start`.
- New `services/api/cotraining/domain/planning_rules.py`: `plan_lock_at(week_start, tz, settings)`, `decide_lock(now, ..., already_locked)`, `auto_plan(last_week, target, week_start, tz)`, `check_reschedule(...)`, `resolve_reschedule(...)`, and the deadline functions `slot_overdue_at`, `day_close_at`, `verify_deadline`, `rescue_deadline`, `week_close_at`.
- New tests `services/api/tests/domain/test_zone_time.py`, `test_planning_rules.py`, and a test-only `tests/domain/zones.py` (rule-based `tzinfo` for Europe/Copenhagen, Asia/Kolkata, Australia/Adelaide).
- `docs/DECISIONS.md`: the `W2 decisions (slice dom-time-rules, 2026-12-21)` section.
- Nothing in `settings.py`, `tools/scan_allowlist.py`, `pyproject.toml`, `uv.lock`, `__init__.py`.

Design points the plan should keep:

1. **Gap and overlap policy** (one function, one test table). A wall time that does not exist (spring forward, for example Copenhagen 2027-03-28 02:30) maps to the first instant after the gap by the same offset as before the transition (PEP 495, `fold=0`), so 02:30 becomes 03:30 local; a wall time that occurs twice (fall back, 2026-10-25 02:30) maps to its first occurrence (`fold=0`). Round-trip through UTC to normalise. Never build local times by adding `timedelta(days=...)` to an aware datetime in the zone: add to the date, then convert.
2. **Weeks by date arithmetic.** `week_start` = Monday date of `now.astimezone(tz).date()` then `local_to_utc(date, midnight)`; `week_end` = start date plus one week (`timedelta(weeks=1)`, no `7`), so a DST week is 167 or 169 hours long and still ends at Monday 00:00 local.
3. **No literal in the scan set.** The default-settings number set includes 24, 60, 20, 12, 15, 6, 5, 4, 3, 2, 8, 14 and more (cotraining/settings.py:60-110, `settings_default_values`). Use `timedelta(days=1)`, `timedelta(weeks=1)`, `time.min`, `datetime.combine`; derive weekday indices from `list(Weekday).index(...)` and `len(Weekday)` (enum is Monday-first, settings.py:19-27), never `weekday()` compared with 3-6 and never `% 7`.
4. **Settings by argument.** `plan_lock` (settings.py:60-62), `weekly_target_range`, `reschedules_per_user_per_week`, `callout_after_minutes`, `verify_timeout_hours`, `rescue_window_hours` are read from the `Settings` parameter, never named by value.
5. **Missing keys become parameters.** The Monday week-recap time (BRIEF.md:351) has no settings key, and the "day ending" and quiet-hours rules are WP7: not computed here. Any other number a function needs and that has no key is a keyword parameter and a DECISIONS.md line, never a literal and never a `settings.py` edit.
6. **Idempotent lock.** `decide_lock` returns `NOT_YET`, `LOCK` or `ALREADY_LOCKED` from `(now, lock_instant, already_locked)`; the second run returns `ALREADY_LOCKED`, which is the AC-3.2 no-op.
7. **Auto-plan.** Input: last week's locked slots (weekday, local start time, type text, tags), this week's start, zone, the user's weekly target. Output: slots on the same weekdays and local start times in the new week (each converted with the gap policy), chronological, truncated to the target (latest dropped) when last week had more, plus an explicit `shortfall` count when it had fewer or none (no invented days). AC-3.3's notification is the handler's; the function returns what the handler needs to decide it.
8. **Reschedule.** `check_reschedule(now, slot_start, new_start, used_this_week, week, settings)` returns allowed or one reason: `SLOT_STARTED` (`now >= slot_start`), `QUOTA_EXHAUSTED` (`used >= reschedules_per_user_per_week`), `NEW_IN_PAST` (`new_start <= now`), `NEW_OUTSIDE_WEEK` (new start not in the original slot's pact week). `resolve_reschedule(request, approved, now)` returns the effective start: the new start only when the partner approved at or before the original slot start; otherwise the original stands (AC-3.4: unapproved means the original stands).
9. **Deadlines.** `slot_overdue_at = slot_start + callout_after_minutes`; `day_close_at(scheduled_day)` = next local midnight after that day (BRIEF.md:53 "no proof by 23:59 on its day is missed"); `verify_deadline(submitted_at) = + verify_timeout_hours`; `rescue_deadline(missed_at) = + rescue_window_hours`; `week_close_at(week_end, rescue_deadlines)` = the later of the week end and the latest rescue deadline (BRIEF.md:304). All return aware UTC datetimes.

**Tests (first, red then green):** table tests for the gap/overlap policy; plan lock in Europe/Copenhagen for the weeks ending 2027-03-28 (spring forward, Sunday 02:00 to 03:00, lock 20:00 CEST, week 167 h) and 2026-10-25 (fall back, week 169 h), asserting the UTC instant and that it is exactly 20:00 local; lock boundary at `lock-1s`, `lock`, `lock+1s`; non-whole-hour zones Asia/Kolkata (+05:30 fixed) and Australia/Adelaide (+09:30 standard and +10:30 daylight, changes first Sunday of October and April), where UTC date and minute differ from the local one; week boundaries around Sunday 23:59:59 to Monday 00:00 local, including a `now` that is Sunday locally and Monday in UTC (and the reverse); deadline edges (verify at exactly +24 h, one second either side); reschedule at slot start minus and plus a second, quota at the limit; auto-plan with more, equal, fewer and no prior slots, and a placed slot that falls in a DST gap; naive datetimes rejected. **Negative control** (verification step): swap `local_to_utc` for naive UTC arithmetic (treat the zone as UTC) and show the Copenhagen DST lock test and the Kolkata test fail, then restore with `git checkout --`.

## Evidence

### Codebase

- services/api/cotraining/domain/__init__.py:1-7 - the domain contract: time as a `datetime` argument, randomness from `RandomSource`, numbers in `Settings`; the scan fails on wall-clock or global random.
- services/api/AGENTS.md:21 - same rule; :48-49 - test first, `tests/fakes.py` clock only; the scan flags any int or float literal equal to a settings default under `cotraining/` outside `settings.py`, allowlist entries only in `tools/scan_allowlist.py` and never inline.
- services/api/cotraining/domain/snap_window.py:11-28 - the pattern (`_require_aware`, pure functions, `Settings` last).
- services/api/tests/domain/test_snap_window.py:1-40 and services/api/tests/fakes.py:9-19 - test and fake pattern; `tests/domain/__init__.py` exists, so `tests/domain/zones.py` imports as `tests.domain.zones`.
- services/api/cotraining/settings.py:19-27 - `Weekday` enum, Monday-first, by name; :30-36 `PlanLock(weekday, hour, minute)`; :60-62 `plan_lock` default Sunday 20:00; :64-69 `weekly_target_range` 1..6; :74-76 `verify_timeout_hours` 24, `rescue_window_hours` 24, `reschedules_per_user_per_week` 1; :80 `callout_after_minutes` 60. No key exists for the week-recap send time, the start of a week, or a rescue-per-day time.
- services/api/cotraining/settings.py:115-126 - `settings_default_values()` is the scan's reference set: 20, 0, 1, 6, 50, 24, 14, 3, 60, 90, 8, 2, 120, 5, 15, 1500, 4, 10, 500, 12, 26, 52 and more. Absent from it: 7. So `timedelta(days=24)`-style, `* 60`, `% 24` and weekday index comparisons with 3, 4, 5, 6 would all fail the scan; `timedelta(days=1)` and `timedelta(weeks=1)` carry no literal beyond 1.
- services/api/tools/scan.py:20-35 - banned: modules `random`, `secrets`, `time`, `numpy.random`; names `datetime.datetime.now/utcnow/today/fromtimestamp`, `date.today`, `os.urandom`, `uuid.uuid1/uuid4`. `from datetime import time` resolves to `datetime.time`, which is neither listed nor a `time.` prefix, so `time.min` and `time(…)` objects are allowed; `zoneinfo` is not listed.
- services/api/tools/scan_allowlist.py:15-23 - allowed everywhere: 0, 1, -1; one site entry only (`cotraining/http/openapi.py`, 2). No allowlist edit is in this slice's ownership (outside new domain modules and tests), so none may be added.
- **Environment fact (checked 2026-12-21 in this worktree after `uv sync --project services/api`):** `zoneinfo.TZPATH` is `()` and `ZoneInfo('Europe/Copenhagen')`, `ZoneInfo('Asia/Kolkata')`, `ZoneInfo('Australia/Adelaide')` each raise `ZoneInfoNotFoundError`; `import tzdata` fails. `grep -n -i tzdata services/api/uv.lock services/api/pyproject.toml` finds nothing (pyproject.toml dependencies: fastapi, uvicorn; dev: pytest, httpx2, ruff, mypy). services/worker/Dockerfile:10 builds `python:3.12-slim-bookworm`, which ships no system tz database either (not verified by running the image; no cloud or Docker call made). The plain `python` on this machine did resolve `Europe/Copenhagen` (a different interpreter), so the failure is specific to the project environment.

### Delivery record (platform, read-only)

- SPEC.md:108 AC-X5 - deadlines computed in the pact's IANA zone, stored as UTC instants; tests cover Europe/Copenhagen across both DST changes and one non-whole-hour zone.
- SPEC.md:144-147 AC-3.1 to 3.4 - sessions equal the weekly target at lock and both plans visible after lock; lock at `plan_lock` in a non-UTC zone also across DST, second run a no-op; no plan at lock: last week's days and both partners notified; at most `reschedules_per_user_per_week`, only before the slot starts, unapproved means the original stands.
- BRIEF.md:38 week is Monday 00:00 to Sunday 23:59 pact time; :41 plan locks Sunday 20:00, no plan means same days as last week; :51 reschedule before the slot starts with partner approval; :53 missed = no proof by 23:59 on its day; :54 rescue within 24 h; :58 call-out at 60 min overdue; :304 a rescue after Sunday 23:59 still counts and week close waits for the rescue window; :351 week-closed notification Monday 07:00; :237 `pacts.timezone`, :241 `planned_sessions` (`scheduled_day`, `slot_start_at`, `rescheduled_from`).
- design/PATTERNS.md:41 (and :38-41 section 3) - deadlines in the pact zone with `zoneinfo`, stored as UTC; every rule number from the settings object, passed into the domain function.
- build/WAVE-PLAN.md:53 - slice row: "Plan lock, auto-plan, reschedule rules, deadlines in IANA time, DST and non-whole-hour tests", WP3, AC-X5, W2, parallel-safe.
- define/BACKLOG.md:52-65 (E3-1 to E3-4) - the same ACs as story-level criteria.

### External

- None used. `zoneinfo`, `datetime` fold semantics (PEP 495) and `datetime.combine` are standard library behaviour; no URL was fetched. Facts above about this environment are from commands run today.

### Conventions Observed

- Pure functions, aware-datetime guard, `Settings` as last positional argument - snap_window.py:11-28.
- Tests call `Settings(...)` overrides to prove "follows the setting" - test_snap_window.py:19-21.
- Decisions per slice as a numbered list under a dated heading, "Taken unattended on the plan's recommendation; David may override any of them" - docs/DECISIONS.md (W0, W1a, W1b sections).
- Python typing is `mypy --strict`, ruff rules E, F, W, I, B, UP, S, line length 100 - services/api/pyproject.toml.

## Alternatives Evaluated

### Alternative A: Domain resolves `ZoneInfo(key)` itself and the slice adds `tzdata`

- Summary: functions take the IANA key string and call `ZoneInfo`; add `tzdata` to dependencies.
- Pros: matches the literal words of the task and PATTERNS.md:41; one code path in tests.
- Cons: needs `pyproject.toml` and `uv.lock` edits, both forbidden to this slice and owned by the wave's integrator; domain would load tz data from disk, which is I/O by the strictest reading.
- Rejected because: the task forbids editing those files and a new dependency; without tz data the tests cannot run here (Evidence). Kept as the recommendation for the integrator (Open Decision 1) because production also needs the data.

### Alternative B: Tests that skip when tz data is missing

- Summary: `pytest.importorskip` style skip of every DST test.
- Pros: no extra test code.
- Cons: `node scripts/check.mjs` would exit 0 with the AC-X5 tests unrun, and the negative control would be impossible.
- Rejected because: the task requires the DST and non-whole-hour tests to pass, not skip.

### Alternative C: Hand-rolled UTC offset tables in the domain

- Summary: the domain embeds Copenhagen, Kolkata and Adelaide rules.
- Pros: runs anywhere.
- Cons: the domain would own a second, partial tz database; wrong for every other pact zone; AC-X5 asks for IANA zones.
- Rejected because: it moves test scaffolding into production code. The same rules live only in `tests/domain/zones.py` (Selected Approach).

### Alternative D: Single module

- Summary: everything in one file.
- Rejected because: the zone arithmetic (reused by WP5 week close and WP4 later) is separable from planning rules, and two files keep each reviewable; no evidence of cost either way, so this is a judgement.

## Open Decisions for the User

1. **tz data for the project environment (blocks nothing in this slice, blocks production).** `zoneinfo` finds no database in the uv environment or, by the base image, in the container. Recommendation: the wave integrator adds `tzdata` to `services/api/pyproject.toml` dependencies and regenerates `uv.lock` (a runtime dependency, not dev, so the image has it) after this slice lands; this slice meanwhile uses the test-only rule zones plus a `ZoneInfo` cross-check that runs once the data exists. Alternative: install tz data in the Dockerfile with the system package. Needs David or the integrator because the files are outside this slice.
2. **Which week a lock belongs to.** BRIEF.md:41 says "by Sunday 20:00 each partner schedules their sessions". Recommendation: the lock for week W is the `plan_lock` weekday and time immediately before W's Monday 00:00 (Sunday 20:00 of the preceding week), and "last week" for auto-plan is that preceding week. The other reading (lock on Sunday of W itself, the last day of the week being planned) contradicts "plan the week" and would lock after most slots have passed.
3. **Reschedule counting and scope.** Silent in SPEC. Recommendation: the quota counts approved and pending requests for the week of the original slot (a rejected or lapsed request is free); a request may only move a session inside the same pact week; the partner's approval only counts if given before the original slot starts.
4. **Auto-plan with fewer or no prior slots.** Recommendation: return a `shortfall` and invent nothing; the handler decides (for example no plan this week and notify). Truncate to the target by dropping the latest slots when there are more.
5. **Gap and overlap policy for slot times** (Selected Approach point 1: gap shifts forward, overlap takes the first occurrence). Recommendation as stated; the other common choice for an overlap (second occurrence) would let a slot start an hour later than the user saw.
6. **Elapsed versus wall-clock for "24 hours".** Recommendation: `verify_timeout_hours` and `rescue_window_hours` are exact elapsed durations (so a window can end at 23:00 or 01:00 local across DST); only week, day and lock are wall-clock. Alternative: wall-clock hours, which differ by an hour twice a year.

## Potential Next Research

- Week-recap send time (Monday 07:00) and quiet hours - Reason: no settings key exists; WP7 owns notification timing. Reference: BRIEF.md:351, SPEC.md:198 (AC-7.2).
- Pact zone change mid-pact (a user moves) - Reason: stored UTC instants stay fixed, but future weeks use the new zone; not specified. Reference: BRIEF.md:237 `pacts.timezone`.
- Pause (up to 14 days) effect on week bounds and the lock - Reason: WP5, not WP3. Reference: BRIEF.md:56.
