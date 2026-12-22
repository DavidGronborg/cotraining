<!-- markdownlint-disable-file -->
<!-- skill: rpi-implement 1.0.4 | fc18a1a671ed | workflow: wf-wave run wf-wave-dom-week-close-streak-verdict | agent: implement:dom-week-close-streak-verdict -->
# Changes: dom-week-close-streak-verdict

**Related plan:** `.rpi-tracking/plans/2026-12-21/dom-week-close-streak-verdict-plan.md`
**Implementation date:** 2026-12-21 (run date from STAGE-INPUT; the wall clock passed midnight during the stage)
**Cadence:** run-to-handoff (unattended, wf-wave)
**Repo:** cotraining worktree `C:/dev/af-wt/dom-week-close-streak-verdict`, branch `run/dom-week-close-streak-verdict`, base `4440ada`. Commands from the repo's `CLAUDE.md`.

## Summary

Three pure domain modules on top of the landed W2 state machines, with no landed module changed. `cotraining.domain.week_close` counts a week from per-member tallies (`week_outcome`: succeeded only if every member's verified plus rescued count meets target), gives the rescue gate the session machine's `Rescue` expects (`rescue_available`), names the members short of target (`members_short`, for AC-5.8) and closes the week only once the week end and the last open rescue window have passed (`close_week`, which wraps `pact_week.decide`, whose `Close` has no timing guard). `cotraining.domain.streak` holds `next_streak` (+1 on success, 0 on failure), `fold_streak` and `streak_state` (AC-6.7: building, at_risk, rescued, lost, milestone; pact-level inputs only, so both partners see the same value). `cotraining.domain.verdict` holds `auto_verdict` (the machine's `AutoApprove`, no extra guard), `verdict_due` (agrees with the machine exactly, F-M4) and `snap_counts_consistent`. Nothing reads a snap count, so a zero-snap manual check-in (cotraining-D8) is verified, auto-approved and counted like any other session. Hypothesis 6.177.1 was added as a dev dependency and seven derandomized properties cover the AC-5.7 invariants over event sequences replayed through the real machines. A W3 decisions section records ten decisions, D8 among them. Rework round 2 (review F-M1, F-M2, F-m1, F-m2, F-m3) replaced the snap-count property with a replay of generated snap-moment command scripts through `snap_moment.decide`, added run-twice properties for the session and moment job steps, made `close_week` defer to the week machine before timing or counting a week that is not locked, and recorded four more negative controls. `node scripts/check.mjs` exits 0 with the slice staged.

## Changes

### Added

- `services/api/cotraining/domain/week_close.py` — `MemberTally`, `rescue_available`, `validate_tallies`, `week_outcome`, `members_short`, `week_close_ready_at`, `close_week`
- `services/api/cotraining/domain/streak.py` — `StreakState`, `next_streak`, `fold_streak`, `StreakInputs`, `streak_state`
- `services/api/cotraining/domain/verdict.py` — `verdict_due`, `auto_verdict`, `snap_counts_consistent`
- `services/api/tests/domain/test_week_close.py` — counting, rescue gate, malformed tallies, the close guard before/at/after rescue windows, close twice, manual check-in tally (D8)
- `services/api/tests/domain/test_streak.py` — one test per `streak_state` and per transition with a frozen clock, precedence, the at_risk boundary on both sides, no member/viewer input
- `services/api/tests/domain/test_verdict.py` — deadline boundary, every non-submitted status refused, twice, F-M4 complement with Approve, zero-snap manual check-in auto-approved (D8), snap count consistency
- `services/api/tests/domain/test_week_close_properties.py` — Hypothesis properties 1-6 (eight tests after rework 2: idempotence has one for week close, one for the verdict and one for MarkMissed/ExpireDispute; property 5 replays snap moments and runs ExpireWindow/MarkNotReached twice)

### Modified

- `services/api/pyproject.toml` — dev group gains `hypothesis>=6.177.1` (by `uv add --dev hypothesis`)
- `services/api/uv.lock` — `hypothesis` 6.177.1 and `sortedcontainers` 2.4.0 (70 lines added, nothing removed)
- `docs/DECISIONS.md` — new section `## W3 decisions (slice dom-week-close-streak-verdict, 2026-12-21)` inserted directly before `## David's decisions` (insert only, 15 lines)

### Removed

- none

## Validation

### Phase 0: Setup

- `npm ci` — pass (exit 0); `uv sync --project services/api` — pass
- Characterisation baseline on the untouched domain tests (`pytest tests/domain` excluding the new files, run before any new test existed beside them) — 651 passed
- `uv add --directory services/api --dev hypothesis` — pass; `python -c "import hypothesis"` prints `6.177.1`

### Phases 1-4: modules and example tests

- `uv run --directory services/api pytest tests/domain/test_week_close.py tests/domain/test_streak.py tests/domain/test_verdict.py tests/domain/test_week_close_properties.py` — pass (75 passed)
- `uv run --directory services/api ruff check` / `ruff format --check` — pass (after `ruff format` and two import-order fixes in tests; five comment rules shortened below 100 columns)
- `uv run --directory services/api mypy` — pass (no issues in 73 source files)
- `uv run --directory services/api python -m tools.scan` — clean (no clock/random read, no rule literal)

### Phase 5: Hypothesis properties and negative control

- `uv run --directory services/api pytest tests/domain/test_week_close_properties.py --hypothesis-show-statistics` — 7 passed; each property "Stopped because settings.max_examples=200"
- Negative control: `rescue_available` changed to `rescues_used <= settings.rescues_per_week` (grep confirmed line 50 read `<=` before the run). Result: exit 1, two failures, `test_a_replayed_week_never_exceeds_its_rescues` and `test_week_close_twice_changes_nothing_the_second_time` (the latter through `ValueError: 2 rescues exceed rescues_per_week (1)` from `validate_tallies`). Falsifying example of the rescue property:

  ```
  E       AssertionError: assert 1 <= 0
  E       Failing test case: test_a_replayed_week_never_exceeds_its_rescues(
  E           slots={'user-synthetic-a': [], 'user-synthetic-b': ['missed']},
  E           targets={'user-synthetic-a': 1, 'user-synthetic-b': 1},
  E           attempts=[(0, 0)],
  E           rescues_per_week=0,
  E       )
  ```

  Restored by reverting the edit with `sed` (the file was untracked at the time, so `git checkout --` did not apply); grep confirms line 50 reads `<` again, and the property file passes (7 passed).

### Phase 6: DECISIONS

- `git diff docs/DECISIONS.md` — 15 insertions, 0 deletions

### Phase 7: Project-wide validation

- Slice files staged (`git add`, no commit): the ten paths under Added and Modified; `git diff --cached --name-only` lists exactly those
- `node scripts/check.mjs` — pass, exit 0: "check: all 14 steps ok (--fast)" (secret scan, ruff, format, mypy, pytest 861 passed / 59 skipped (database tests, Postgres not running), scan, contracts, mobile lint, typecheck, test 206 passed); 2 min 30 s wall
- `git diff --name-only main -- services/api/cotraining/domain/pact_week.py services/api/cotraining/domain/planned_session.py services/api/cotraining/settings.py` — prints nothing
- `grep -n snap_count services/api/cotraining/domain/week_close.py services/api/cotraining/domain/streak.py` — prints nothing (D8)

### Rework 2 (2026-12-22 wall clock, run date 2026-12-21)

- `uv run --directory services/api ruff check` (after `--fix` of one import order) / `ruff format --check` — pass; `mypy` — pass (no issues in 73 source files)
- `uv run --directory services/api pytest tests/domain/test_week_close.py tests/domain/test_streak.py tests/domain/test_verdict.py tests/domain/test_week_close_properties.py --hypothesis-show-statistics` — 79 passed; each property stopped at `max_examples=200`. Statistics: the session job-step property reaches `mark_missed on due: Transitioned` (27%) and `expire_dispute on disputed: Transitioned` (28%) as well as every refusal; the moment property ends moments `captured` (18%) and `missed` (91%) and covers drawn 0 to 6 (`@example(scripts=[])` pins drawn 0, D8).
- Negative controls (a session scratchpad script: patch with sed, `git diff -U0` shows the patch applied, run the property file, `git checkout --` restores from the index, `git diff --quiet` confirms clean):
  - C1, F-M1: snap_moment `(CAPTURED, EXPIRE_WINDOW)` made `Allow(_expire_window)` — FAILED `test_drawn_moments_end_captured_or_missed_exactly_once`; restored clean
  - C2, F-M2: planned_session `(MISSED, MARK_MISSED)` made `Allow(_mark_missed)` — FAILED `test_session_job_steps_twice_change_nothing_the_second_time`; restored clean
  - C3, F-m2: `week_outcome` `>=` to `>` — FAILED `test_success_iff_every_member_meets_target` and `test_a_replayed_week_never_exceeds_its_rescues` (falsifying: both members at target 1 with total 1); restored clean
  - C4, F-m2: `next_streak` returns `count` on failure — FAILED `test_the_streak_counts_trailing_successes` (falsifying: `[SUCCEEDED, FAILED]`, `assert 1 == 0`); restored clean
  - C5, F-m2: pact_week `(SUCCEEDED|FAILED, CLOSE)` made `Allow(_close)` — FAILED `test_week_close_twice_changes_nothing_the_second_time`; restored clean
  - After the run, `git status --short services/api` lists only the slice's staged files; no landed module is modified.
- `git diff --name-only main -- pact_week.py planned_session.py snap_moment.py settings.py` (full paths under `services/api/cotraining/`) — prints nothing
- Slice files staged (no commit); `node scripts/check.mjs` — pass, exit 0: "check: all 14 steps ok (--fast)" (pytest 865 passed / 59 skipped, scan clean, contracts current, mobile 206 passed)

### Manual verification (pending human)

- The `streak_state` precedence (`lost > milestone > at_risk > rescued > building`) and the "until the first verified session" display rule read right for the app — How to verify: David reads W3 decisions items 3 and 4 in `docs/DECISIONS.md` — Status: **pending human verification**

## Rework 2

Work list: `.rpi-tracking/reviews/2026-12-21/dom-week-close-streak-verdict-review.md` (Needs Rework: 0 critical, 2 major, 3 minor).

| Finding or defect | Files changed | Note |
|---|---|---|
| F-M1 (RT1) | `services/api/tests/domain/test_week_close_properties.py`, `docs/DECISIONS.md` | Property 5 replaced: 0 to 6 drawn moments, each driven through `snap_moment.decide` by a generated script of Trigger, Capture, CaptureFailed, ExpireWindow and MarkNotReached at offsets around `fire_at`; refusals must keep the state; the session-end job then marks a scheduled moment not reached and expires an open window. Every moment must end terminal, and the `moment_captured`/`moment_missed` event counts must satisfy `snap_counts_consistent(..., drawn)`. `@example(scripts=[])` keeps D8 (none drawn). DECISIONS item 10 now says what the property replays. Control C1. |
| F-M2 (RT2) | `services/api/tests/domain/test_week_close_properties.py`, `docs/DECISIONS.md` | New `test_session_job_steps_twice_change_nothing_the_second_time`: MarkMissed and ExpireDispute run twice on every replayed session (slots gain `disputed` and `due`, so both steps also transition). Property 5 runs ExpireWindow and MarkNotReached twice. Shared `_assert_second_run_is_a_noop`: second run Refused, state unchanged; a transitioned first run emitted one event and the second is `terminal_state`; a refused first run repeats exactly. Heading and DECISIONS item 10 name all six steps. Control C2. |
| F-m1 (RT3, RT4) | `services/api/cotraining/domain/week_close.py`, `services/api/tests/domain/test_week_close.py`, `docs/DECISIONS.md` | `close_week` sends a week that is not locked to `pact_week.decide` before the timing guard and before counting (every non-locked pair in the table is a Deny that never reads the outcome). A closed week is `terminal_state` even before its ready instant or with malformed tallies; a planning week is `illegal_transition`. Two new example tests (one parametrized over succeeded and failed); DECISIONS item 2 updated. |
| F-m2 (RT5) | none (validation only) | Controls C3 (success iff target), C4 (streak fold) and C5 (close idempotence) added beside the round-1 rescue control; each patch was shown applied, failed its property, and was restored. |
| F-m3 (RT6) | none | Kept `week_close_ready_at` (the review leaves it to the implementer): it names the AC-5.6 instant, `close_week` reads clearer with it and tests pin it. Already recorded under Additional or Deviating Changes. |

No dirty path that this stage did not write was touched. The research, plan and review logs and the findings log are unchanged.

## Plan step status

The plan is read-only after its gate: every step's mark lives here, never in the plan file.

| Step | Status | Note |
|---|---|---|
| Step 0.1 | `[x]` | `npm ci`, `uv sync`; baseline 651 domain tests pass |
| Step 0.2 | `[x]` | `hypothesis>=6.177.1` in the dev group; `uv.lock` updated |
| Step 1.1 | `[x]` | `week_close.py`: `MemberTally` with `total` |
| Step 1.2 | `[x]` | `rescue_available` |
| Step 1.3 | `[x]` | `validate_tallies`, `week_outcome` |
| Step 1.4 | `[x]` | `members_short` |
| Step 1.5 | `[x]` | `close_week` (+ `week_close_ready_at`, see Additional) |
| Step 2.1 | `[x]` | `streak.py`: `next_streak` |
| Step 2.2 | `[x]` | `fold_streak` |
| Step 2.3 | `[x]` | `StreakState`, `StreakInputs` |
| Step 2.4 | `[x]` | `streak_state` with the plan's precedence |
| Step 3.1 | `[x]` | `verdict.py`: `verdict_due` |
| Step 3.2 | `[x]` | `auto_verdict` |
| Step 3.3 | `[x]` | `snap_counts_consistent` |
| Step 4.1 | `[x]` | `test_week_close.py` |
| Step 4.2 | `[x]` | `test_streak.py` |
| Step 4.3 | `[x]` | `test_verdict.py` |
| Step 5.1 | `[x]` | `test_week_close_properties.py`, properties 1-6 |
| Step 5.2 | `[x]` | negative control failed as expected, restored, passes |
| Step 6.1 | `[x]` | W3 decisions section, items 1-10 |
| Step 7.1 | `[x]` | slice files staged, not committed |
| Step 7.2 | `[x]` | `node scripts/check.mjs` exit 0 |
| Step 7.3 | `[x]` | ruff format, import order, comment line length fixed inline |
| Step 7.4 | `[x]` | nothing beyond minor; no landed module needed a change |
| Rework 2: F-M1 | `[x]` | property 5 replays snap moments (see Rework 2) |
| Rework 2: F-M2 | `[x]` | run-twice properties for MarkMissed, ExpireDispute, ExpireWindow, MarkNotReached |
| Rework 2: F-m1 | `[x]` | `close_week` defers to the machine for a non-locked week |
| Rework 2: F-m2 | `[x]` | controls C3, C4, C5 recorded |
| Rework 2: F-m3 | `[x]` | kept by choice, reason recorded |

## Additional or Deviating Changes

- `week_close_ready_at(week_end_at, rescue_deadlines)` added in `week_close.py` as a named delegate to `planning_rules.week_close_at`.
  - Reason: research's implementation preview names it; `close_week` reads clearer with it, and tests pin it.
  - Trace: Step 1.5
- `streak_state` also raises `ValueError` on a negative count and on a naive `now`; `verdict_due` refuses a naive `now`.
  - Reason: the module conventions (`require_aware`, `ValueError` for malformed input only).
  - Trace: Steps 2.4, 3.1
- Property 3 is two tests (week close, verdict) and adds a check that a too-early `close_week` repeated returns the same refusal.
  - Reason: one property per step keeps a falsifying example readable.
  - Trace: Step 5.1
- Property 2 also varies `rescues_per_week` from 0 to 3 (via `dataclasses.replace` on `Settings`) instead of using the default only.
  - Reason: the invariant is "at most `rescues_per_week`"; a varied limit makes the property stronger and the negative control fail on a smaller example.
  - Trace: Step 5.1
- Negative-control restore used a reverse `sed`, not `git checkout --`.
  - Reason: the file was untracked then; `git checkout --` cannot restore an untracked file. Grep confirmed the original line.
  - Trace: Step 5.2
- Rework 2: `close_week` passes a placeholder `WeekOutcome.FAILED` to `pact_week.decide` for a week that is not locked.
  - Reason: `Close` requires an outcome, and every non-locked pair in `pact_week.RULES` is a `Deny`, which never reads it; building the refusal here would duplicate the machine's table. Commented in the code.
  - Trace: F-m1
- Rework 2: the property slots gain `disputed` and `due`, which also widens properties 2 and 3 (neither counts toward a tally).
  - Reason: without them MarkMissed and ExpireDispute never transition in the run-twice property.
  - Trace: F-M2
- Rework 2 negative controls C1, C2 and C5 patched landed modules (`snap_moment.py`, `planned_session.py`, `pact_week.py`) for one test run each and restored them with `git checkout --`; `git diff --quiet` confirmed each clean, and the landed-module diff against `main` is empty.
  - Reason: the idempotence and snap invariants rest on the machines' tables, so breaking a table entry is the cheapest way to show the property can fail. The slice changes no landed module.
  - Trace: F-M1, F-M2, F-m2
- Running Hypothesis creates `services/api/.hypothesis/` (its example cache). It writes its own `.gitignore` and does not appear in `git status`; it was left in place.
  - Trace: Step 5.1
- `services/api/AGENTS.md`'s overview line lists domain modules by example only (`moment_draw`); it was not edited, because the task's file ownership does not list it and sibling slice `dom-game-projections` adds modules in the same wave. Flagged for the union review: one line naming the new modules could be added at landing.
  - Trace: out-of-band (docs ship with code)

## Blockers

None. Every plan step is `[x]`; no landed state machine module needed a change. (The section is kept although empty because the workflow requires this heading.)

## Release Summary

Ten files affected in the cotraining repo (seven added, three modified), plus this changes log; rework 2 changed four of them (`week_close.py`, `test_week_close.py`, `test_week_close_properties.py`, `docs/DECISIONS.md`). No runtime dependency, settings key, schema, migration, route or contract changes; `hypothesis` is a dev-only dependency. No landed state machine changed. Nothing deploys; the files are staged in the worktree and not committed (the main session owns commits). Shared-file note for landing beside `dom-game-projections`: `docs/DECISIONS.md` (one contiguous section before `## David's decisions`), and `pyproject.toml`/`uv.lock` if the sibling also adds a dev dependency, in which case re-run `uv lock`.
