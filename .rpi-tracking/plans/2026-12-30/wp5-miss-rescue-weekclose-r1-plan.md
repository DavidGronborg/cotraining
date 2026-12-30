<!-- markdownlint-disable-file -->
<!-- skill: rpi-plan 1.1.0 | 9902e1db174e | workflow: wf-wave run wf-wave-wp5-miss-rescue-weekclose-r1 | agent: plan:wp5-miss-rescue-weekclose-r1 -->
# Implementation Plan: wp5-miss-rescue-weekclose, re-review round 1 (land-ready on main a961e6a)

**Research:** `.rpi-tracking/research/2026-12-30/wp5-miss-rescue-weekclose-r1-research.md`
**Date:** 2026-12-30
**Task kind:** change - STAGE-INPUT `taskKind`; a land-ready pass over a reviewed slice, no new behaviour
Recurrence verdict: DOWN - plans resting on stale migration-order text go down because the 0012 docstring, DECISIONS decision 4 and the migration tests' comments state the landed parent 0010 instead of a re-point promise

Repo: cotraining (worktree `C:/dev/af-wt/wp5-miss-rescue-weekclose-r1`, branch `run/wp5-miss-rescue-weekclose-r1`, base main a961e6a). Its `CLAUDE.md` governs; the verification command is `node scripts/check.mjs` (`CLAUDE.md` "Commands"). The round-0 slice is staged in the index; every edit below lands on top of it and is staged with it.

## Overview

Confirm the staged round-0 slice on main a961e6a and make it land-ready with a text-and-test-comment pass (stale 0011 text, the round-0 Minors, the RT1 and analytics known interactions) and a green `node scripts/check.mjs`, adding no code path and no analytics event.

## Objectives

### User Requirements

- "confirm the staged slice on the new main and land-ready it. Do not add scope." — Source: task
- "Check that it integrates with what landed since ea24027 (wp10-admin-metrics-crash, wp10-metrics-analytics ..., wp6-mobile-recap), in particular whether the new tick step or pact completion should emit an analytics event the analytics slice already defines (only if the analytics catalogue already names it; otherwise a named follow-up)." — Source: task
- "Migration 0012 stays with down_revision 0010 and HEAD_REVISION 0012 ... 0011 is unused" — Source: task
- "RT1, the final week's week_closed reminder after pact completion, belongs to wp7-triggers-nudges ... note it in this slice's DECISIONS section only as a known interaction." — Source: task
- "Fix any Major the review finds." — Source: task (research: none; round 0 had 0 Major)
- "Verification: node scripts/check.mjs exits 0 with the slice staged." — Source: task
- Bounds D6: no camera, media, push or realtime I/O; synthetic only; no secrets; no deploy, az, gh, eas or git remote; no edit under `apps/`, `scripts/spikes/`, `infra/`. — Source: task

### Derived Objectives

- Record that no analytics event is emitted: the closed catalogue (`cotraining/app/analytics.py:38-46`) names none for completion or the tick's isolation, and the analytics slice's own follow-up covers the tick's transitions (`docs/DECISIONS.md:931`). — Derived from: research §Selected Approach, §Alternatives A and B
- Replace the stale "0011 and 0013 to 0016 reserved ... the landing order re-points it" text with the landed order. — Derived from: research §Evidence (`0012_pact_completion_grants.py:19-20`, DECISIONS decision 4)
- Close the round-0 Minors that are text or one assertion: F-m1, F-m3, F-m4/F-m5 (RT8/RT9), RT5, RT19; record F-m2's negative control in the changes log. — Derived from: research §Selected Approach, round-0 review lines 37-41, 64, 78

## Root Cause and Fix

N/A - change: a land-ready pass, not a defect fix.

## Context

### Files this plan touches

- `docs/DECISIONS.md` — modify: W12a section, decisions 3, 4, 7 (lines 944-960 in the staged tree)
- `services/api/alembic/versions/0012_pact_completion_grants.py` — modify: docstring lines 19-20 only
- `services/api/cotraining/app/pact/commands.py` — modify: section comment lines 564-565 only
- `services/api/tests/app/test_rescue_tick.py` — modify: comment at line 300
- `services/api/tests/app/test_checkin_tick.py` — modify: assertion at line 445
- `services/api/tests/db/support.py` — modify: comment at line 40
- `services/api/tests/db/test_pact_completion_migration.py` — modify: comment at line 32
- `services/api/cotraining/app/analytics.py` — read-only reference (the closed catalogue)
- `services/api/cotraining/app/checkin/commands.py` — read-only reference (analytics in handlers only, `:94-98`, `:312-316`)
- `services/api/cotraining/app/checkin/tick.py`, `services/api/cotraining/jobs/tick.py`, `services/api/cotraining/composition.py`, `services/api/cotraining/adapters/db/grants.py`, `services/api/cotraining/app/pact/model.py`, `services/api/AGENTS.md` — read-only reference (staged round-0 work, confirmed unchanged by W12b)
- `.rpi-tracking/changes/2026-12-30/wp5-miss-rescue-weekclose-r1-changes.md` — add (the implement stage's log)
- `node_modules` in the worktree — environment only, git-ignored, never staged

### Standards to follow

- `C:/dev/af-wt/wp5-miss-rescue-weekclose-r1/CLAUDE.md` and `services/api/AGENTS.md` — the repo's commands, module boundaries, one `run_command` per command
- `docs/DECISIONS.md` slice-section convention — numbered decisions, "VERIFY (David)" for product rules, named follow-ups in the last item (research §Conventions Observed)
- Line endings: keep each file's existing endings (LF in the worktree); ruff format governs the Python files

### External dependencies

- None new. The compose Postgres `cotraining-postgres-1` for the DB tests (localhost only); Node workspaces' `node_modules` for the JS half of the check.

## Adjacent Code

- `services/api/cotraining/app/checkin/commands.py:312-316` — `_record` sends analytics after `run_command` returns, in handlers only. Does not change: the tick's new isolation and `complete_ended` add no handler, and the catalogue names no event for them (research §Alternative A).
- `services/api/cotraining/app/analytics.py:38-46` — the closed `AnalyticsEvent` set. Does not change: adding `pact_completed`/`week_closed` would edit the analytics slice's closed set (research §Alternative B).
- `services/api/cotraining/composition.py:21, :168` — W12b's analytics wiring beside the staged `build_pact_tick`. Does not change: merged cleanly, `build_pact_tick` untouched (research §Evidence).
- `services/api/cotraining/app/planning/tick.py:248-257` — the lock's `plan_incomplete`/`plan_mismatch` refusal. Does not change: F-m4/F-m5 is recorded as a gap and a follow-up, not fixed here.
- `services/api/alembic/versions/0010_erasure_export_retention.py:64-65` — 0012's parent. Does not change.

## Simplest Version Considered

The smallest change that meets the task is none at all: the Python half of `node scripts/check.mjs` is already green twice on a961e6a with the slice staged. That leaves the docstring and decision 4 stating a re-point that will never happen, the RT1 and analytics interactions unrecorded, and an exit 0 of the full check unshown. This plan adds only those text fixes, the round-0 Minors that are one line each (they sit in files the slice already changes), one negative control recorded in the log, and the environment fix the check needs. No code path changes.

## Implementation Checklist

### [ ] Phase 1: Stale migration-order text

<!-- parallelizable: true -->

- [ ] Step 1.1: Replace the docstring sentence at `services/api/alembic/versions/0012_pact_completion_grants.py:19-20` with: "``down_revision`` is 0010, the landed head: revision 0011 is unused (wp6-projections-replay-ledger closed as already shipped) and this revision lands first of W12a's migrations." Leave `revision`/`down_revision` values untouched.
  - Why: research §Evidence (`:19-20` stale); task "0012 stays with down_revision 0010"
  - Success: `grep -n "re-point\|reserved" services/api/alembic/versions/0012_pact_completion_grants.py` prints nothing; `down_revision ... = "0010"` still on line 29
  - Validation: `grep -n "re-point\|reserved\|down_revision" services/api/alembic/versions/0012_pact_completion_grants.py`
- [ ] Step 1.2: In `docs/DECISIONS.md` W12a decision 4, replace "`down_revision` is 0010 in this slice's tree; 0011 and 0013 to 0016 are reserved by parallel slices, and the landing order re-points it." with "`down_revision` is 0010, the landed head; 0011 is unused (`wp6-projections-replay-ledger` closed as already shipped by `wp6-projections-stats-api`) and 0012 lands first of W12a's migrations, so nothing re-points it. `HEAD_REVISION` is 0012 (`tests/db/support.py`)."
  - Why: research §Selected Approach; task migration bullet
  - Success: the W12a section contains no "reserved by parallel slices" and no "re-points"
  - Validation: `grep -n "reserved by parallel\|re-points it" docs/DECISIONS.md` prints no line inside the W12a section (lines after `## W12a decisions`)
- [ ] Step 1.3: Change the comment at `services/api/tests/db/test_pact_completion_migration.py:32` to "# 0012's parent, the landed head before it (0011 is unused); a downgrade lands here." Keep `BEFORE = "0010"`.
  - Why: RT19 (round-0 review line 78, 85), research §Implementation impact
  - Success: no "re-points" text in the file; `BEFORE = "0010"` unchanged
  - Validation: `grep -n "re-point\|BEFORE" services/api/tests/db/test_pact_completion_migration.py`
- [ ] Step 1.4: Keep `HEAD_REVISION = "0012"` at `services/api/tests/db/support.py:41`; edit only the comment on line 40 if it implies a placeholder (it reads "the next revision edits this one line", which is correct: leave it unchanged when so, and note "checked, unchanged" in the changes log).
  - Why: research §Implementation impact (RT19 sibling); task "HEAD_REVISION 0012"
  - Success: line 41 still `HEAD_REVISION = "0012"`
  - Validation: `grep -n "HEAD_REVISION" services/api/tests/db/support.py`

### [ ] Phase 2: Round-0 Minors and the known interactions

<!-- parallelizable: false -->

- [ ] Step 2.1: F-m1: in `services/api/cotraining/app/pact/commands.py:564-565`, change "(W12a decision 3)" after `expire_pauses` is not wired to "(W12a decision 5)". Comment only.
  - Why: round-0 review F-m1 (line 37); research §Implementation impact
  - Success: the comment cites decision 5; `git diff -- services/api/cotraining/app/pact/commands.py` (worktree vs index) shows one comment line
  - Validation: `git -C C:/dev/af-wt/wp5-miss-rescue-weekclose-r1 diff -- services/api/cotraining/app/pact/commands.py`
- [ ] Step 2.2: F-m3: in `services/api/tests/app/test_rescue_tick.py:300`, change the comment to "# the week closes (beat runs the check-in steps only)", and put "# then the pact completes" on the `complete_ended()` assertion line below it.
  - Why: round-0 review F-m3 (line 39)
  - Success: comments match what each line asserts; no assertion changed
  - Validation: `git -C C:/dev/af-wt/wp5-miss-rescue-weekclose-r1 diff -- services/api/tests/app/test_rescue_tick.py`
- [ ] Step 2.3: RT5: in `services/api/tests/app/test_checkin_tick.py:445`, replace `assert (await world.pacts.complete_ended()).done == 0  # its week is still locked` with a `report` binding and `assert (report.done, report.failures) == (0, ())  # its week is still locked: refused weeks_open, not a failure`.
  - Why: round-0 review RT5 (line 64): the app-level refusal must not leak into `failures`
  - Success: `uv run --directory services/api pytest tests/app/test_checkin_tick.py -q` passes
  - Validation: `uv run --directory services/api pytest tests/app/test_checkin_tick.py -q`
- [ ] Step 2.4: F-m4/F-m5 (RT8/RT9): in `docs/DECISIONS.md` W12a decision 3, after "a pact whose weeks never lock (the planning tick off) never completes", add: "nor does a pact with a week whose lock is refused `plan_incomplete` or `plan_mismatch` (`app/planning/tick.py`): that week stays `planning`, never turns terminal, and `weeks_open` keeps its pact active. Before this slice no pact completed at all, so this is a gap, not a regression; named follow-up beside `wp5-pause-freeze` (decision 7)."
  - Why: round-0 review F-m4, F-m5 (lines 40-41, 116)
  - Success: decision 3 names both cases
  - Validation: `grep -n "plan_mismatch" docs/DECISIONS.md` shows a line in the W12a section
- [ ] Step 2.5: In `docs/DECISIONS.md` W12a decision 7, add to the follow-ups "a terminal path for a week whose lock is refused (decision 3)", and add a new decision 8 **Known interactions** with two bullets: (a) RT1 of the W12a union review: `complete_ended` moves the pact to `completed` after its last week closes, so the final week's `week_closed` reminder is dropped by the trigger's pact-active guard; `wp7-triggers-nudges`, which lands after this slice, owns it and fixes it there; this slice writes no outbox row. (b) Analytics (W12b, `wp10-metrics-analytics`): the closed catalogue (`cotraining/app/analytics.py`) names no event for pact completion or the tick's per-candidate isolation, so this slice records none; the tick's transitions are the analytics slice's named follow-up (its decision 7), and a `pact_completed` product event would be a new catalogue name, named follow-up `analytics-tick-transitions`.
  - Why: task (RT1 "only as a known interaction"; analytics "otherwise a named follow-up"); research §Selected Approach
  - Success: W12a section has a decision 8 citing RT1 and the analytics catalogue
  - Validation: `grep -n "Known interactions" docs/DECISIONS.md`
- [ ] Step 2.6: F-m2 negative control, no committed change. Run it before Step 2.1 touches the file (the worktree copy of `services/api/cotraining/app/pact/commands.py` then equals the index): replace the `except Exception as exc:` body in `complete_ended` (around `:616-618`) with `raise`, run `uv run --directory services/api pytest tests/app/test_pact_commands.py -q -k complete_ended_skips_a_failing_pact`, confirm red, restore with `git -C C:/dev/af-wt/wp5-miss-rescue-weekclose-r1 checkout -- services/api/cotraining/app/pact/commands.py` (restores the staged slice version), rerun green, then apply Step 2.1. Record the red output and the restore check in the changes log.
  - Why: round-0 review F-m2 (line 38); research §Open Decisions (one-mutation check)
  - Success: the test fails under the mutation and passes after restore; after Step 2.1 the worktree diff of the file is Step 2.1's comment line only
  - Validation: the pytest command above, twice, and `git -C C:/dev/af-wt/wp5-miss-rescue-weekclose-r1 diff -- services/api/cotraining/app/pact/commands.py`

### [ ] Phase 3: Validation

<!-- parallelizable: false -->

- [ ] Step 3.1: Make `node_modules` usable for Turbopack: unlink the junction (`cmd //c rmdir node_modules` in the worktree, never `rm -rf`), then `npm ci --offline` in the worktree; if the cache lacks a package, copy the main checkout's tree instead (`robocopy C:\dev\cotraining\node_modules <worktree>\node_modules /E /NFL /NDL /NJH /NJS`). Never `git add` it.
  - Why: research §Verification run (web build fails through the junction)
  - Success: `node_modules` is a real directory; `git status --short` lists no `node_modules` path
  - Validation: `git -C C:/dev/af-wt/wp5-miss-rescue-weekclose-r1 status --short | grep -c node_modules` prints 0
- [ ] Step 3.2: Stage this round's edits with the slice (`git -C <worktree> add` the seven files of Phases 1-2 and the changes log), then run `node scripts/check.mjs` from the worktree root.
  - Commands: `node scripts/check.mjs`; on SQLSTATE XX000 on `ct_owner`, a lock error or a `ct_test_*` collision, wait until no `ct_test_*` database remains in `cotraining-postgres-1`, rerun, up to 8 times, and log each retry; on the `components/PactBand.test.tsx` timeout, rerun it alone once and rerun the check, and log it
  - Success: exit 0 with the slice staged
- [ ] Step 3.3: Confirm the slice's integration with W12b: `git -C <worktree> diff --cached --name-only` lists no path under `apps/`, `scripts/spikes/`, `infra/`; `grep -n "recorder\|Analytics" services/api/cotraining/app/checkin/tick.py services/api/cotraining/jobs/tick.py` prints nothing; `ls services/api/alembic/versions` has no 0011.
  - Success: all three hold; record the outputs in the changes log
- [ ] Step 3.4: Fix minor issues inline (ruff format, comment wording).
- [ ] Step 3.5: For anything beyond minor (a Major, a failing test the slice caused): stop, document in the changes log, hand back to Review.

## Success Criteria

### Automated (scriptable — Implement runs the command)

- The full check exits 0 with the slice staged — Command: `node scripts/check.mjs` — Traces to: task Verification
- No stale re-point text — Command: `grep -rn "re-point\|reserved by parallel" services/api/alembic/versions/0012_pact_completion_grants.py services/api/tests/db/test_pact_completion_migration.py` prints nothing — Traces to: task migration bullet
- 0012's parent and the head hold — Command: `grep -n "down_revision" services/api/alembic/versions/0012_pact_completion_grants.py` shows `"0010"`; `grep -n "HEAD_REVISION =" services/api/tests/db/support.py` shows `"0012"` — Traces to: task
- RT5's assertion holds — Command: `uv run --directory services/api pytest tests/app/test_checkin_tick.py -q` — Traces to: round-0 RT5
- F-m2's control is red under mutation — Command: `uv run --directory services/api pytest tests/app/test_pact_commands.py -q -k complete_ended_skips_a_failing_pact` (red mutated, green restored) — Traces to: round-0 F-m2
- Bounds hold — Command: `git -C C:/dev/af-wt/wp5-miss-rescue-weekclose-r1 diff --cached --name-only | grep -cE "^(apps|scripts/spikes|infra)/"` prints 0 — Traces to: task bounds

### Manual (requires human verification — Review surfaces, Implement does not fake-pass)

- DECISIONS W12a decision 8 states RT1 as a known interaction owned by `wp7-triggers-nudges` and the analytics choice as a named follow-up — How to verify: read the W12a section — Traces to: task
- The hosted apply of 0012 remains David's A10 step — How to verify: decision 4 still says the hosted step waits for David's migration step — Traces to: research §Open Decisions

## Testing

No behaviour changes, so no new characterisation is needed: the round-0 tests characterise the slice and passed twice on a961e6a (research §Verification run). This round strengthens one assertion (RT5: `failures` empty on a `weeks_open` refusal) and adds one negative control (F-m2: the per-pact isolation test fails when the `except` re-raises). The suites are the repo's whole `node scripts/check.mjs` chain: ruff, format, mypy, pytest including the DB twins against the local compose Postgres, the scan, contracts, mobile and web.

Why it was not caught: N/A - change, not a bug fix.

## Falsifiable Verification

- The slice integrates with main a961e6a. Fails when: `node scripts/check.mjs` exits non-zero on a step other than a logged concurrency retry or the logged PactBand flake.
- 0012 sits on 0010 and is the single head. Fails when: `down_revision` is not `"0010"`, `ls services/api/alembic/versions` shows a 0011, or the DB suite's head test reports more than one head.
- The isolation in `complete_ended` is tested. Fails when: the F-m2 mutation leaves `test_complete_ended_skips_a_failing_pact_and_counts_it` green.
- A `weeks_open` refusal is not a failure. Fails when: the RT5 assertion sees `failures != ()`.
- No analytics event is added. Fails when: `git diff a961e6a -- services/api/cotraining/app/analytics.py` is non-empty or the tick files mention a recorder.

## Bug Class and Guard

N/A - change: no defect class is fixed; the stale-text class is reduced by stating the landed order rather than adding a guard.

## Risks

- A concurrent run's DB tests collide with this one (XX000, locks, `ct_test_*`) — Mitigation: wait-and-rerun up to 8 times, logged (task note).
- The PactBand jest timeout under load — Mitigation: rerun alone once, then the check; logged as a flake (research §Verification run).
- `rm -rf` on the `node_modules` junction would delete the main checkout's tree — Mitigation: unlink with `cmd //c rmdir node_modules` only (Step 3.1).
- The F-m2 mutation left in place — Mitigation: Step 2.6's diff check shows only Step 2.1's comment.
- Editing DECISIONS lines W12b also merged shifts the seal's `rebased` alignment — Mitigation: edits stay inside the W12a section; the integrator reviews after this round anyway (round 1 is a re-review).

## Open Decisions (resolve before implementing)

- `node_modules` source for the JS half — Recommended: `npm ci --offline` from the cache, else a copy of the main checkout's tree (no network, no remote). Impact if deferred: the web build step stays red and exit 0 is unshown; the integrator then reruns the check from the main checkout after landing.
- Follow-up name for analytics of pact completion and tick transitions — Recommended: `analytics-tick-transitions`, owned with the analytics slice's own follow-up; it needs a consent source first. Impact if deferred: none for this slice.
- Assumption (unattended): RT5 and F-m2 are taken in, because each is one line or one mutation in files the slice already changes; RT12 (a log line for pacts held by `weeks_open`) is not, as it adds a code path. Impact if David disagrees: drop Steps 2.3 and 2.6.

## Out of Scope

- An analytics event for the tick or pact completion — Reason: the closed catalogue names none; a named follow-up (task, research §Alternatives A, B).
- Fixing RT1 (the final week's `week_closed` reminder) — Reason: `wp7-triggers-nudges` owns it and lands after this slice (task).
- A terminal path for a week whose lock is refused (F-m4/F-m5) and `wp5-pause-freeze` — Reason: product rules and new behaviour; recorded as follow-ups.
- RT12, a log line for pacts held by `weeks_open` — Reason: adds a code path.
- Renumbering 0012 or adding a 0011 — Reason: the task fixes 0012 on 0010 (research §Alternative C).
- Anything under `apps/`, `scripts/spikes/`, `infra/`; snap misses; notifications; the hosted 0012 apply — Reason: task bounds and A10 (David's step).
