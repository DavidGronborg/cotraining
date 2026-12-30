<!-- markdownlint-disable-file -->
<!-- skill: rpi-plan 1.1.0 | 9902e1db174e | workflow: wf-wave run wf-wave-wp7-triggers-nudges-r1 | agent: plan:wp7-triggers-nudges-r1 -->
# Implementation Plan: wp7-triggers-nudges-r1 (integration and rework round 1)

**Research:** `.rpi-tracking/research/2026-12-30/wp7-triggers-nudges-r1-research.md`
**Date:** 2026-12-30
**Task kind:** change - integrates round 0 of wp7-triggers-nudges onto main 5ce5a26 and fixes the W12a union review RT1
Recurrence verdict: DOWN - plans resting on a stale premise about pact status: the week_closed step reads pacts by recently closed week, not by status, and a fake plus a DB test pin the completed-pact path

Repo: cotraining worktree `C:/dev/af-wt/wp7-triggers-nudges-r1` (branch `run/wp7-triggers-nudges-r1`, base 5ce5a26). Rules: `<worktree>/CLAUDE.md` and `services/api/AGENTS.md`. Every path below is relative to the worktree. Unattended run: no question was asked; each assumption is logged under Open Decisions.

## Overview

Resolve the ten staged conflict files keep-both, re-point migration 0013 onto 0012, make the final week's `week_closed` reminder reach both members of a pact that wp5 has already completed, check the tick order and analytics against main, and record round 1 in DECISIONS.

## Objectives

### User Requirements

- Resolve every file staged with conflict markers, keeping both main's and the slice's intent; regenerate the contracts rather than hand-merge them. Source: task text ("grep for <<<<<<< before anything else"); repo CLAUDE.md `npm run generate -w @cotraining/contracts`.
- Re-point revision 0013 to `down_revision` 0012, set `HEAD_REVISION = "0013"`, keep grants consistent with 0012's; do not touch 0014 or 0015. Source: task (1).
- Fix RT1: the final week's `week_closed` reminder reaches both members once wp5 has completed the pact, with a test. Source: task (2); union review F-M1 "Recommended action".
- Check integration: tick ordering with wp5's completion step; emit an analytics event only where the catalogue already names it. Source: task (3).
- Update the slice's DECISIONS section and record round 1; fix any Major the review finds. Source: task (3).
- Bounds: push sender stays the stub; no camera, media, push or realtime I/O; synthetic only; no secrets; no deploy, az, gh, eas or git remote; no edits under `apps/`, `scripts/spikes/`, `infra/`; no new dependency. Source: task "Bounds (D6)".
- Verification: `node scripts/check.mjs` exits 0 with the slice staged. Source: task.

### Derived Objectives

- `tests/db/test_nudge_migration.py` proves 0013 alone: it downgrades to 0012, not 0010. Derived from: research §Implementation impact.
- The new store read is bounded in time, so the scan never grows with every completed pact. Derived from: research §Alternatives B.
- The beat order is check-in, completion, reminders, retention, erasure, drain, pinned by one test that runs both steps. Derived from: research §Evidence "Tick order".
- No analytics event is added: the closed `AnalyticsEvent` catalogue (`app/analytics.py:36-43`) names no reminder, nudge, call-out or week_closed. Derived from: research §Evidence "Analytics".

## Root Cause and Fix

N/A - change: the RT1 defect arises from integrating two slices, and the fix is specified as a change under Implementation Checklist Phase 3.

## Context

### Files this plan touches

- `packages/contracts/openapi.json` — modify (regenerated)
- `packages/contracts/src/schema.d.ts` — modify (regenerated)
- `services/api/AGENTS.md` — modify (conflict resolution, round-1 text)
- `services/api/cotraining/adapters/db/grants.py` — modify (conflict resolution, docstring only)
- `services/api/cotraining/composition.py` — modify (conflict resolution)
- `services/api/cotraining/jobs/tick.py` — modify (conflict resolution, order)
- `services/api/cotraining/settings.py` — modify (conflict resolution)
- `services/api/tests/db/support.py` — modify (conflict resolution, `HEAD_REVISION`)
- `services/api/tests/test_settings.py` — modify (conflict resolution, key count)
- `services/api/tests/test_tick.py` — modify (conflict resolution, order test)
- `services/api/alembic/versions/0013_partner_nudges.py` — modify (`down_revision`, docstring)
- `services/api/tests/db/test_nudge_migration.py` — modify (downgrade target 0012)
- `services/api/cotraining/app/ports.py` — modify (new `PlanningStore` read)
- `services/api/cotraining/adapters/db/planning.py` — modify (new SQL read)
- `services/api/tests/fakes.py` — modify (fake of the new read)
- `services/api/cotraining/app/notify/tick.py` — modify (RT1 scan and guard)
- `services/api/tests/app/test_notify_tick.py` — modify (RT1 tests)
- `services/api/tests/db/test_planning_store.py` — modify (DB test of the new read)
- `docs/DECISIONS.md` — modify (round-1 entry, wp7 section header and decision 4 count)
- `services/api/alembic/versions/0012_pact_completion_grants.py` — read-only reference
- `services/api/tests/db/test_grants.py` — read-only reference (must pass unchanged)
- `services/api/tests/db/test_pact_completion_migration.py` — read-only reference (`BEFORE = "0010"` still valid through 0013's empty-table downgrade)
- `services/api/cotraining/app/pact/commands.py` — read-only reference (`complete_ended`, `_weeks_closed`)
- `services/api/cotraining/app/analytics.py` — read-only reference (closed catalogue)
- `services/api/cotraining/app/checkin/commands.py` — read-only reference (main's `_record` calls kept)
- `services/api/cotraining/domain/notify.py` — read-only reference (`week_closed_window`)
- `services/api/tests/app/notify_support.py` — read-only reference (fixtures; extend only if a helper is missing, then list it in the changes log)
- `C:/dev/AgentFabrikken/AgentFabrikken/delivery/cotraining/decisions/2026-12-30-1.md` — read-only reference (cotraining-D10, cited in DECISIONS; not edited, it is outside this slice's repository)

### Standards to follow

- `CLAUDE.md` (repo root) — commands, D6 bounds, synthetic data, AC-X12 stop list.
- `services/api/AGENTS.md` — migrations are frozen history with literal role names; `grants.py` and `tests/db/test_grants.py` hold the head matrix; one `run_command` per reminder; a new store read gets a fake and a DB twin.
- `tools.scan` (AC-X4) — no wall-clock read in `app/`: the bound is computed from `self._clock.now()`.
- Generated contracts are regenerated, never hand-merged (CLAUDE.md; union review RT6).

### External dependencies

- None new. Toolchain only: `uv` (Python 3.12), Node 22.13+ with npm, the compose Postgres for DB tests.

## Adjacent Code

- `services/api/cotraining/app/notify/tick.py` `plan_not_set` (around :361-368) — also scans `store.active_pacts()`; it is right to: a plan reminder is for a coming week of a running pact. Does not change.
- `services/api/cotraining/adapters/db/planning.py:42-44` `_ACTIVE` and `PlanningStore.active_pacts` — read by `PlanningTick`, `CheckInTick` and `plan_not_set`; unchanged, the new read sits beside it.
- `services/api/cotraining/adapters/db/planning.py:45-49` `_MEMBERS` — filters `left_at IS NULL` only, so members of a completed pact still resolve; unchanged.
- `services/api/cotraining/app/pact/commands.py:605-620` `complete_ended` — wp5's landed step; unchanged (research Alternative A rejected).
- `services/api/cotraining/domain/notify.py:247-255` `week_closed_window` — the window still decides; unchanged.
- `services/api/cotraining/app/notify/tick.py` session steps (`slot_starting` to `rescue_expiring`) — they key off sessions of open weeks, which a completed pact no longer has; unchanged.

## Simplest Version Considered

The smallest fix swaps `active_pacts()` for a status filter of `active` or `completed` and relaxes the guard. That scans every completed pact forever (research Alternative B). This plan adds one bound, pacts with a week closed since `now - week_closed_late_hours - 2 days`, so the read stays proportional to recent closes; the window function still decides each reminder. Everything else (conflicts, 0013 re-point, DECISIONS) is mechanical.

## Implementation Checklist

### [ ] Phase 1: Resolve the conflicts (Python, docs, tests)

<!-- parallelizable: false -->

- [ ] Step 1.1: Run `git grep -n "^<<<<<<< \|^=======$\|^>>>>>>> " -- .` and confirm exactly the ten files the task lists carry markers (docs/DECISIONS.md already resolved).
  - Why: task "grep for <<<<<<< before anything else".
  - Success: the list equals the ten files; anything else is reported in the changes log before editing.
  - Validation: the same `git grep` command.
- [ ] Step 1.2: `services/api/cotraining/jobs/tick.py` — keep both everywhere: docstring keeps wp5's completion paragraph then wp7's reminder paragraph, and one merged closing paragraph "Each beat runs auto-plan, lock, the check-in steps, completion, the reminders, retention, erasure and drain (each when present) ..."; `beat_loop` and `run_tick` take `pacts: PactService | None = None` then `notify: NotifyTick | None = None`; loop body runs `_complete` then `_notify`; `steps = (drainer, planner, checkin, pacts, notify, retention, erasure)`; the `beat_loop` call passes both; `main` passes `pacts=build_pact_tick(DEFAULTS)` and `notify=build_notify_tick(DEFAULTS)`. Keep both imports.
  - Why: research §Evidence jobs/tick.py; §Open Decisions order (completion before reminders).
  - Success: no markers; both helpers called in that order.
  - Validation: `uv run --directory services/api mypy`.
- [ ] Step 1.3: `services/api/cotraining/composition.py` — imports keep `MetricsService` and add `NudgeService`, `NotifyTick`; rebuild the zipped region as two whole functions: `build_pact_tick` exactly as main has it (with `live_sessions=PlanningLiveSessions(...)`) followed by `build_notify_tick` (its round-0 docstring, `NotifyTick(uow_factory=..., clock=..., ids=..., settings=...)`, no `live_sessions`).
  - Why: research §Evidence composition.py.
  - Success: both builders exist; `tests/test_tick.py` builder tests for both pass.
  - Validation: `uv run --directory services/api pytest tests/test_tick.py`.
- [ ] Step 1.4: `services/api/cotraining/settings.py` — keep main's two metrics keys then the slice's `notify_schedule` block, each with its own comment line.
  - Why: research §Evidence settings.py.
  - Success: no markers; settings import.
  - Validation: `uv run --directory services/api pytest tests/test_settings.py`.
- [ ] Step 1.5: `services/api/tests/test_settings.py` — `EXPECTED` keeps both groups; the count becomes `assert len(names) == 103` with the comment "+ 10 erasure keys + 2 metrics keys (W12b) + 1 notify schedule key (W12a)".
  - Why: research §Evidence (102 plus 1).
  - Success: test passes.
  - Validation: `uv run --directory services/api pytest tests/test_settings.py`.
- [ ] Step 1.6: `services/api/tests/test_tick.py` — fake `run_tick` takes `pacts` then `notify`; `seen.append((drainer, planner, checkin, pacts, notify, retention, erasure))`; the assertion becomes a 7-tuple of `None`. Read every later assertion in the file that indexes `seen` or the call tuple and match the new position.
  - Why: research §Evidence tests/test_tick.py:98-110.
  - Success: `test_main_wires_no_drainer_and_no_planner_without_a_database` passes.
  - Validation: `uv run --directory services/api pytest tests/test_tick.py`.
- [ ] Step 1.7: `services/api/cotraining/adapters/db/grants.py` — docstring keeps the 0012 sentence then the 0013 sentence; confirm with `git diff 5ce5a26 -- services/api/cotraining/adapters/db/grants.py` that main's 0012 matrix rows (ct_jobs on `pacts` and `pact_members`, around :231 and :291) and the slice's `partner_nudges` entry (around :560) are both present and untouched.
  - Why: task (1) "grants must stay consistent with 0012's"; research §Evidence grants.py.
  - Success: no markers; `tests/db/test_grants.py` passes unchanged.
  - Validation: `uv run --directory services/api pytest tests/db/test_grants.py`.
- [ ] Step 1.8: `services/api/AGENTS.md` — merge each of the three hunks into one paragraph carrying both: (5-9) wp5's "then pact completion (W12a)" and wp7's notify modules, nudge routes and reminder step, as "check-in steps (...), then pact completion and the reminder step (W12a)"; (26-34) the `cotraining.app` bullet keeps main's `Analytics`, `ConsentSource` ports and analytics sentence plus the slice's `cotraining.app.notify` sentence; the jobs bullet names `build_pact_tick()` and `build_notify_tick()` and the order "the five check-in steps, pact completion (...revision 0012's grants...), the eight reminder steps, retention, erasure, then drain"; (111-118) keep main's Pact commands bullet verbatim (its `complete_ended` text supersedes the slice's stale "the tick job does not call them yet"), the slice's Outbox bullet, and the slice's Triggers bullet with "after the check-in steps and pact completion, before retention and the drain" and a clause that `week_closed` also reaches a pact completed after its last week closed (round 1).
  - Why: research §Evidence AGENTS.md; docs ship with code.
  - Success: no markers; each bullet appears once.
  - Validation: `git grep -c "^<<<<<<< " -- services/api/AGENTS.md` prints nothing.
- [ ] Step 1.9: Confirm `services/api/cotraining/app/checkin/commands.py` (merged without markers) keeps every `_record` call main has: `git diff 5ce5a26 -- services/api/cotraining/app/checkin/commands.py` shows only the slice's `session_started` enqueue lines added, no `_record` line removed.
  - Why: research §Evidence Analytics (main's recorder calls stay).
  - Success: no removed `_record` line.
  - Validation: the `git diff` command above.

### [ ] Phase 2: Migration 0013 on 0012

<!-- parallelizable: false -->

- [ ] Step 2.1: `services/api/alembic/versions/0013_partner_nudges.py` — `Revises: 0012`, `down_revision = "0012"`; docstring: "Nothing of revisions 0001 to 0012 is touched. Revisions 0014 to 0016 are reserved by the parallel W12a slices; the landing order re-points ``down_revision``." No change to the upgrade or downgrade bodies.
  - Why: task (1); research §Evidence 0012:28-29.
  - Success: the chain is 0010 to 0012 to 0013 with one head.
  - Validation: `git grep -n "^down_revision" -- services/api/alembic/versions/` shows 0012 on `0010`, 0013 on `0012`; the migration tests in Step 2.3 upgrade to head.
- [ ] Step 2.2: `services/api/tests/db/support.py` — resolve to `HEAD_REVISION = "0013"`.
  - Why: task (1).
  - Success: no markers.
  - Validation: `uv run --directory services/api pytest tests/db/test_migration.py`.
- [ ] Step 2.3: `services/api/tests/db/test_nudge_migration.py:116-130` — downgrade target `"0010"` becomes `"0012"` in both tests, the version assertion `"0012"`, and the second test renamed `test_the_downgrade_to_0012_and_back_on_an_empty_table`; add one assertion there that 0012's ct_jobs grant survives the downgrade (`has_table_privilege('ct_jobs', 'pacts', 'UPDATE')` is true at 0012).
  - Why: research §Implementation impact (prove 0013 alone, 0012 kept).
  - Success: both tests pass.
  - Validation: `uv run --directory services/api pytest tests/db/test_nudge_migration.py tests/db/test_pact_completion_migration.py tests/db/test_grants.py`.

### [ ] Phase 3: RT1, the final week's week_closed

<!-- parallelizable: false -->

- [ ] Step 3.1: `services/api/cotraining/app/ports.py` (after `active_pacts`, :678) — add `async def pacts_with_week_closed_since(self, since: datetime) -> Sequence[PlanningPact]`, docstring: "Every ``active`` or ``completed`` pact with a week closed at or after ``since``, oldest id first: the ``week_closed`` step's candidates (W12a round 1, RT1)."
  - Why: research §Selected Approach; union review F-M1.
  - Success: mypy passes once both implementations exist.
  - Validation: `uv run --directory services/api mypy`.
- [ ] Step 3.2: `services/api/cotraining/adapters/db/planning.py` (beside `_ACTIVE`, :42) — add `_RECENTLY_CLOSED = text(f"SELECT {_PACT_COLUMNS} FROM pacts p WHERE p.status IN ('active', 'completed') AND EXISTS (SELECT 1 FROM pact_weeks w WHERE w.pact_id = p.id AND w.closed_at >= :since) ORDER BY p.id")` with `bindparam("since", type_=_TS)` (qualify the column list with `p.` if needed) and the method beside `active_pacts` (:376), built with `_planning_pact`. No migration: ct_jobs already reads `pacts` and `pact_weeks`.
  - Why: research §Selected Approach (no new grant, 0012).
  - Success: the DB test in Step 3.5 passes as `ct_jobs`.
  - Validation: `uv run --directory services/api pytest tests/db/test_planning_store.py`.
- [ ] Step 3.3: `services/api/tests/fakes.py` (beside `active_pacts`, :396) — the in-memory twin: pacts with status in `{"active", "completed"}` having any `self.tables.weeks` row with that `pact_id` and `closed_at is not None and closed_at >= since`, sorted by id.
  - Why: AGENTS.md (a store read has a fake).
  - Success: Step 3.6 tests run on it.
  - Validation: `uv run --directory services/api pytest tests/app/test_notify_tick.py`.
- [ ] Step 3.4: `services/api/cotraining/app/notify/tick.py` — `week_closed` computes `since = now - timedelta(hours=self._settings.notify_schedule.week_closed_late_hours) - _CLOSE_MARGIN` with module constant `_CLOSE_MARGIN = timedelta(days=2)` (commented: covers the Monday-morning wait after an early close and a DST shift; the window still decides) and loops `await store.pacts_with_week_closed_since(since)` instead of `active_pacts()`; `remind_week_closed` replaces the active-only guard with `if pact.status not in _WEEK_CLOSED_STATUSES: raise PlanningConflict(PlanningCode.PACT_NOT_ACTIVE.value)` where `_WEEK_CLOSED_STATUSES = frozenset({PactStatus.ACTIVE.value, PactStatus.COMPLETED.value})`. Update the module header's `week_closed` line: "(both): a closed week, on the Monday morning after it, also the final week of a pact completed since".
  - Why: task (2); union review F-M1 "in the scan ... and in remind_week_closed's status guard".
  - Success: Step 3.6 tests pass; no other step's behaviour changes.
  - Validation: `uv run --directory services/api pytest tests/app/test_notify_tick.py tests/app/test_notify_policy_table.py`.
- [ ] Step 3.5: `services/api/tests/db/test_planning_store.py` (after `test_active_pacts_lists_only_active_ones`, :173) — add `test_pacts_with_week_closed_since_lists_active_and_completed_recent_closes`, as `ct_jobs` on synthetic rows: lists an active pact and a completed pact each with a week closed after `since`; omits a completed pact whose only close is before `since`, an `ended` pact with a recent close, and an active pact with no closed week.
  - Why: AGENTS.md (DB twin); research §Implementation impact.
  - Success: passes against compose Postgres.
  - Validation: `uv run --directory services/api pytest tests/db/test_planning_store.py`.
- [ ] Step 3.6: `services/api/tests/app/test_notify_tick.py` (after :421) — add `test_the_final_week_closed_reaches_both_after_the_pact_completed`: the pair's last week closed at `ends_at` (`closed_at=end`, `status="failed"` or `"succeeded"` as the existing test sets), the pact's status set to `completed` in the fake pact table; one second before Monday `week_closed_minute` the step returns 0; at it, 2, recipients `ready.a` and `ready.b`; a second beat returns 0; at `morning + week_closed_late_hours` it returns 0. Add `test_an_ended_pact_gets_no_week_closed` (status `ended`, same closed week, at the morning: 0, and `remind_week_closed` returns False). Add `test_week_closed_ignores_a_close_older_than_the_bound` (active pact, close three days before now: the scan lists nothing).
  - Why: task (2) "with a test"; union review F-M1.
  - Success: the three tests pass; the first fails on round 0's code (negative control in Phase 5).
  - Validation: `uv run --directory services/api pytest tests/app/test_notify_tick.py`.

### [ ] Phase 4: Integration, contracts, docs

<!-- parallelizable: false -->

- [ ] Step 4.1: `services/api/tests/test_tick.py` (after :893) — add `test_each_beat_runs_completion_before_the_reminders`: `beat_loop` with `_CheckIn`, `_Pacts`, `_Notify`, `_OrderedRetention`, one beat; `calls == [*_CheckIn.STEPS, "complete", *_Notify.STEPS, "retention"]`.
  - Why: task (3) tick ordering; research §Open Decisions order.
  - Success: test passes; it fails if `_notify` runs before `_complete`.
  - Validation: `uv run --directory services/api pytest tests/test_tick.py`.
- [ ] Step 4.2: Contracts — delete the conflicted copies' marker hunks by regenerating: `npm run generate -w @cotraining/contracts` after Phases 1-3, then `npm run check -w @cotraining/contracts`.
  - Why: task "regenerate from the code"; CLAUDE.md; union review RT6.
  - Success: no markers in either file; the stale-client check passes; both main's metrics routes and the slice's nudge and call-out routes appear in `openapi.json`.
  - Validation: `npm run check -w @cotraining/contracts` and `git grep -n "nudges\|call-out\|metrics" -- packages/contracts/openapi.json`.
- [ ] Step 4.3: Analytics check — no code change: `git grep -n "AnalyticsEvent\|_record" -- services/api/cotraining/app/notify` prints nothing; record the finding (catalogue `app/analytics.py:36-43` names no reminder, nudge, call-out or week_closed) in DECISIONS.
  - Why: task (3) "emit an analytics event only where the analytics catalogue already names it".
  - Success: the grep prints nothing.
  - Validation: the `git grep` above.
- [ ] Step 4.4: `docs/DECISIONS.md`, slice section "W12a decisions (slice wp7-triggers-nudges, 2026-12-30)" (around :982) — header sentence: "Migration 0013 (`down_revision` 0012 since round 1; 0014 to 0016 are the parallel slices', and the landing order re-points it)"; decision 4: count "(103 with W12b's two metrics keys)"; decision 6: order "after the check-in steps and pact completion"; add item 17 **Integration and rework round 1 (2026-12-30)**: resolved keep-both onto main 5ce5a26; 0013 re-pointed to 0012, `HEAD_REVISION` 0013, 0014 and 0015 untouched; RT1 fixed by `PlanningStore.pacts_with_week_closed_since` (active or completed, bound `week_closed_late_hours` + 2 days) and the widened guard, research Alternatives A to C rejected; beat order check-in, completion, reminders, retention, erasure, drain; no analytics event, the catalogue names none; contracts regenerated; `pact_completed` message a named follow-up; cotraining-D10 (`delivery/cotraining/decisions/2026-12-30-1.md` in the platform repo) still bounds the slice. In the wp5 section's line around :979, append only a back reference "(fixed in wp7-triggers-nudges round 1, item 17)", never rewriting wp5's text.
  - Why: task (3) "Update the slice's DECISIONS section and record round 1"; research §Implementation impact DECISIONS.
  - Success: item 17 present; no other section's wording changed.
  - Validation: `git diff --cached 5ce5a26 -- docs/DECISIONS.md` (manual read).

### [ ] Phase 5: Validation

<!-- parallelizable: false -->

- [ ] Step 5.1: Negative control for RT1: edit the one scan line in `week_closed` back to `store.active_pacts()`, run `uv run --directory services/api pytest tests/app/test_notify_tick.py -k final_week`, confirm it fails, edit the line back, rerun and confirm it passes (no stash, no checkout: the file is staged); record both outputs in the changes log.
- [ ] Step 5.2: `git grep -n "^<<<<<<< \|^>>>>>>> " -- .` prints nothing; stage every resolved file (`git add`, no commit).
- [ ] Step 5.3: Run project-wide validation
  - Commands: `uv run --directory services/api ruff check`, `uv run --directory services/api ruff format --check`, `uv run --directory services/api mypy`, `uv run --directory services/api pytest`, `uv run --directory services/api python -m tools.scan`, then `node scripts/check.mjs`. On SQLSTATE XX000 on `ct_owner`, a lock error or a `ct_test_*` collision: wait until `docker exec cotraining-postgres-1 psql -U postgres -Atc "select datname from pg_database where datname like 'ct_test_%'"` prints nothing, rerun, up to 8 times, and log each retry.
- [ ] Step 5.4: Fix minor issues inline (lint, formatting, obvious type errors).
- [ ] Step 5.5: For anything beyond minor: stop, document in the changes log, hand back to Review.

## Success Criteria

### Automated (scriptable — Implement runs the command)

- No conflict markers remain — Command: `git grep -n "^<<<<<<< " -- .` prints nothing — Traces to: task.
- One linear head 0013 on 0012 — Command: `git grep -n "^down_revision" -- services/api/alembic/versions/` — Traces to: task (1).
- Migration and grants tests pass — Command: `uv run --directory services/api pytest tests/db/test_nudge_migration.py tests/db/test_grants.py tests/db/test_pact_completion_migration.py` — Traces to: task (1).
- RT1 tests pass and fail on round 0's scan — Command: `uv run --directory services/api pytest tests/app/test_notify_tick.py tests/db/test_planning_store.py` — Traces to: task (2), F-M1.
- Beat order pinned — Command: `uv run --directory services/api pytest tests/test_tick.py` — Traces to: task (3).
- Contracts current — Command: `npm run check -w @cotraining/contracts` — Traces to: CLAUDE.md, RT6.
- The whole check exits 0 with the slice staged — Command: `node scripts/check.mjs` — Traces to: task Verification.

### Manual (requires human verification — Review surfaces, Implement does not fake-pass)

- Each AGENTS.md and DECISIONS paragraph keeps both slices' facts once and states the new order — How to verify: read `git diff 5ce5a26 -- services/api/AGENTS.md docs/DECISIONS.md` — Traces to: task "keeping both main's and the slice's intent".
- No sender, device token or provider call was added — How to verify: `git diff 5ce5a26 --stat` lists no file under `apps/`, `infra/`, `scripts/spikes/`, and no lockfile change — Traces to: task Bounds.

## Testing

Characterisation first: round 0's existing `test_week_closed_goes_to_both_on_the_monday_morning` and `test_an_open_week_gets_no_week_closed` must pass unchanged after the scan swap (they cover the active path). New: the completed-pact, ended-pact and bound tests (fake), the store read's DB twin as `ct_jobs`, the combined beat-order test and the 0012 downgrade test. Negative control: Step 5.1 shows the final-week test fails with the old scan. Suites: the full `pytest` through `node scripts/check.mjs`.

Why it was not caught: N/A - change; the defect needed both slices together, which the union review found.

## Falsifiable Verification

- The final week of a completed pact gets one `week_closed` per member inside its window. Fails when: `test_the_final_week_closed_reaches_both_after_the_pact_completed` reports 0 at Monday 07:00 or recipients other than `ready.a` and `ready.b`.
- An ended pact still gets none. Fails when: `test_an_ended_pact_gets_no_week_closed` sees a count above 0 or `remind_week_closed` returning True.
- The scan is bounded. Fails when: `test_pacts_with_week_closed_since_lists_active_and_completed_recent_closes` lists the pact whose only close lies before `since`.
- 0013 sits alone on 0012. Fails when: the `down_revision` grep shows 0013 on anything but `0012`, or the downgrade test reads a version other than `0012`.
- Completion runs before the reminders. Fails when: `test_each_beat_runs_completion_before_the_reminders` sees a reminder step before `complete`.
- The contracts match the code. Fails when: `npm run check -w @cotraining/contracts` reports a stale client.

## Bug Class and Guard

N/A - change: an integration rework, not a bug class with a recurrence count; the RT1 tests are the guard for this path.

## Risks

- A concurrent DB-test run collides on the shared compose Postgres — Mitigation: the wait-and-retry rule in Step 5.3, each retry logged.
- The AGENTS.md merge drops a fact from one side — Mitigation: Step 1.8 names each fact to keep; manual criterion above.
- A test elsewhere hard-codes the 7-tuple position or the settings count — Mitigation: Steps 1.5-1.6 read every later assertion; full pytest in Phase 5.
- Regeneration needs the Python side clean first — Mitigation: Step 4.2 runs after Phases 1-3.
- The parallel rounds 0014 and 0015 also target 0012 — Mitigation: their numbers are not touched; the later lander re-points (task).

## Open Decisions (resolve before implementing)

- Bound of the new read — Recommended: `week_closed_late_hours` + 2 days (research). Taken unattended. Impact if deferred: none; the window still decides.
- Beat order — Recommended: completion before reminders (research); either is correct after the fix. Taken unattended.
- A `pact_completed` message — Recommended: not this round; a named follow-up (research Alternative C). Impact if deferred: a pact's end sends only `week_closed`.
- "record delivery/cotraining/decisions/2026-12-30-1.md" — Assumed to mean cite cotraining-D10 in this slice's DECISIONS round-1 entry: the record exists in the platform repo and is outside this worktree. Impact if wrong: the CTO agent writes a new platform record by hand.

## Out of Scope

- Revisions 0014 and 0015 — Reason: task; the later lander re-points.
- Delaying wp5's completion (Alternative A) — Reason: delays `pact_completed` and XP; edits a landed slice.
- New analytics names for push events — Reason: the catalogue is closed and a name is a reviewed change; counsel's consent answer pending.
- Any push sender, device token, provider, camera, media or realtime I/O — Reason: D6, D10.
- `apps/`, `scripts/spikes/`, `infra/`, any dependency — Reason: task bounds.
- A terminal path for a week whose lock is refused — Reason: wp5 follow-up.
