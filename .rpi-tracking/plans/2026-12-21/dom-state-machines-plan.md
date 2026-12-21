<!-- markdownlint-disable-file -->
<!-- skill: rpi-plan 1.1.0 | 9902e1db174e | workflow: wf-wave run wf-wave-wp2-event-store-roles | agent: plan:dom-state-machines -->
# Implementation Plan: dom-state-machines (CoTraining W2, five pure state machines)

**Research:** `.rpi-tracking/research/2026-12-21/dom-state-machines-research.md`
**Date:** 2026-12-21
**Task kind:** new - no state machine exists in the repository (research Start Gates; STAGE-INPUT `taskKind`)
Recurrence verdict: DOWN - silently ignored illegal state transitions are prevented by a declared (state, command) table whose completeness test fails on any undeclared pair

Repository: `C:/dev/cotraining`, worktree `C:/dev/af-wt/dom-state-machines`, branch `run/dom-state-machines` at 50b18a6. Every path below is relative to the worktree. The repository's CLAUDE.md, AGENTS.md and `services/api/AGENTS.md` bind: verification is `node scripts/check.mjs`; the domain takes no clock, no random and no rule literal. Start gates (research): already shipped NO (8 hits, one class: a W0 research file naming the slice), task kind `new`, premise N/A. Nothing blocks.

Unattended run: no human could be asked. The plan adopts the research's six recommendations (Open Decisions below) and the machine command sets fixed here; each is recorded by Implement in `docs/DECISIONS.md` under `## W2 decisions (slice dom-state-machines, 2026-12-21)`. No Agent tool is held; the design was done in this context.

## Overview

Add five pure, table-driven state machines (pact, pact week, planned session with `live`, snap moment, media asset) and a shared decision core under `services/api/cotraining/domain/`, written test first with a per-transition test and an exhaustive (state, command) table test.

## Objectives

### User Requirements

- "Build the pure state machines in services/api/cotraining/domain/: pact, week, planned session (including the `live` state), snap moment and media asset." — Source: STAGE-INPUT `task`; SPEC AC-2.6 (SPEC.md:140)
- "Each is a pure transition function over immutable state and a command, returning the new state and the domain event(s) or a typed refusal; illegal transitions are refused, never silently ignored." — Source: STAGE-INPUT `task`
- "Test first: a test per legal and per illegal transition, and an exhaustive table test that every (state, command) pair is either a declared transition or a refusal." — Source: STAGE-INPUT `task`; AC-2.6
- "No I/O, no persistence, no new dependency (no hypothesis: plain pytest; seeded loops if you need many cases)." — Source: STAGE-INPUT `task`
- "Use settings keys from cotraining.settings by parameter, never literals (the scan enforces it); do not edit settings.py: if a key is missing, take it as a parameter and record it in DECISIONS.md." — Source: STAGE-INPUT `task`
- "Record unattended decisions in docs/DECISIONS.md under a heading `W2 decisions (slice dom-state-machines, 2026-12-21)`." — Source: STAGE-INPUT `task`
- "You own new modules under services/api/cotraining/domain/ for these five machines and their tests under services/api/tests/domain/. Do not edit domain/__init__.py re-exports, snap_window.py, settings.py, pyproject.toml, uv.lock, scripts/check.mjs or anything outside services/api" — Source: STAGE-INPUT `task` (the task itself names `docs/DECISIONS.md` as the one exception)
- "`node scripts/check.mjs` exits 0; the exhaustive transition table test passes; a negative control: remove one declared refusal and show the table test fails, then restore." — Source: STAGE-INPUT `task`

### Derived Objectives

- One shared core `domain/state_machine.py` with `Transitioned`, `Refused`, `RefusalReason`, `Allow`, `Deny`, `UndeclaredPairError`, `require_aware` — Derived from: research §Selected Approach
- Exactly one event per successful command; a refusal returns the input state unchanged and no event (AC-X2, AC-X3 idempotence) — Derived from: research §Evidence Spec (SPEC.md:104-106)
- No rule number written as a literal in `cotraining/` (scan LIT001); 0, 1, -1 only — Derived from: research §Evidence Codebase (`tools/scan.py:11`, `scan_allowlist.py:13-17`)
- Public names are a contract for `dom-week-close-streak-verdict` (week and session machines) — Derived from: research §Evidence Spec (WAVE-PLAN W2 item 3)

## Root Cause and Fix

N/A - new work: no defect; the five machines do not exist yet.

## Context

### Files this plan touches

- `services/api/cotraining/domain/state_machine.py` — add: shared result types, refusal reasons, rule types, `decide_by_table`, `UndeclaredPairError`, `require_aware`
- `services/api/cotraining/domain/pact.py` — add: pact machine
- `services/api/cotraining/domain/pact_week.py` — add: pact-week machine
- `services/api/cotraining/domain/planned_session.py` — add: planned-session machine (with `live`)
- `services/api/cotraining/domain/snap_moment.py` — add: snap-moment machine
- `services/api/cotraining/domain/media_asset.py` — add: media-asset machine
- `services/api/tests/domain/machine_samples.py` — add: test helper, one valid sample state per status and one sample command per kind per machine (test-only, not a test module)
- `services/api/tests/domain/test_state_machine.py` — add: tests of the shared core
- `services/api/tests/domain/test_pact.py` — add
- `services/api/tests/domain/test_pact_week.py` — add
- `services/api/tests/domain/test_planned_session.py` — add
- `services/api/tests/domain/test_snap_moment.py` — add
- `services/api/tests/domain/test_media_asset.py` — add
- `services/api/tests/domain/test_state_machine_tables.py` — add: exhaustive (state, command) table test and the seeded random walk
- `docs/DECISIONS.md` — modify: new section `## W2 decisions (slice dom-state-machines, 2026-12-21)` inserted before `## David's decisions` (DECISIONS.md:94)
- `services/api/cotraining/settings.py` — read-only reference (keys below)
- `services/api/cotraining/domain/snap_window.py` — read-only pattern reference; never imported
- `services/api/tests/fakes.py` — read-only; `SeededRandom` used by the random walk
- `services/api/tools/scan.py`, `services/api/tools/scan_allowlist.py` — read-only; the rules the code must pass
- `scripts/check.mjs`, `services/api/pyproject.toml`, `uv.lock` — read-only; never edited

### Standards to follow

- `CLAUDE.md`, `AGENTS.md`, `services/api/AGENTS.md` (Boundaries) — the domain is pure: no I/O, clock, random or framework import; time arrives as an aware `at`, numbers from `Settings` passed in
- Scan rules (`services/api/tools/scan.py:31-40`) — no `random`, `secrets`, `time`, `datetime.now`, `uuid.uuid4` under `cotraining/`; no numeric literal equal to a settings default except 0, 1, -1 (LIT001). `len(...)` comparisons replace "two members"
- Conventions (research §Conventions Observed) — `from __future__ import annotations`; module docstring citing spec ids; `@dataclass(frozen=True, slots=True, kw_only=True)`; `StrEnum` for states, command kinds and reasons (Python 3.12, `pyproject.toml:5`); aware-datetime guard raising `ValueError`; synthetic ids (`user-synthetic-a`, `user-synthetic-b`, `pact-demo-1`)
- Lint and types (`pyproject.toml`) — ruff `E,F,W,I,B,UP,S`, line length 100, `S101` allowed in tests only; mypy strict over `cotraining`, `tools`, `tests`
- AGENTS.md Conventions — test first; the red run is recorded in the changes log

### External dependencies

- None new. Python 3.12 stdlib (`dataclasses`, `enum.StrEnum`, `datetime`, `collections.abc`, `itertools` in tests), pytest already in the dev group (`pyproject.toml`).

### Settings keys used (by parameter, `settings: Settings`)

`pause_max_days`, `weekly_target_range` (`IntRange.min/.max`), `session_min_minutes`, `verify_timeout_hours`, `rescue_window_hours`, `snap_window_seconds`, `media_retention_days` (research §Evidence Codebase, `settings.py`). Missing keys become parameters or command fields (Open Decisions 1-3).

## Adjacent Code

- `services/api/cotraining/domain/snap_window.py:18-29` — computes the snap window end the same way the snap-moment machine will (`at + timedelta(seconds=settings.snap_window_seconds)`). Not imported and not changed: `dom-moment-draw` owns and may replace it (research §Evidence Codebase).
- `services/api/cotraining/domain/__init__.py:1-7` — package docstring and re-exports. Not changed (file ownership); tests import the new modules by full path.
- `services/api/tests/test_scan.py` — runs the scan over `cotraining/`; the new modules are inside its roots, so it guards them with no change.

## Simplest Version Considered

The smallest version is one `match`-based `decide` per machine with a default branch that refuses. It meets "refuse illegal transitions" but cannot show that every pair was considered: a forgotten pair falls into the default and the negative control has nothing to fail on (research §Alternative A). This plan adds a declared `RULES` mapping per machine and a shared lookup, so completeness is a set equality over `product(Status, CommandKind)` and removing one refusal fails a test. It adds no generic engine class (research §Alternative C) and no library (§Alternative B).

## Implementation Checklist

### [ ] Phase 0: Install and baseline

<!-- parallelizable: false -->

- [ ] Step 0.1: Install per CLAUDE.md in the worktree: `uv sync --project services/api` and `npm ci`
  - Why: STAGE-INPUT `task` ("The worktree is fresh: install what CLAUDE.md says"); CLAUDE.md:36-37
  - Success: both exit 0
  - Validation: `uv sync --project services/api && npm ci`
- [ ] Step 0.2: Baseline `node scripts/check.mjs`; record every step's result in the changes log. If a step fails for an environment reason before any edit (for example a missing Bicep CLI for `infra/verify.mjs`, CLAUDE.md:59), record it as pre-existing with its output and continue; the Python steps must be green (research baseline: 133 passed, scan clean)
  - Why: user requirement (check.mjs exits 0); a later failure must be attributable
  - Success: baseline recorded; pytest 133 passed; `scan: clean`
  - Validation: `node scripts/check.mjs`

### [ ] Phase 1: Shared core, test first

<!-- parallelizable: false -->

- [ ] Step 1.1: Write `services/api/tests/domain/test_state_machine.py`: `decide_by_table` returns the `Allow` rule's result; returns `Refused(reason, detail)` for a `Deny` rule with the state unchanged; raises `UndeclaredPairError` for a pair absent from the table; `require_aware` raises `ValueError` on a naive datetime. Use a two-state toy table defined in the test. Run it and record the red (ImportError) in the changes log
  - Why: research §Selected Approach; AGENTS.md test first
  - Success: test fails red before 1.2
  - Validation: `uv run --directory services/api pytest tests/domain/test_state_machine.py`
- [ ] Step 1.2: Add `services/api/cotraining/domain/state_machine.py` with:
  - `RefusalReason(StrEnum)`: `illegal_transition`, `terminal_state`, `not_a_member`, `already_signed`, `target_out_of_range`, `no_pause_request`, `own_pause_request`, `live_session`, `too_early`, `window_closed`, `consent_required`, `owner_cannot_verify`, `reason_required`, `reproof_limit_reached`, `no_rescue_available`
  - `@dataclass(frozen=True, slots=True, kw_only=True)` `Transitioned(Generic[S, E])` with `state: S` and `events: tuple[E, ...]`; `Refused(Generic[S])` with `state: S`, `reason: RefusalReason`, `detail: str`; `Decision = Transitioned | Refused`
  - `Allow(apply: Callable[[S, C], Decision])` (the apply function may itself return a guard `Refused`) and `Deny(reason: RefusalReason)`; `Rule = Allow | Deny`
  - `class UndeclaredPairError(LookupError)`
  - `decide_by_table(rules: Mapping[tuple[K1, K2], Rule], state, command)`: keys `(state.status, command.kind)`; missing key raises `UndeclaredPairError`
  - `require_aware(value, name)` mirroring `snap_window.py:13-15`
  - Why: research §Selected Approach, Open Decision 5 (refusal is a value; only an undeclared pair raises)
  - Success: 1.1 green; ruff and mypy strict clean on the file
  - Validation: `uv run --directory services/api pytest tests/domain/test_state_machine.py && uv run --directory services/api mypy cotraining/domain/state_machine.py`

### [ ] Phase 2: The five machines, test first

<!-- parallelizable: false -->

Every machine module has the same public shape: `<Name>Status(StrEnum)`, `<Name>CommandKind(StrEnum)`, one frozen command dataclass per kind each with a `kind` field and an aware `at`, one frozen event dataclass per transition (fields `kind`, `at`, payload), a frozen `<Name>State` with `status`, `RULES: Mapping[tuple[Status, CommandKind], Rule]` declaring every pair exactly once, and `decide(state, command, settings, ...) -> Decision`. Every successful command returns exactly one event (AC-X2). Every pair not marked Allow below is `Deny` with `terminal_state` when the state is terminal and otherwise `illegal_transition` (or the more specific reason named). For each machine: write its test module first (one test per Allow pair, one per guard refusal, one per Deny pair either individually or as a `pytest.mark.parametrize` over that machine's Deny pairs with ids `<status>-<kind>`), run red, record it, then write the module.

- [ ] Step 2.1: Tests `services/api/tests/domain/test_pact.py`, then `services/api/cotraining/domain/pact.py`
  - Statuses: `pending`, `active`, `paused`, `completed` (terminal), `ended` (terminal). State: `pact_id`, `member_ids: tuple[str, ...]`, `signed_by: frozenset[str]`, `weekly_targets: Mapping[str, int]` (stored as a tuple of pairs to stay hashable), `ends_at: datetime | None`, `pause_requested_by: str | None`, `paused_until: datetime | None`
  - Commands: `Sign(member_id, weekly_target, at)`, `RequestPause(member_id, at)`, `ConsentPause(member_id, live_session: bool, at)`, `Resume(member_id | None, at)`, `Complete(at)`, `Leave(member_id, at)`, `Renew(at)`
  - Allow: pending+Sign (guards `not_a_member`, `already_signed`, `target_out_of_range` against `settings.weekly_target_range`; when `len(signed_by) + 1 == len(member_ids)` -> `active` with `PactActivated`, else stays `pending` with `PactSigned`) (AC-2.3); pending+Leave, active+Leave, paused+Leave -> `ended`, `PactEnded` (guard `not_a_member`) (AC-2.5); active+RequestPause -> stays `active`, `PauseRequested` (guard `not_a_member`); active+ConsentPause -> `paused`, `paused_until = at + timedelta(days=settings.pause_max_days)`, `PactPaused` (guards `no_pause_request`, `own_pause_request` when the consenter is the requester, `live_session` when the flag is set, `not_a_member`) (AC-2.4); paused+Resume -> `active`, `PactResumed` (a member, or `member_id is None` with `at >= paused_until`, else `too_early`); active+Complete -> `completed`, `PactCompleted` (guard `at >= ends_at` else `too_early`); completed+Renew and ended+Renew -> state unchanged, `PactRenewed` (Open Decision 4)
  - Deny with a specific reason: pending+RequestPause/ConsentPause/Resume/Complete `illegal_transition`; active+Sign `already_signed`; paused+Complete `illegal_transition` (Open Decision 7)
  - Why: research §Selected Approach (Pact sketch); SPEC AC-2.3 to AC-2.5
  - Success: 35 pairs (5 x 7) all in `RULES`; tests green
  - Validation: `uv run --directory services/api pytest tests/domain/test_pact.py`
- [ ] Step 2.2: Tests `services/api/tests/domain/test_pact_week.py`, then `services/api/cotraining/domain/pact_week.py`
  - Statuses: `planning`, `locked`, `succeeded` (terminal), `failed` (terminal). State: `pact_id`, `week_start: date`, `locks_at: datetime` (computed by `dom-time-rules`, research A3)
  - Commands: `Lock(at)`, `Close(outcome: WeekOutcome, at)` with `WeekOutcome(StrEnum)` `succeeded | failed` supplied by the caller (counting is `dom-week-close-streak-verdict`, AC-5.7)
  - Allow: planning+Lock -> `locked`, `WeekLocked` (guard `at >= locks_at` else `too_early`); locked+Close -> the outcome status, `WeekClosed`
  - Deny: planning+Close `illegal_transition`; locked+Lock `illegal_transition` (a repeated lock is refused, state unchanged: AC-X3)
  - Why: research §Selected Approach (Week sketch); BRIEF:256-257
  - Success: 8 pairs in `RULES`; tests green
  - Validation: `uv run --directory services/api pytest tests/domain/test_pact_week.py`
- [ ] Step 2.3: Tests `services/api/tests/domain/test_planned_session.py`, then `services/api/cotraining/domain/planned_session.py`
  - Statuses: `planned`, `due`, `live`, `submitted`, `disputed`, `verified` (terminal), `missed`, `rescued` (terminal). State: `session_id`, `owner_id`, `partner_id`, `due_at`, `day_ends_at` (both from `dom-time-rules`, research A3), `started_at`, `ended_at`, `missed_at`, `reproof_count: int`, `missed_reason`
  - Commands: `BecomeDue(at)`, `Start(consent: bool, at)`, `End(at)`, `Approve(actor_id, at)`, `AutoApprove(at)`, `Dispute(actor_id, reason: str, at)`, `ExpireDispute(at)`, `MarkMissed(at)`, `Rescue(rescue_available: bool, at)`
  - `decide(state, command, settings, *, reproof_limit: int)` (Open Decision 2)
  - Allow: planned+BecomeDue -> `due` (guard `at >= due_at`); due+Start -> `live`, `SessionStarted` (guard `consent_required`); due+MarkMissed -> `missed` (guard `at >= day_ends_at`) (AC-5.5); live+End -> `submitted` when `at - started_at >= timedelta(minutes=settings.session_min_minutes)`, else `missed` with reason `below_minimum` (AC-4.12, SPEC 6A:310-318); submitted+Approve -> `verified` (guard `owner_cannot_verify` when actor is the owner, `not_a_member` when not the partner) (AC-5.1); submitted+AutoApprove -> `verified` (guard `at >= ended_at + timedelta(hours=settings.verify_timeout_hours)`) (AC-5.3); submitted+Dispute -> `disputed`, or `missed` when `reproof_count >= reproof_limit` (guards partner only, `reason_required` on a blank reason) (AC-4.15); disputed+Start -> `live`, `reproof_count + 1`, `SessionStarted` with `reproof=True` (guards `consent_required`, `reproof_limit_reached`); disputed+ExpireDispute -> `missed` (guard `at >= day_ends_at`); missed+Rescue -> `rescued` (guards `no_rescue_available`, `window_closed` when `at >= missed_at + timedelta(hours=settings.rescue_window_hours)`)
  - Deny with a specific reason: live+MarkMissed `live_session` (a live session at the day end continues, AC-5.5); every other non-Allow pair per the Phase 2 rule; `missed` is not terminal for Rescue only
  - Why: research §Selected Approach (Planned session sketch); SPEC 6A:310-318, AC-4.12, AC-4.15, AC-5.1, AC-5.3, AC-5.5
  - Success: 72 pairs (8 x 9) in `RULES`; tests green
  - Validation: `uv run --directory services/api pytest tests/domain/test_planned_session.py`
- [ ] Step 2.4: Tests `services/api/tests/domain/test_snap_moment.py`, then `services/api/cotraining/domain/snap_moment.py`
  - Statuses: `scheduled`, `triggered`, `captured` (terminal), `missed` (terminal). State: `moment_id`, `session_id`, `fire_at: datetime = field(repr=False)` (ADR-01 secrecy, ARCHITECTURE:281), `window_ends_at`, `missed_reason: MissedReason | None` with `MissedReason(StrEnum)` `window_expired | capture_failed | not_reached`
  - Commands: `Trigger(at)`, `Capture(at)`, `CaptureFailed(at)`, `ExpireWindow(at)`, `MarkNotReached(at)`
  - Allow: scheduled+Trigger -> `triggered`, `window_ends_at = at + timedelta(seconds=settings.snap_window_seconds)` (guard `at >= fire_at`); triggered+Capture -> `captured` (guard `at < window_ends_at` else `window_closed`); triggered+ExpireWindow -> `missed(window_expired)` (guard `at >= window_ends_at` else `too_early`) (AC-4.8); triggered+CaptureFailed -> `missed(capture_failed)`; scheduled+MarkNotReached -> `missed(not_reached)` (AC-4.10)
  - Deny: the rest per the Phase 2 rule. A test asserts `repr(state)` does not contain the `fire_at` value
  - Why: research §Selected Approach (Snap moment sketch); SPEC 6A, AC-4.8, AC-4.10
  - Success: 20 pairs (4 x 5) in `RULES`; tests green
  - Validation: `uv run --directory services/api pytest tests/domain/test_snap_moment.py`
- [ ] Step 2.5: Tests `services/api/tests/domain/test_media_asset.py`, then `services/api/cotraining/domain/media_asset.py`
  - Statuses: `pending_upload`, `processing`, `ready`, `failed`, `expired` (terminal) (ARCHITECTURE:184, 252). State: `asset_id`, `captured_at`, `expires_at: datetime | None`
  - Commands: `UploadCompleted(at)`, `ProcessingSucceeded(at)`, `ProcessingFailed(at)`, `Retry(at)`, `Expire(at)`
  - Allow: pending_upload+UploadCompleted -> `processing`; processing+ProcessingSucceeded -> `ready`, `expires_at = captured_at + timedelta(days=settings.media_retention_days)`; processing+ProcessingFailed -> `failed`; failed+Retry -> `processing` (unbounded, Open Decision 3) (AC-4.3); ready+Expire -> `expired` (guard `at >= expires_at`)
  - Deny: the rest per the Phase 2 rule
  - Why: research §Selected Approach (Media asset sketch); SPEC 6A:300-306
  - Success: 25 pairs (5 x 5) in `RULES`; tests green
  - Validation: `uv run --directory services/api pytest tests/domain/test_media_asset.py`

### [ ] Phase 3: Exhaustive table test and random walk

<!-- parallelizable: false -->

- [ ] Step 3.1: Add `services/api/tests/domain/machine_samples.py`: for each machine a `MachineCase` (module, `Status`, `CommandKind`, `sample_state(status)` returning a state that satisfies every guard of that status's Allow rules, `sample_command(kind, state)` returning a command that satisfies the guards, and the extra `decide` keyword arguments such as `reproof_limit=1`). Synthetic ids only; instants built from one fixed aware `datetime(..., tzinfo=UTC)`
  - Why: research §Implementation impact (one parametrised case per pair)
  - Success: module imports; mypy strict clean
  - Validation: `uv run --directory services/api mypy tests/domain/machine_samples.py`
- [ ] Step 3.2: Add `services/api/tests/domain/test_state_machine_tables.py`:
  - `test_table_is_complete[<machine>]`: `set(RULES) == set(product(Status, CommandKind))` and every value is `Allow` or `Deny`
  - `test_pair[<machine>-<status>-<kind>]`, parametrised over every pair of all five machines (160 cases): a `Deny` pair returns `Refused` with the declared reason, `result.state is state`, no event; an `Allow` pair with sample inputs returns `Transitioned` with exactly one event and an aware `at`; no pair raises
  - `test_terminal_statuses_refuse_everything[<machine>]` except the declared exceptions (pact `Renew`, session `missed`+`Rescue`)
  - `test_seeded_random_walk[<seed>]` for seeds `range(20)`: using `tests.fakes.SeededRandom`, apply 200 random commands from a starting state; assert each result is `Transitioned` or `Refused`, a refusal leaves the state unchanged, a transition moves only along a declared `Allow` pair, and every command emits at most one event
  - Why: user requirement (exhaustive table test; seeded loops); AC-2.6, AC-X2, AC-X3
  - Success: all cases pass
  - Validation: `uv run --directory services/api pytest tests/domain/test_state_machine_tables.py`
- [ ] Step 3.3: Negative control. Save the sha256 of `services/api/cotraining/domain/planned_session.py`; delete the `RULES` entry `(SessionStatus.LIVE, SessionCommandKind.MARK_MISSED)` (the AC-5.5 refusal); run the table test and record in the changes log that `test_table_is_complete[planned_session]` and `test_pair[planned_session-live-mark_missed]` fail (the latter with `UndeclaredPairError`); restore the entry with the reverse edit and show the sha256 equals the saved one, then rerun green. The file is untracked, so `git checkout --` cannot restore it: the hash comparison is the proof of restore
  - Why: user requirement (negative control); memory "Verify the verification step"
  - Success: red with the two named failures, then hash match and green
  - Validation: `uv run --directory services/api pytest tests/domain/test_state_machine_tables.py` (before and after), `sha256sum services/api/cotraining/domain/planned_session.py`

### [ ] Phase 4: Decisions record

<!-- parallelizable: false -->

- [ ] Step 4.1: Insert `## W2 decisions (slice dom-state-machines, 2026-12-21)` before `## David's decisions` in `docs/DECISIONS.md`, numbered items in the W1b shape: the table-driven design and `UndeclaredPairError`; Open Decisions 1-8 below with what was chosen; the three missing settings keys (`pact_length_weeks_default`, a re-proof limit, a media retry bound) and how each is carried today; that `due_at`, `day_ends_at`, `locks_at` arrive on the state from `dom-time-rules`; that `snap_window.py` is not imported
  - Why: user requirement (record unattended decisions)
  - Success: heading present once; every Open Decision has an item
  - Validation: `grep -c "^## W2 decisions (slice dom-state-machines, 2026-12-21)" docs/DECISIONS.md` prints 1

### [ ] Phase 5: Validation

<!-- parallelizable: false -->

- [ ] Step 5.1: Run project-wide validation
  - Commands: `uv run --directory services/api ruff check .`, `uv run --directory services/api ruff format --check .`, `uv run --directory services/api mypy`, `uv run --directory services/api pytest`, `uv run --directory services/api python -m tools.scan`, then `node scripts/check.mjs`
- [ ] Step 5.2: Fix minor issues inline (lint, formatting, obvious type errors, a LIT001 hit replaced by a settings key or a `len(...)`); never by editing `scan_allowlist.py`
- [ ] Step 5.3: For anything beyond minor (a check step outside `services/api` failing, a needed settings key, a spec contradiction): stop, document in the changes log, hand back to Review
- [ ] Step 5.4: Confirm the diff is only the owned files: `git -C C:/dev/af-wt/dom-state-machines status --porcelain` lists only paths under `services/api/cotraining/domain/`, `services/api/tests/domain/`, `docs/DECISIONS.md` and `.rpi-tracking/`

## Success Criteria

### Automated (scriptable — Implement runs the command)

- `node scripts/check.mjs` exits 0 (or every non-zero step is a pre-existing environment failure recorded at baseline in Step 0.2) — Command: `node scripts/check.mjs` — Traces to: user requirement (verification)
- The exhaustive table test passes: 5 completeness cases and 160 pair cases — Command: `uv run --directory services/api pytest tests/domain/test_state_machine_tables.py -q` — Traces to: user requirement; AC-2.6
- Every per-machine test passes — Command: `uv run --directory services/api pytest tests/domain -q` — Traces to: AC-2.6
- The scan is clean over the new modules — Command: `uv run --directory services/api python -m tools.scan` prints `scan: clean` — Traces to: user requirement (settings by parameter); AC-X1
- The negative control fails then restores — Command: Step 3.3 sequence, with the before/after sha256 — Traces to: user requirement (negative control)
- Only owned files changed — Command: `git -C C:/dev/af-wt/dom-state-machines status --porcelain` — Traces to: user requirement (file ownership)

### Manual (requires human verification — Review surfaces, Implement does not fake-pass)

- The transition tables match SPEC 6A and BRIEF:252-259 — How to verify: read each `RULES` against SPEC.md:310-318 and the pact and week rows; the reviewer checks each Allow pair has a spec source — Traces to: research §Evidence Spec
- The public names suit `dom-week-close-streak-verdict` — How to verify: the reviewer reads `PactWeekState`, `WeekOutcome`, `SessionStatus` against WAVE-PLAN W2 item 3 — Traces to: research §Evidence Spec

## Testing

Test first per machine (Phase 1 and 2): each test module is written and run red before its module exists, and the red run is recorded in the changes log (AGENTS.md Conventions). Characterisation: there is no existing behaviour to preserve beyond the green baseline (133 passed, scan clean); Step 0.2 records it and Step 5.1 shows nothing pre-existing turned red. Suites: the per-machine modules, `test_state_machine.py`, and `test_state_machine_tables.py` (completeness, every pair, terminal statuses, 20 seeded walks), all inside `uv run --directory services/api pytest`, which `node scripts/check.mjs` runs. Negative controls: Step 3.3 (one declared refusal removed fails the table test); the existing `tests/test_scan.py` stays the guard against rule literals.

Why it was not caught: N/A - new work, no defect

## Falsifiable Verification

- Every (state, command) pair of the five machines is declared. Fails when: `test_table_is_complete` reports a missing or extra pair, or the Step 3.3 deletion does not turn it red
- An illegal transition is refused and never silently ignored. Fails when: any `Deny` pair returns `Transitioned`, returns a different state object, emits an event, or a pair raises anything other than `UndeclaredPairError` for an undeclared pair
- Each successful command emits exactly one event. Fails when: `test_pair` sees an `events` tuple of length other than 1 for an `Allow` pair with sample inputs
- A live session is never marked missed at the day end. Fails when: `decide(live_state, MarkMissed(at=day_ends_at))` returns anything but `Refused(reason=live_session)`
- The domain reads no clock, random or rule literal. Fails when: `python -m tools.scan` prints a finding for a file under `cotraining/domain/`
- Thresholds follow settings. Fails when: a test that passes a non-default `Settings(session_min_minutes=..., snap_window_seconds=..., pause_max_days=...)` sees the default value's behaviour
- The negative control restores exactly. Fails when: the sha256 of `planned_session.py` after the restore differs from the saved one

## Bug Class and Guard

N/A - new work, not a bug fix; the completeness table test is the guard this design builds in.

## Risks

- `node scripts/check.mjs` fails on a step outside `services/api` (Bicep CLI absent, mobile lint) — Mitigation: Step 0.2 baseline before any edit attributes it; the slice never edits outside its files to fix it (Step 5.3)
- A LIT001 hit from a natural literal (2 members, 60 minutes) — Mitigation: `len(member_ids)`, `timedelta(minutes=...)` with settings keys; never edit `scan_allowlist.py`
- `docs/DECISIONS.md` textual conflict with sibling W2 slices — Mitigation: a distinct heading inserted in one block; the integrator resolves by keeping both (research §Collisions)
- mypy strict friction with generic `Allow`/`Deny` callables — Mitigation: type `apply` per machine as `Callable[[State, Command, Settings], Decision]` via a per-machine closure; `Any` only where the shared core cannot know the type, with no `type: ignore`
- Public names collide with sibling slices — Mitigation: module names avoid `time_rules.py`, `moment_draw.py`, `adapters/` (research §Collisions)

## Open Decisions (resolve before implementing)

Each was decided unattended with the research's recommendation; Implement applies it and records it in `docs/DECISIONS.md`. David may override at the plan gate.

- 1. Pact length default (BRIEF:40) has no settings key — Recommended: the pact state carries `ends_at` set by the caller; the domain writes no default. Impact if deferred: none for this slice; a settings slice adds `pact_length_weeks_default`
- 2. Re-proof limit "once" (AC-4.15) has no key — Recommended: `planned_session.decide(..., *, reproof_limit: int)`, callers pass 1; state carries `reproof_count` (ARCHITECTURE:220). Impact if deferred: callers must pass it until a key exists
- 3. Media retry bound has no key — Recommended: `failed+Retry` always legal; the bound belongs to the media job. Impact if deferred: none here
- 4. `Renew` on `completed` or `ended` — Recommended: emit `PactRenewed` and leave the state terminal; the next period is a new pact (AC-2.5). Impact if deferred: the persistence slice creates the new pact row
- 5. Refusal shape — Recommended: `Refused` is a returned value; only an undeclared pair raises `UndeclaredPairError`. Impact if deferred: the HTTP layer maps reasons to 409/422 later
- 6. AC-X12 stop conditions (money, new personal data, a pact-rule or camera change) — Recommended: none apply; the pause keeps no reason field. Impact if deferred: none
- 7. `paused+Complete` — Recommended: refused (`illegal_transition`); a pact completes only from `active`, a paused pact resumes first (`Resume` with `at >= paused_until` needs no member). The BRIEF diagram `active <-> paused -> completed | ended` is read as `paused -> ended` only. Impact if deferred: one table entry flips to Allow
- 8. Pause request flow — Recommended: `RequestPause` by one member (state stays `active`, emits `PauseRequested`) then `ConsentPause` by the other (AC-2.4 "needs the partner's consent"); `ConsentPause` with `live_session=True` is refused `live_session` (the caller supplies the flag, since live sessions live in another aggregate). Impact if deferred: none

## Out of Scope

- Persistence and the `domain_events` mapping — Reason: `wp2-event-store-roles` owns it (research §Collisions)
- Week-close counting, streak and verdict — Reason: `dom-week-close-streak-verdict` (AC-5.7)
- Computing `due_at`, `day_ends_at`, `locks_at` in IANA time — Reason: `dom-time-rules` (research A3)
- The moment draw and `snap_window.py` — Reason: `dom-moment-draw`
- `domain/__init__.py` re-exports, `settings.py`, `scan_allowlist.py`, `pyproject.toml`, `uv.lock`, `scripts/check.mjs` — Reason: file ownership in this wave (STAGE-INPUT `task`)
- Session auto-end at `session_max_hours` / `session_grace_minutes` — Reason: a worker issues `End`; the machine handles `End` the same way whatever the source
- New settings keys for Open Decisions 1-3 — Reason: a later slice that owns `settings.py`
- Any cloud, secret, git remote or client system — Reason: D6 bounds
