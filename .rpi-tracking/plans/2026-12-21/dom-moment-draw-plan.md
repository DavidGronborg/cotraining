<!-- markdownlint-disable-file -->
<!-- skill: rpi-plan 1.1.0 | 9902e1db174e | workflow: wf-wave run wf-wave-wp2-event-store-roles | agent: plan:dom-moment-draw -->
# Implementation Plan: dom-moment-draw (the pure AC-4.6 moment draw)

**Research:** `.rpi-tracking/research/2026-12-21/dom-moment-draw-research.md`
**Date:** 2026-12-21
**Task kind:** new - nothing draws snap moments yet (research "Start Gates"; STAGE-INPUT `taskKind`)
Recurrence verdict: DOWN - the class "snap-moment placement rules that drift silently from AC-4.6" goes down because a seeded 10 000-draw property test asserting count, margins and gap runs in `node scripts/check.mjs` on every slice from here on, and the rule numbers come only from `Settings` under the existing literal scan

Repository: the external repo `C:/dev/cotraining`, worktree `C:/dev/af-wt/dom-moment-draw`, branch `run/dom-moment-draw` at `50b18a6`. Every path below is relative to that worktree. The build, test and lint commands come from the worktree's `CLAUDE.md` "Commands", never the platform's. Planned unattended (af-planner, `/wf-wave`); no subagent was available, so the plan was written in one context.

## Overview

Add `services/api/cotraining/domain/moment_draw.py`, a pure function that draws a session's snap-moment count and `fire_at` instants per SPEC AC-4.6 from an injected random source, test first with a seeded 10 000-draw property test, and absorb the W0 exemplar `snap_window.py` into it (W0 decision 10).

## Objectives

### User Requirements

- "Build the pure moment draw in services/api/cotraining/domain/: given an injected random source, `started_at`, `planned_minutes` and the snap settings (`snaps_per_session_min`, `snaps_per_session_max`, `snap_edge_margin_minutes`, `snap_min_gap_minutes`), draw the count and the `fire_at` moments per AC-4.6: margins at both ends, minimum gap, fewer moments when the session cannot fit the count, refusal when it cannot fit even the minimum." — Source: STAGE-INPUT task
- "Test first, with a seeded source over 10 000 draws asserting count, margins and gap, plus the short-session and refusal cases." — Source: STAGE-INPUT task; SPEC AC-4.6 (`delivery/cotraining/SPEC.md:160`)
- "Absorb or delete snap_window.py per W0 decision 10 and say which in DECISIONS.md, along with any other unattended decision, under a heading `W2 decisions (slice dom-moment-draw, 2026-12-21)`." — Source: STAGE-INPUT task; `docs/DECISIONS.md:30`
- "No I/O, no camera, no queue, no new dependency. Settings by parameter, never literals; do not edit settings.py." — Source: STAGE-INPUT task; D6 bounds
- "Verification: `node scripts/check.mjs` exits 0; the 10 000-draw test passes; a negative control: break the gap rule and show the test fails, then restore." — Source: STAGE-INPUT task

### Derived Objectives

- The draw returns `fire_at` instants, not offsets, at one-second granularity — Derived from: research §Evidence "Spec" (TECH-SPEC ADR-01, `design/TECH-SPEC.md:66`)
- The draw is uniform over valid placements and makes a fixed number of `randbelow` calls (shift construction, no rejection loop) — Derived from: research §Selected Approach step 5, §Alternatives A and B
- The refusal is a domain exception whose message carries counts only, never an instant — Derived from: research §Open Decisions (refusal type; secrecy of `fire_at`), AC-4.6 "no log line exposes a moment's time"
- The domain module does not import `cotraining.app`; the random source is typed by a local structural `Protocol` — Derived from: research §Constraints (`app/ports.py:3-6`, AGENTS.md boundaries)
- No literal equal to a settings default appears under `cotraining/` (no `2 * margin`, no `* 60`) — Derived from: research §Constraints (`tools/scan.py:187-211`)
- `services/api/AGENTS.md` stops saying the package "has one exemplar domain function" — Derived from: research §Selected Approach "Implementation impact"; CLAUDE.md non-negotiable 7 (docs ship with the code)

## Root Cause and Fix

N/A - new work; no defect is being fixed.

## Context

### Files this plan touches

- `services/api/cotraining/domain/moment_draw.py` — add: `RandomBelow` protocol, `SessionTooShort`, `draw_moments`, and the absorbed `_require_aware`, `window_end`, `in_window`
- `services/api/tests/domain/test_moment_draw.py` — add: the draw tests (written first, run red) and the seven absorbed window tests
- `services/api/cotraining/domain/snap_window.py` — delete (absorbed)
- `services/api/tests/domain/test_snap_window.py` — delete (its tests move into `test_moment_draw.py`)
- `services/api/AGENTS.md` — modify: the Overview sentence "has one exemplar domain function" (line 5)
- `docs/DECISIONS.md` — modify: append `## W2 decisions (slice dom-moment-draw, 2026-12-21)` (the task names this file explicitly; it is the one edit outside `services/api`)
- `services/api/cotraining/domain/__init__.py` — read-only: a docstring only, no re-export of `snap_window` exists, so it needs no change
- `services/api/cotraining/settings.py` — read-only: the four snap settings (`:68-72`) and `session_min_minutes` (`:76`)
- `services/api/cotraining/app/ports.py` — read-only: `RandomSource.randbelow` contract (`:19-26`)
- `services/api/tests/fakes.py` — read-only: `SeededRandom` (`:20-27`), `FixedClock`
- `services/api/tools/scan.py`, `services/api/tools/scan_allowlist.py` — read-only: the guard and the literal scan; no stale `snap_window` entry exists, so the allowlist is not edited
- `scripts/check.mjs` — read-only: the verification entry point

### Standards to follow

- `CLAUDE.md` (worktree root) "Commands" — install with `uv sync --project services/api` and `npm ci`; verify with `node scripts/check.mjs`
- `AGENTS.md` and `services/api/AGENTS.md` — the pure-domain rule (no I/O, clock or random import in `cotraining/domain`), test first for domain logic with the red run recorded in the changes log
- `services/api/tools/scan.py` — no banned name (`random`, `secrets`, `time`, `datetime.now`, ...) under `cotraining/domain`; no int or float literal equal to a settings default except `0`, `1`, `-1`
- `pyproject.toml` — ruff E,F,W,I,B,UP,S at line length 100; mypy strict over `cotraining`, `tools`, `tests`
- Pattern: `cotraining/domain/snap_window.py:1-31` (pure function, `Settings` last, `_require_aware` raising `ValueError`) and `tests/domain/test_snap_window.py:1-52` (docstring "written before the domain code", synthetic instants, `SETTINGS = Settings()`, `Settings(...)` overrides)
- `docs/DECISIONS.md:22-24` — decisions section shape: numbered items under the intro line "Taken unattended on the plan's recommendation; David may override any of them."

### External dependencies

- None. Stdlib `datetime` and `typing` only; no new package (`pyproject.toml` and `uv.lock` unchanged).

## Adjacent Code

- `services/api/cotraining/app/ports.py:19-26` — `RandomSource` is the production port the Start route (`wp4-session-start-draw`) will pass in; it does not change, and the domain does not import it: a local `RandomBelow` protocol with the same `randbelow(n: int) -> int` signature lets mypy accept both it and `SeededRandom` structurally.
- `services/api/cotraining/settings.py:68-76` — the four snap keys and `session_min_minutes`; read, never edited (task bound).
- `services/api/tests/test_settings.py:34,85` — mention the `snap_window_seconds` setting, not the module; unchanged.
- `services/api/cotraining/jobs/moment.py:1` — the moment job shell; mentions ADR-01, never calls the draw; unchanged (D6: no WP4 I/O).
- `services/api/tools/scan_allowlist.py:14-23` — no `snap_window` entry; unchanged.

## Simplest Version Considered

The smallest change: `draw_moments` with the shift construction and one seeded 10 000-draw test at default settings, with `snap_window.py` deleted. This plan adds: (a) a second 10 000-draw run under non-default settings (`min` 1, `max` 6) so the clamp path with `max - min >= 2` and many partial fits is exercised, which the defaults (2 to 3) never reach; (b) explicit boundary tests (exactly at the refusal boundary, one second below it, the 15-minute default minimum session) because the inclusive "at least" reading is the easiest thing to get wrong; (c) absorbing rather than deleting `snap_window.py`, because its capture-window rule (AC-4.7, `snap_moments.window_ends_at`, SPEC:300) is needed by later slices and moving seven green tests costs one file (research §Alternative D).

## Implementation Checklist

### [ ] Phase 1: Environment and baseline

<!-- parallelizable: false -->

- [ ] Step 1.1: Install the worktree's dependencies from the root of `C:/dev/af-wt/dom-moment-draw`: `uv sync --project services/api` then `npm ci`
  - Why: CLAUDE.md "Commands" (install); STAGE-INPUT task "the worktree is fresh: install what CLAUDE.md says"
  - Success: both exit 0; `node_modules/` exists at the worktree root
  - Validation: `uv sync --project services/api && npm ci`
- [ ] Step 1.2: Record the baseline: `uv run --directory services/api pytest -q` (research: 133 passed) and `node scripts/check.mjs` exit code, in the changes log
  - Why: research §Constraints "Baseline today"; so a later red is attributable to this slice
  - Success: pytest reports 133 passed; the check's exit code and any pre-existing failing step (for example a missing Bicep CLI) are written down before any edit
  - Validation: `uv run --directory services/api pytest -q`; `node scripts/check.mjs`

### [ ] Phase 2: Tests first (red)

<!-- parallelizable: false -->

- [ ] Step 2.1: Create `services/api/tests/domain/test_moment_draw.py` with the module docstring `"""Snap-moment timing (AC-4.6 draw, AC-4.7 window): written before the domain code."""`, imports `from cotraining.domain.moment_draw import SessionTooShort, draw_moments, in_window, window_end`, `from cotraining.settings import Settings`, `from tests.fakes import FixedClock, SeededRandom`, and constants `SETTINGS = Settings()`, `START = datetime(2026, 3, 29, 7, 0, tzinfo=UTC)` (synthetic), `ONE_SECOND = timedelta(seconds=1)`, plus a helper `_fit(planned_minutes, s)` returning `(planned_minutes - 2 * s.snap_edge_margin_minutes) // s.snap_min_gap_minutes + 1` (whole minutes; tests are outside the scan root, so literals are allowed there)
  - Why: research §Selected Approach "Tests"; `services/api/AGENTS.md` test-first convention; pattern `tests/domain/test_snap_window.py:1-17`
  - Success: the file exists and imports the four names
  - Validation: (manual verification) — the import fails until Phase 3, which is the red run
- [ ] Step 2.2: Add a helper `_assert_valid(moments, started_at, planned_minutes, s)` in the same file asserting: `s.snaps_per_session_min <= len(moments) <= min(s.snaps_per_session_max, _fit(...))`; every moment tz-aware; `moments[0] >= started_at + timedelta(minutes=margin)`; `moments[-1] <= started_at + timedelta(minutes=planned_minutes - margin)`; each consecutive pair differs by at least `timedelta(minutes=gap)`; the tuple is strictly increasing; every moment has `microsecond == 0`
  - Why: AC-4.6 count, margins, gap (`SPEC.md:160`); ADR-01 second precision (research §Evidence "Spec")
  - Success: helper present, used by Steps 2.3-2.4
  - Validation: (manual verification) — exercised by Phase 3's green run
- [ ] Step 2.3: Add `test_ten_thousand_seeded_draws_hold_count_margins_and_gap`, parametrised over two settings: `Settings()` and `Settings(snaps_per_session_min=1, snaps_per_session_max=6, snap_edge_margin_minutes=3, snap_min_gap_minutes=7)`. For each, `rng = SeededRandom(20261221)`, loop `i in range(10_000)` with `planned = PLANNED[i % len(PLANNED)]` where `PLANNED` is the minutes from the smallest session that fits `min` for that settings object up to 240 (for example `range(first_fit, 241)`), call `draw_moments(rng, START, planned, s)` and `_assert_valid`. Also collect the counts seen and assert, for the longest session, that every count from `min` to `max` occurred at least once
  - Why: user requirement "seeded source over 10 000 draws asserting count, margins and gap"; research §Alternative C (the second settings object exercises the clamp with `max - min >= 2`)
  - Success: the test exists and covers both settings objects
  - Validation: `uv run --directory services/api pytest tests/domain/test_moment_draw.py -q` (red until Phase 3)
- [ ] Step 2.4: Add the boundary and short-session tests:
  - `test_default_minimum_session_draws_two_moments_at_the_edges`: `planned_minutes = SETTINGS.session_min_minutes` (15) with `SeededRandom(1)` returns exactly two moments, at `START + 5 min` and `START + 10 min` (span 5, gap 5, fit 2)
  - `test_exact_refusal_boundary_draws_min_pinned`: with `Settings(snaps_per_session_min=3, snaps_per_session_max=3)`, `planned = 2*margin + 2*gap` (20 minutes) draws exactly three moments at `+5`, `+10`, `+15` minutes
  - `test_short_session_draws_fewer_than_max`: with `Settings(snaps_per_session_min=2, snaps_per_session_max=6)`, 200 seeded draws at `planned = 2*margin + 2*gap` never exceed 3 moments and at least one draw asked for more (count 3 appears)
  - `test_session_that_cannot_fit_min_is_refused`: `planned = session_min_minutes - 1` (14) with default settings raises `SessionTooShort`; `str(exc)` contains no `:`-formatted time and no year digits of `START` (assert `"2026" not in str(exc)`)
  - `test_refusal_needs_no_random_call`: refusal happens before any `randbelow`, checked with a stub source whose `randbelow` raises `AssertionError`
  - `test_same_seed_same_draw`: two `SeededRandom(7)` sources give equal tuples for `planned = 60`
  - `test_invalid_arguments_raise_value_error` (parametrised): naive `started_at`; `planned_minutes` 0 and -1; `Settings(snaps_per_session_min=3, snaps_per_session_max=2)`; `Settings(snaps_per_session_min=0)`; `Settings(snap_min_gap_minutes=0)`; `Settings(snap_edge_margin_minutes=-1)` — each raises `ValueError`
  - Why: user requirement "plus the short-session and refusal cases"; research §Selected Approach steps 1-4 and §Open Decisions (inclusive boundaries, refusal type, secrecy)
  - Success: seven tests (one parametrised) present
  - Validation: `uv run --directory services/api pytest tests/domain/test_moment_draw.py -q` (red)
- [ ] Step 2.5: Copy the seven tests of `services/api/tests/domain/test_snap_window.py:20-52` into `test_moment_draw.py` unchanged except the import (now from `cotraining.domain.moment_draw`), with its `TRIGGER` and `WINDOW` constants
  - Why: research §Selected Approach "snap_window: absorb"
  - Success: the seven window tests exist in the new file
  - Validation: (manual verification) — compared in Step 4.2
- [ ] Step 2.6: Run the new file and record the red result (collection error: `ModuleNotFoundError: cotraining.domain.moment_draw`) in the changes log
  - Why: AGENTS.md "Conventions": the red run is recorded
  - Success: pytest exits non-zero naming the missing module
  - Validation: `uv run --directory services/api pytest tests/domain/test_moment_draw.py -q`

### [ ] Phase 3: The domain module (green)

<!-- parallelizable: false -->

- [ ] Step 3.1: Create `services/api/cotraining/domain/moment_draw.py` with a module docstring naming AC-4.6, AC-4.7 and ADR-01 and stating it absorbed W0's `snap_window`; imports only `from __future__ import annotations`, `from datetime import datetime, timedelta`, `from typing import Protocol`, `from cotraining.settings import Settings`. Define `class RandomBelow(Protocol): def randbelow(self, n: int) -> int: ...` and `class SessionTooShort(Exception)` whose `__init__(self, fits: int, minimum: int)` stores both and builds the message `f"session fits {fits} moments, needs at least {minimum}"`
  - Why: research §Constraints (no `cotraining.app` import; local protocol), §Open Decisions (refusal type, secrecy)
  - Success: module imports; `mypy` accepts `SeededRandom` as `RandomBelow`
  - Validation: `uv run --directory services/api mypy`
- [ ] Step 3.2: Move `_require_aware`, `window_end` and `in_window` from `snap_window.py:13-28` into `moment_draw.py` byte for byte
  - Why: research §Selected Approach "snap_window: absorb"
  - Success: the seven window tests pass
  - Validation: `uv run --directory services/api pytest tests/domain/test_moment_draw.py -q -k window`
- [ ] Step 3.3: Add `draw_moments(source: RandomBelow, started_at: datetime, planned_minutes: int, settings: Settings) -> tuple[datetime, ...]` implementing research §Selected Approach steps 1-6:
  1. validate: `_require_aware(started_at, "started_at")`; `planned_minutes <= 0` -> `ValueError`; `snaps_per_session_min < 1` or `> snaps_per_session_max` -> `ValueError`; `snap_min_gap_minutes <= 0` or `snap_edge_margin_minutes < 0` -> `ValueError`
  2. `second = timedelta(seconds=1)`; `margin = timedelta(minutes=settings.snap_edge_margin_minutes)`; `gap_s = timedelta(minutes=settings.snap_min_gap_minutes) // second`; `span_s = (timedelta(minutes=planned_minutes) - margin - margin) // second` (two subtractions, never `2 * margin`)
  3. `fit = span_s // gap_s + 1 if span_s >= 0 else 0`; if `fit < settings.snaps_per_session_min`: `raise SessionTooShort(fit, settings.snaps_per_session_min)` before any `randbelow` call
  4. `wanted = settings.snaps_per_session_min + source.randbelow(settings.snaps_per_session_max - settings.snaps_per_session_min + 1)`; `count = min(wanted, fit)`
  5. `slack = span_s - (count - 1) * gap_s`; `picks = sorted(source.randbelow(slack + 1) for _ in range(count))`
  6. return `tuple(started_at + margin + (u + i * gap_s) * second for i, u in enumerate(picks))`
  - Why: user requirement (draw per AC-4.6); research §Selected Approach and rationale (shift construction, draw-then-clamp, integer seconds)
  - Success: no literal other than `0`, `1`, `-1` in the module; every test in `test_moment_draw.py` passes
  - Validation: `uv run --directory services/api pytest tests/domain/test_moment_draw.py -q`; `uv run --directory services/api python -m tools.scan`

### [ ] Phase 4: Retire snap_window and record the decisions

<!-- parallelizable: false -->

- [ ] Step 4.1: Delete `services/api/cotraining/domain/snap_window.py` and `services/api/tests/domain/test_snap_window.py` (`git -C C:/dev/af-wt/dom-moment-draw rm` is not used: plain file deletion, the main session commits); leave `services/api/cotraining/domain/__init__.py` unchanged (it re-exports nothing)
  - Why: research §Selected Approach "snap_window"; W0 decision 10
  - Success: `git grep -n "snap_window\b" -- services/api` finds only the setting name `snap_window_seconds` (no `domain.snap_window` import)
  - Validation: `git -C C:/dev/af-wt/dom-moment-draw grep -n "domain.snap_window\|from cotraining.domain import snap_window" -- services/api` returns nothing
- [ ] Step 4.2: Confirm the absorbed tests are intact: the seven window test function names from the deleted file all appear in `test_moment_draw.py` and pass
  - Why: research §Alternative D (absorbing keeps seven tests green)
  - Success: `pytest -k "window or naive"` collects the seven and passes
  - Validation: `uv run --directory services/api pytest tests/domain/test_moment_draw.py -q -k "window or naive"`
- [ ] Step 4.3: In `services/api/AGENTS.md:5`, replace "has one exemplar domain function" with "has its first domain module, `cotraining.domain.moment_draw` (the AC-4.6 moment draw and the AC-4.7 capture window)"; change nothing else in the file
  - Why: CLAUDE.md non-negotiable 7 (docs ship with the code); research §Implementation impact
  - Success: the sentence no longer claims an exemplar
  - Validation: `grep -n "exemplar" services/api/AGENTS.md` returns nothing
- [ ] Step 4.4: Append to `docs/DECISIONS.md` a section `## W2 decisions (slice dom-moment-draw, 2026-12-21)` with the intro line "Taken unattended on the plan's recommendation; David may override any of them." and numbered items: (1) `snap_window` absorbed into `cotraining.domain.moment_draw` (window rule kept for AC-4.7; W0 decision 10 settled); (2) count is drawn uniformly from `[min, max]` then clamped to what fits (literal AC-4.6; identical to drawing from `[min, fit]` under the default 2-3 settings); (3) margins and gap are inclusive ("at least"), so the 15-minute minimum session fits exactly two moments, at 5 and 10 minutes, with no randomness in placement (a SPEC question for David, not changed here); (4) placement uses the shift construction, uniform over valid placements, fixed number of random calls, one-second granularity (ADR-01); (5) refusal is the domain exception `SessionTooShort` carrying counts only, never an instant; the Start route maps it later (`wp4-session-start-draw`); (6) the domain types the source with a local `RandomBelow` protocol instead of importing `cotraining.app.ports`; (7) nothing deployed: no I/O, no cloud, no remote (D6)
  - Why: user requirement "say which in DECISIONS.md, along with any other unattended decision"; pattern `docs/DECISIONS.md:22-24`
  - Success: the heading exists exactly once with the seven items
  - Validation: `grep -c "## W2 decisions (slice dom-moment-draw, 2026-12-21)" docs/DECISIONS.md` prints 1

### [ ] Phase 5: Validation

<!-- parallelizable: false -->

- [ ] Step 5.1: Run the domain file and the full Python suite
  - Commands: `uv run --directory services/api pytest tests/domain/test_moment_draw.py -q`; `uv run --directory services/api pytest -q`
  - Success: all pass; the total is 133 - 7 (removed file) + the new file's count
- [ ] Step 5.2: Negative control on the gap rule. Before editing, record `sha256sum services/api/cotraining/domain/moment_draw.py`. Change the shift in step 6 of `draw_moments` from `(u + i * gap_s)` to `(u + i * (gap_s - 1))` (the module is new and untracked, so `git checkout --` cannot restore it: restore by reversing the same edit). Run `uv run --directory services/api pytest tests/domain/test_moment_draw.py -q -k ten_thousand` and record that it fails on the gap assertion. Reverse the edit, re-run `sha256sum` and confirm the hash equals the recorded one, then re-run the file green
  - Success: the broken run fails naming the gap assertion; the restored file's sha256 matches; the file passes again
- [ ] Step 5.3: Run the slice's binding check from the worktree root
  - Commands: `node scripts/check.mjs`
  - Success: exit 0 (ruff check, ruff format --check, mypy strict, pytest, `tools.scan`, contracts, mobile and the rest all green)
- [ ] Step 5.4: Fix minor issues inline (ruff format, import order, mypy annotations in the new files only)
- [ ] Step 5.5: For anything beyond minor (a pre-existing check failure unrelated to this slice, such as a missing Bicep CLI, or a failure in a file outside this plan): stop, document it in the changes log with the baseline from Step 1.2, and hand back to Review

## Success Criteria

### Automated (scriptable — Implement runs the command)

- The 10 000-draw seeded test passes for both settings objects — Command: `uv run --directory services/api pytest tests/domain/test_moment_draw.py -q -k ten_thousand` — Traces to: user requirement (10 000 draws), AC-4.6
- Short-session, boundary and refusal tests pass — Command: `uv run --directory services/api pytest tests/domain/test_moment_draw.py -q` — Traces to: user requirement (short-session and refusal cases)
- The purity guard and literal scan are clean on the new module — Command: `uv run --directory services/api python -m tools.scan` — Traces to: user requirement (settings by parameter, never literals), research §Constraints
- No import of the old module remains — Command: `git -C C:/dev/af-wt/dom-moment-draw grep -n "domain.snap_window" -- services/api` (no output) — Traces to: W0 decision 10
- The DECISIONS section exists once — Command: `grep -c "## W2 decisions (slice dom-moment-draw, 2026-12-21)" docs/DECISIONS.md` prints 1 — Traces to: user requirement
- The repository check passes — Command: `node scripts/check.mjs` exits 0 — Traces to: user requirement (verification)
- No forbidden file changed — Command: `git -C C:/dev/af-wt/dom-moment-draw status --short` lists only the six files under "Files this plan touches" (plus tracking files) — Traces to: STAGE-INPUT file ownership

### Manual (requires human verification — Review surfaces, Implement does not fake-pass)

- The negative control actually broke and actually restored the gap rule — How to verify: read the changes log's recorded failing output (gap assertion) and the two equal sha256 values — Traces to: user requirement (negative control)
- The refusal and the module never expose an instant — How to verify: read `SessionTooShort.__init__` and every `raise` in `moment_draw.py`; no message formats a `datetime` — Traces to: AC-4.6 "no log line exposes a moment's time"

## Testing

Characterisation first: the seven `snap_window` tests are copied verbatim (import line aside) into the new test file before the module exists, so the absorbed window rule keeps its pinned behaviour. The draw is test first: Phase 2 writes the property test (two settings objects, 10 000 seeded draws each, asserting count bounds, both margins, the gap, ordering, tz-awareness and second granularity), the boundary tests (default 15-minute minimum, exact refusal boundary, one minute below it, short session drawing fewer than max), determinism, refusal before any random call, and argument validation; the red run (missing module) is recorded. Suites: `pytest` under `services/api`, then `node scripts/check.mjs`. Negative control: Step 5.2 weakens the gap shift by one second per index and must see the 10 000-draw test fail on the gap assertion, then restores the file and proves the restore by sha256.

Why it was not caught: N/A - new work, nothing existed to catch.

## Falsifiable Verification

- Every drawn moment lies at least `snap_edge_margin_minutes` after `started_at` and at least that before `started_at + planned_minutes`. Fails when: the 10 000-draw test reports an assertion on `moments[0] >= started_at + margin` or `moments[-1] <= end - margin`.
- Consecutive moments are at least `snap_min_gap_minutes` apart. Fails when: the 10 000-draw test reports a consecutive difference below the gap, as the Step 5.2 negative control deliberately produces.
- The count lies in `[min, min(max, fit)]` and every count from `min` to `max` occurs for a long session. Fails when: the count assertion fires, or the "every count occurred" assertion lists a missing count.
- A session that cannot fit `snaps_per_session_min` is refused with `SessionTooShort` before any random call. Fails when: `pytest.raises(SessionTooShort)` reports "DID NOT RAISE", or the stub source's `AssertionError` surfaces.
- The domain module carries no settings literal and no banned clock or random name. Fails when: `python -m tools.scan` prints a finding for `cotraining/domain/moment_draw.py`.
- `snap_window` is gone and its rule survives. Fails when: `git grep domain.snap_window` prints a line, or any of the seven window tests fails or is missing.

## Bug Class and Guard

N/A - new work, not a bug fix; no defect class to count.

## Risks

- `node scripts/check.mjs` fails on a step this slice does not touch (no Bicep CLI for `infra/verify.mjs`, mobile tests on a fresh `npm ci`) — Mitigation: Step 1.2 records the baseline before any edit; Step 5.5 documents a pre-existing failure instead of working around it.
- A literal in the new module collides with a settings default (2, 3, 5, 15, 60, ...) — Mitigation: Step 3.3 writes every number through `timedelta` and `Settings`; `tools.scan` runs in Step 3.3 and in the check.
- The negative control's restore silently differs from the original (the file is untracked, so `git checkout --` cannot restore it) — Mitigation: sha256 before and after, compared in Step 5.2.
- A sibling W2 slice also edits `services/api/AGENTS.md` line 5 — Mitigation: the edit is a single phrase; a text conflict at landing is resolved by keeping both slices' facts (see Open Decisions).
- `mypy` strict rejects `SeededRandom` against the local protocol — Mitigation: the protocol mirrors `ports.py:19-26` exactly (`randbelow(self, n: int) -> int`); if mypy still objects, annotate in the test file only.

## Open Decisions (resolve before implementing)

- Count when the session cannot fit the drawn count — Recommended: draw from `[min, max]` then clamp to `fit` (literal AC-4.6; identical to drawing from `[min, fit]` under default settings). Impact if deferred: none today; recorded as W2 decision 2 for David to override.
- Absorb or delete `snap_window.py` — Recommended: absorb into `moment_draw.py` (one module, one test file). Impact if deferred: W0 decision 10 stays open and a later slice re-writes the window rule; recorded as W2 decision 1.
- Editing `services/api/AGENTS.md` though the task's ownership list does not name it — Recommended: edit the one Overview phrase (inside `services/api`, not forbidden; docs ship with the code). Impact if deferred: the AGENTS.md claims an exemplar that no longer exists.
- Inclusive boundaries (equality allowed for both margins and the gap) — Recommended: inclusive ("at least", SPEC:160); the 15-minute minimum session then draws two fixed instants. Impact if deferred: none for code; the zero-randomness minimum session is a SPEC question for David, recorded as W2 decision 3.

## Out of Scope

- The Start route, the `fire_at` column, the `Scheduler` port, the queue and the moment job — Reason: `wp4-session-start-draw` (WAVE-PLAN:108); D6 keeps WP4 I/O locked.
- Mapping `SessionTooShort` to an HTTP status — Reason: route wiring, later slice.
- The AC-4.6 route-enumeration test (no route, field or log line exposes `fire_at`) — Reason: needs routes; belongs to the Start route slice.
- AC-4.12 missed-moment counting — Reason: end-of-session wiring; this slice only returns exactly the moments drawn, so `len(result)` is the drawn count.
- Reconciling `session_min_minutes` with margin and gap in SPEC 6A — Reason: a SPEC decision for David, not code (research §Potential Next Research).
- `settings.py`, `pyproject.toml`, `uv.lock`, `scripts/check.mjs`, `tools/scan_allowlist.py`, anything else outside `services/api` except `docs/DECISIONS.md` — Reason: task file ownership.
