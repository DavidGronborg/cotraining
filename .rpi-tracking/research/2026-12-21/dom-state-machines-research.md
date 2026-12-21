<!-- markdownlint-disable-file -->
<!-- skill: rpi-research 1.1.0 | e8878b30dd5a | workflow: wf-wave run wf-wave-wp2-event-store-roles | agent: research:dom-state-machines -->
# Research: dom-state-machines (CoTraining W2, pure state machines)

**Commit:** 50b18a6cf79f6139ca74c41e6d9dc32fe64701a4
**Branch:** run/dom-state-machines
**Repo:** cotraining (worktree of C:/dev/cotraining)
**Date:** 2026-12-21

Build the five pure state machines of SPEC 6A (pact, pact week, planned session with `live`, snap moment, media asset) in `services/api/cotraining/domain/`, test first, with a per-transition test and an exhaustive (state, command) table test (AC-2.6, E2-7 domain half). This research fixes the module shape, the transition tables and the parameters the plan needs. The repository's own rules (CLAUDE.md, AGENTS.md, services/api/AGENTS.md, docs/DECISIONS.md) were read; no CLAUDE.md gap, so verification is `node scripts/check.mjs`.

## Scope and Success Criteria

- Scope in: five machines as pure transition functions over frozen state and a command, returning new state plus event(s) or a typed refusal; tests under `services/api/tests/domain/`; a `W2 decisions (slice dom-state-machines, 2026-12-21)` section in `docs/DECISIONS.md`. Out: persistence, event-store writes (`wp2-event-store-roles`), week-close counting, streak and verdict (`dom-week-close-streak-verdict`), plan lock and deadlines in IANA time (`dom-time-rules`), the moment draw (`dom-moment-draw`), `domain/__init__.py`, `snap_window.py`, `settings.py`, `pyproject.toml`, `uv.lock`, `scripts/check.mjs`.
- Assumptions (nobody could be asked):
  - A1. Machine states and transitions are those of SPEC 6A:310-318 table plus BRIEF:252-259 (pact, week) and ARCHITECTURE's added `failed` media status (ARCHITECTURE:184, 252).
  - A2. Time-based commands carry an injected, timezone-aware `at`; the machines never read a clock.
  - A3. Deadlines that need IANA time (end of the scheduled day) are computed by `dom-time-rules` and arrive as a field on the state (`day_ends_at`); this slice does not compute them.
- Success criteria for this research:
  - The planner can write the plan without re-investigating the scan rules, the settings keys or the file ownership.
  - The selected approach is supported by cited evidence.

### Start Gates

- Already shipped: NO - `node scripts/already-shipped.mjs --slug dom-state-machines --term state_machine --term dom-state-machines --term PlannedSession --repo C:/dev/af-wt/dom-state-machines` exited 1 with 8 hits. All are one hit class: the W0 research file `.rpi-tracking/research/2026-12-20/wp0-skeleton-research.md` (pickaxe 739d8fd and the same file seen in 6 worktrees) naming the slice as a planned item; unrelated to an implementation. No branch, commit or domain module implements it: `services/api/cotraining/domain/` holds only `__init__.py` and `snap_window.py` (listing read today). Sibling worktrees `dom-moment-draw`, `dom-time-rules`, `wp2-event-store-roles`, `wp2-union`, `wp8-tokens-contrast` are other W2 slices at the same commit 50b18a6.
- Task kind: new - STAGE-INPUT `taskKind` is `new`; no state machine exists in the repository.
- Premise: N/A - new work; nothing about today's behaviour is claimed beyond what Evidence cites.

## Research Questions

- Q1. What do the five machines look like in the spec (states, terminal states, guards)? Answered in Evidence, Spec.
- Q2. Which rules does the scan enforce, and which settings keys do the machines need? Answered in Evidence, Codebase.
- Q3. Which module shape gives an exhaustive, mutation-checkable (state, command) table? Answered in Selected Approach.
- Q4. Where do guards that need numbers not in settings go? Answered in Open Decisions and Selected Approach.
- Q5. What can collide with parallel W2 slices? Answered in Evidence, Collisions.

## Selected Approach

**Declarative transition table per machine, one shared decision core.** Each machine module defines a `StrEnum` of states, frozen command dataclasses with a `kind` enum, frozen event dataclasses, a frozen state dataclass, and a `RULES: Mapping[tuple[State, CommandKind], Rule]` that declares every pair exactly once as either an allowed transition (target state function plus guard) or a typed refusal (`RefusalReason`). A single `decide(state, command, settings)` looks the pair up and returns `Transitioned(state, events)` or `Refused(reason, detail)`. A pair missing from `RULES` raises `UndeclaredPairError` (a programmer error, never a silent no-op). The shared core, types and result types live in one new module `domain/state_machine.py`.

**Rationale:** SPEC AC-2.6 demands one test per legal and per illegal transition and the task demands an exhaustive table test; a declared table makes "every pair is a transition or a refusal" a set-equality over `itertools.product(States, CommandKinds)` and makes the negative control concrete: deleting one refusal entry makes the completeness test fail. Pure frozen dataclasses with injected `at` satisfy AC-X4 (scan) and keep `decide` replayable from events, which later slices (week close, projections) need (SPEC 6A: "Projections remain rebuildable from `domain_events`", SPEC.md:308).

**Pattern reference:** `services/api/cotraining/domain/snap_window.py:1-36` (pure functions taking `Settings` and aware datetimes, `_require_aware` guard) and `services/api/tests/fakes.py:1-30` (`FixedClock`, `SeededRandom`); the table-of-rules idea has no in-repo precedent (first state machine), so it is new here.

**Implementation impact (preview, not a plan):**

- New: `services/api/cotraining/domain/state_machine.py` (Transitioned, Refused, RefusalReason base, UndeclaredPairError, `require_aware`), `pact.py`, `pact_week.py`, `planned_session.py`, `snap_moment.py`, `media_asset.py`.
- New tests: `services/api/tests/domain/test_pact.py`, `test_pact_week.py`, `test_planned_session.py`, `test_snap_moment.py`, `test_media_asset.py`, `test_state_machine_tables.py` (exhaustive table, one parametrised case per pair, plus a seeded random-walk invariant loop using `random.Random(seed)` in the test only).
- Edit: `docs/DECISIONS.md` (new heading `W2 decisions (slice dom-state-machines, 2026-12-21)`).
- Machine sketches (states from the spec; commands are the plan's to finalise):
  - Pact: `pending -> active` on the second member's `Sign` (both-signed guard, AC-2.3); `active -> paused` on `ConsentPause` by the non-requester (refused when `has_live_session`, AC-2.4; `paused_until = at + timedelta(days=settings.pause_max_days)`); `paused -> active` on `ResumePause` (manual or `at >= paused_until`); `active -> completed` on `Complete(at >= ends_on)`; `pending|active|paused -> ended` on `Leave`; `Renew` on completed or ended emits `PactRenewed` and leaves state terminal (the new period is a new pact). Terms check: weekly target outside `settings.weekly_target_range` refused (AC-2.3).
  - Week: `planning -> locked` on `Lock(at)`; `locked -> succeeded | failed` on `Close(outcome)`; the outcome is supplied by the caller (the counting rule is `dom-week-close-streak-verdict`, AC-5.7).
  - Planned session: `planned -> due`; `due -> live` on `Start` (consent flag, `planned_minutes`); `live -> submitted` on `End` when duration meets `settings.session_min_minutes`, else `live -> missed` (SPEC 6A:310-318, AC-4.12); `due -> missed` on `MarkMissed(at >= day_ends_at)` (AC-5.5); `missed -> rescued` on `MarkRescued`; `submitted -> verified` on `Approve` (partner only, never the owner, AC-5.1) or `AutoApprove(at >= ended_at + verify_timeout_hours)` (AC-5.3); `submitted -> disputed` on `Dispute` (reason required, partner only); `disputed -> live` on `Start` once (re-proof, AC-4.15); a second dispute or `ExpireDispute(at >= day_ends_at)` gives `missed`. A `live` session at the day end is not marked missed (AC-5.5).
  - Snap moment: `scheduled -> triggered` on `Trigger(at)` (sets `window_ends_at = at + settings.snap_window_seconds`); `triggered -> captured` on `Capture(at < window_ends_at)`; `triggered -> missed` on `ExpireWindow(at >= window_ends_at)` (`window_expired`) or `CaptureFailed` (`capture_failed`); `scheduled -> missed` on `MarkNotReached` (`not_reached`). `fire_at` is held on the state with `repr=False` (ADR-01 secrecy, ARCHITECTURE:281).
  - Media asset: `pending_upload -> processing -> ready -> expired`, plus `processing -> failed` and `failed -> processing` (retry; AC-4.3); `expire` needs `at >= expires_at` (`expires_at` is capture plus `media_retention_days`, SPEC 6A:300-306).

## Evidence

### Codebase

- `services/api/cotraining/domain/__init__.py:1-7` and `services/api/AGENTS.md` Boundaries - domain is pure: no I/O, no clock, no random, no framework import; time and randomness arrive as arguments, numbers in a `Settings`.
- `services/api/tools/scan.py:36-40` - `BANNED_MODULES` = `random`, `secrets`, `time`, `numpy.random`; banned names include `datetime.datetime.now`, `uuid.uuid4`. `datetime`/`timedelta` imports are allowed; `now()` is not. So `uuid` generation and `datetime.now` stay out of the domain.
- `services/api/tools/scan.py:11` (code LIT001) and `services/api/tools/scan_allowlist.py:13-17` - any numeric literal under `cotraining/` equal to a settings default value fails, except 0, 1 and -1. The default value set includes 2, 3, 4, 5, 6, 8, 12, 14, 15, 20, 24, 26, 50, 52, 60, 90 and more (`settings.py`), so domain code must not use such literals; tests are outside the scan. `scan_allowlist.py` is not in the owned file list.
- `services/api/cotraining/settings.py` (read in full): keys the machines use are `pause_max_days` (14), `weekly_target_range` (IntRange 1..6), `session_min_minutes` (15), `session_max_hours` (4), `session_grace_minutes` (15), `snap_window_seconds` (120), `verify_timeout_hours` (24), `rescue_window_hours` (24), `rescues_per_week` (1), `media_retention_days` (90). Not present: a pact-length default (BRIEF:40 "default 4 weeks"), a re-proof limit (AC-4.15 "once"), a media retry bound. These become parameters (Open Decisions 1 to 3).
- `services/api/cotraining/domain/snap_window.py:1-4,14-36` - exemplar marked "W2 `dom-moment-draw` absorbs or replaces it", so the snap-moment machine must not import it; it computes `at + timedelta(seconds=settings.snap_window_seconds)` itself.
- `services/api/tests/fakes.py` - `FixedClock`, `SeededRandom`; tests use them, never the wall clock. `services/api/tests/domain/test_snap_window.py` is the test style to mirror.
- `services/api/pyproject.toml` - ruff `E,F,W,I,B,UP,S`, line length 100, mypy strict over `cotraining`, `tools`, `tests`; pytest only, no hypothesis (the dev group lists pytest, httpx2, ruff, mypy). `S101` is ignored in tests only.
- `docs/DECISIONS.md` tail - decision sections are headed `## W1b decisions (slice ..., date)` with numbered items; the new section follows the same shape, before `## David's decisions`.
- Baseline run today in the worktree: `uv sync --project services/api` succeeded; `uv run --directory services/api pytest` printed `133 passed`; `python -m tools.scan` printed `scan: clean`.

### Spec

- SPEC.md:140 (AC-2.6) - one test per legal and per illegal transition for the pact, pact-week, planned-session (with `live`), snap-moment and media-asset machines of 6A.
- SPEC.md:137-139 (AC-2.3 to AC-2.5) - pact active only after both sign; target 1 to 6, may differ per member; pause needs the partner's consent, has no reason field, ends after `pause_max_days`, a live session cannot be paused; leave ends the pact with no other penalty; renew creates the next period with the same members.
- SPEC.md:310-318 (6A State machines) - planned session `planned -> due -> live -> submitted -> verified`; `submitted -> disputed -> live` (one re-proof, new Start); `due -> missed -> rescued`; `live -> missed` only below `session_min_minutes`; terminal verified, missed, rescued. Snap moment `scheduled -> triggered -> captured | missed`, `scheduled -> missed (not_reached)`. Media asset `pending_upload -> processing -> ready -> expired`.
- BRIEF.md:256-257 (via the platform BRIEF, state machines table) - pact `pending -> active <-> paused -> completed | ended`; week `planning -> locked -> succeeded | failed`.
- SPEC.md:160-166 (AC-4.8, 4.10, 4.12) and 172 (AC-4.15), 177-181 (AC-5.2, 5.5): window expiry marks `missed`; end below `session_min_minutes` ends as `missed`; untriggered moments at end are `not_reached`; second dispute or the day ending gives `missed`; a submitted session with 0 snaps is `submitted`, not `missed`; a live session at 23:59 continues.
- ARCHITECTURE.md:184,220,252 - adds `planned_sessions.reproof_count` and the media status `failed` (`pending_upload processing ready expired failed`). ARCHITECTURE.md:78 lists `cotraining.domain` as holding these five machines as pure functions and dataclasses.
- WAVE-PLAN.md W2 row: `dom-state-machines` has no dependency beyond W1 and is parallel-safe; `dom-week-close-streak-verdict` starts after it lands and builds on the week and session machines (WAVE-PLAN item 3). So this slice's public names are a contract for that slice.
- SPEC.md:104-106 (AC-X1, X2, X3) - no rule literals; one event per command; time-based transitions idempotent: a repeated step yields the same state and the same event count (a refusal leaves state unchanged and emits no event, which meets this).

### Collisions

- Parallel W2 slices (`dom-time-rules`, `dom-moment-draw`, `wp2-event-store-roles`, `wp8-tokens-contrast`) all branch from 50b18a6. New files with distinct names do not collide; the shared risks are `domain/__init__.py`, `snap_window.py`, `settings.py`, `scan_allowlist.py`, `check.mjs` and `docs/DECISIONS.md` (each slice adds its own heading; a textual merge conflict on that file is possible but is the integrator's, and the heading is distinct). Avoid file names `time_rules.py`, `moment_draw.py` and anything under `adapters/`.
- Event types: `wp2-event-store-roles` defines the `domain_events` helper. This slice's event dataclasses are plain frozen records (`kind`, `at`, fields) and do not import persistence; mapping to rows is a later slice's job.

### Conventions Observed

- Frozen, slotted, keyword-only dataclasses - `services/api/cotraining/settings.py:30-48`.
- `from __future__ import annotations`, module docstring citing spec ids - `snap_window.py:1-8`, `settings.py:1-8`.
- Aware-datetime guard raising `ValueError` - `snap_window.py:11-13`.
- Synthetic names in fixtures (`user-synthetic-a`, `pact-demo-1`) - CLAUDE.md Rules, AGENTS.md Boundaries.
- Test-first with the red run recorded in the changes log - AGENTS.md Conventions.

## Alternatives Evaluated

### Alternative A: Hand-written `match` statements per machine

- Summary: each machine is one `decide` function with nested `match state / match command`.
- Pros: least ceremony; mypy narrows each branch.
- Cons: "every pair is declared" cannot be tested without reflection; a forgotten pair silently falls through to a default branch, the exact "silently ignored" failure the task forbids.
- Rejected because: the negative control (remove a refusal, table test fails) has nothing to fail on without a declared table.

### Alternative B: Third-party state-machine library (transitions, python-statemachine)

- Summary: declare machines with a library.
- Pros: ready-made transition tables.
- Cons: a new dependency; mutable machine objects, not pure functions over immutable state; a framework import in the domain.
- Rejected because: the task says no new dependency (`pyproject.toml` and `uv.lock` are not owned) and services/api/AGENTS.md says no framework import in the domain.

### Alternative C: One generic engine, machines as data only

- Summary: a single `Machine` class parametrised by tables, no per-machine functions.
- Pros: least duplication.
- Cons: guards (both signed, partner not owner, window, minimum minutes) and per-machine events do not fit pure data without callables, so it ends up as the selected approach with extra indirection.
- Rejected because: the selected approach already shares the core (`state_machine.py`) and keeps guards as plain functions per machine.

## Open Decisions for the User

None block the build; each has a recommendation the plan should adopt and record in DECISIONS.md (David may override).

1. Pact length default (BRIEF:40, "default 4 weeks") has no settings key. Recommendation: the machine takes `length_weeks` as a command field validated only `> 0` by the caller's terms; no default is written in the domain. Record the missing key. Alternative: add `pact_length_weeks_default` to settings in a later slice that owns `settings.py`.
2. Re-proof limit "once" (AC-4.15) has no key and the value 1 passes the scan only because 1 is an allowlisted identity. Recommendation: `decide` for the planned session takes `reproof_limit: int` as a keyword parameter (callers pass 1 until a key exists), state carries `reproof_count` (ARCHITECTURE:220); tests pass it explicitly.
3. Media retry bound: no key. Recommendation: `Retry` is always legal from `failed`; the bound belongs to the media job (W-later), recorded as a decision.
4. `Renew` on completed or ended: recommendation is an event with unchanged terminal state, because the next period is a new pact row (AC-2.5). Alternative: `Renew` creates a new `Pending` state; rejected here as it needs ids from persistence.
5. A refused command is a typed value, not an exception (returns `Refused`), so the later HTTP layer maps reasons to 409/422; `UndeclaredPairError` is the only raised error.
6. Money, a new category of personal data, a change to the four pact rules or to camera use (AC-X12): this slice touches none; the pause rule keeps no reason field. No stop for David.

## Potential Next Research

- Week-close counting and `streak_state` over these machines - Reason: needs the week and session public names; owned by `dom-week-close-streak-verdict` (WAVE-PLAN W2). Reference: SPEC.md:182 (AC-5.7).
- Mapping `Transitioned.events` to `domain_events` rows, one per command (AC-X2) - Reason: persistence is out of this slice. Reference: `wp2-event-store-roles`.
- A settings slice for `pact_length_weeks_default`, `reproof_limit` and a media retry bound - Reason: removes the three parameter workarounds. Reference: Open Decisions 1 to 3.
