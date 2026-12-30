<!-- markdownlint-disable-file -->
<!-- skill: rpi-plan 1.1.0 | 9902e1db174e | workflow: wf-wave run wf-wave-wp6-projections-replay-ledger | agent: plan:wp5-miss-rescue-weekclose -->
# Implementation Plan: wp5-miss-rescue-weekclose (E5-4 to E5-6, AC-5.5 to AC-5.8)

**Research:** `.rpi-tracking/research/2026-12-30/wp5-miss-rescue-weekclose-research.md`
**Date:** 2026-12-30
**Task kind:** change - adds to and hardens the landed manual loop (wp5-manual-checkin-api, wp5-rescue-api, the tick); STAGE-INPUT `taskKind` is `change`
Recurrence verdict: DOWN - the class "a tick step stalls, or a lifecycle command never runs, because nothing in the beat isolates or calls it" goes down by per-candidate isolation with failure counts in the log, a wired completion step guarded by the week close, and a fake plus a database test for each

All paths are relative to the worktree `C:/dev/af-wt/wp5-miss-rescue-weekclose` (repository cotraining, branch `run/wp5-miss-rescue-weekclose`, base `ea24027`). Its `CLAUDE.md` governs: the verification command is `node scripts/check.mjs` (= `--fast`). The `Agent` tool was not available to this planner, so no subagent validation ran; the FACTS walk was done in this context. Start gates (research `### Start Gates`): already shipped NO, task kind change, premise CONFIRMED; none blocks.

## Overview

Close the two gaps the research found in "week close run by the tick" on the manual loop: isolate each tick candidate's unexpected failure so one bad row cannot stop a check-in step, and wire pact completion into the tick after week close, so a pact completes only after its last week has closed, with revision 0012 granting `ct_jobs` the pact columns that needs.

## Objectives

### User Requirements

- "first establish which of E5-4 to E5-6 / AC-5.5 to AC-5.8 the manual loop ... already delivers, and list it" — Source: task; answered by research §Evidence matrix, carried into the slice's DECISIONS section (Step 4.1)
- "build only what is missing on the manual loop: automatic miss detection of a planned session that was never checked in, the rescue window rules and week close run by the tick, with their events and projections" — Source: task; miss detection and rescue window rules are delivered (research matrix, AC-5.5, AC-5.6); the missing parts are the two week-close-by-the-tick gaps (research §Selected Approach)
- "Snap-related misses (missed snap windows) need media: named follow-up" — Source: task; Out of Scope
- "Notifications about a miss go to the outbox port only if the outbox already has a trigger for it; otherwise named follow-up (wp7-triggers-nudges runs in parallel)" — Source: task; `session_missed` is already enqueued (research matrix row AC-5.5 partner notified); `week_closed` and `rescue_expiring` have catalogue entries but no enqueue and belong to wp7-triggers-nudges: Out of Scope, named follow-up
- "Add the slice's own DECISIONS section" — Source: task; Step 4.1
- "if a migration is needed, it is revision 0012 with down_revision 0010 ... tests/db/support.py HEAD_REVISION becomes 0012 ... Head assertions in tests use HEAD_REVISION, never a literal" — Source: task; Phase 3
- "The plan must list every file it writes, tests and tests/db included. No new dependency" — Source: task; `### Files this plan touches`; no dependency is added
- Bounds D6: no camera, media, push or realtime I/O; synthetic only; no secrets; no deploy, az, gh or eas call; no git remote; no edit to `apps/`, `scripts/spikes/`, `infra/` — Source: task
- "node scripts/check.mjs exits 0 with the slice staged" — Source: task; Phase 5

### Derived Objectives

- `CheckInTick._attempt` isolates any exception per candidate, counts it by exception class only, and the step goes on to the next candidate — Derived from: research §Selected Approach (1), `cotraining/app/checkin/tick.py:114-121`, pattern `cotraining/app/erasure/tick.py:92`, DECISIONS F-M1
- A pact completes only when it is `active`, at or past `ends_at`, and every `pact_weeks` row of the pact is terminal (`succeeded` or `failed`), checked under the pact's row lock in the completion command — Derived from: research §Selected Approach (2), Alternative C rejected (`tick.py:381-382`, `app/pact/commands.py:339-345`)
- The tick runs the completion after the five check-in steps in each beat — Derived from: research §Implementation impact, `jobs/tick.py:78-96`
- `ct_jobs` gets exactly the `pacts` and `pact_members` column privileges the completion command and the `pact_completed` projection use, nothing more, in revision 0012, and the declared matrix `cotraining/adapters/db/grants.py` matches — Derived from: research §Implementation impact; `adapters/db/pacts.py:24-28,57-59,80-83,102-106`; `app/stats/projector.py:88-90`; `tests/db/test_grants.py:128`
- The paused-pact streak gap (AC-2.4) and the rescue-window anchor are recorded in DECISIONS, not built — Derived from: research §Open Decisions for the User

## Root Cause and Fix

N/A - task kind is `change`: the slice adds a missing tick step and hardens an existing one; there is no reported defect with a root cause.

## Context

### Files this plan touches

Modified or added (the implementer writes these and nothing else):

- `services/api/cotraining/app/checkin/tick.py` — modify: `_attempt` isolates any exception per candidate and records its class; `take_failures()`; module docstring
- `services/api/cotraining/app/pact/model.py` — modify: `PactHandlerCode.WEEKS_OPEN`; new frozen dataclass `DueReport`
- `services/api/cotraining/app/pact/commands.py` — modify: `_due` takes an optional in-transaction guard; `complete_ended()` (guarded, isolated, returns `DueReport`); `complete_due()` returns `complete_ended().done`; section comment
- `services/api/cotraining/composition.py` — modify: new `build_pact_tick(settings)` returning a `PactService` as `ct_jobs` or `None` without a database
- `services/api/cotraining/jobs/tick.py` — modify: `_complete` step, `pacts` parameter of `beat_loop` and `run_tick`, `main` wiring, `_check_in` failure suffix, module docstring
- `services/api/cotraining/adapters/db/grants.py` — modify: `ct_jobs` entries for `pacts` (SELECT and UPDATE columns) and `pact_members` (SELECT columns), module docstring sentence for revision 0012
- `services/api/alembic/versions/0012_pact_completion_grants.py` — add: `revision = "0012"`, `down_revision = "0010"`, grants as literals, downgrade revokes exactly them
- `services/api/tests/db/support.py` — modify: `HEAD_REVISION = "0012"`
- `services/api/tests/app/test_checkin_tick.py` — modify: isolation test; completion-after-last-week tests (fakes)
- `services/api/tests/app/test_rescue_tick.py` — modify: completion waits while the last week's rescue window is open
- `services/api/tests/app/test_pact_commands.py` — modify: `complete_due` refuses while a week is open; `complete_ended` isolates a failing pact
- `services/api/tests/test_tick.py` — modify: the beat runs completion after check-in; failure logging by class; `build_pact_tick` None without a database and a `PactService` with one; `main` wiring test
- `services/api/tests/db/test_checkin_events.py` — modify: completion as `ct_jobs` writes one `pact_completed` event and one `game_facts` row; refused while a week is locked
- `services/api/tests/db/test_pact_completion_migration.py` — add: head equals `HEAD_REVISION`; downgrade to `0010` revokes the 0012 privileges and upgrade restores them
- `docs/DECISIONS.md` — modify: new section "W12a decisions (slice wp5-miss-rescue-weekclose, 2026-12-30)"; W4 handoff note pointer
- `services/api/AGENTS.md` — modify: line 5 and line 24 tick step lists, line 93 "the tick job does not call them yet", line 96 "Check-in" tick steps

Read-only references:

- `services/api/cotraining/app/erasure/tick.py:92` — isolation pattern to mirror
- `services/api/cotraining/adapters/db/pacts.py:24-28,57-59,80-83,102-106` — the columns `lock_pact`, `get_pact`, `update_pact`, `members`, `due_pacts` read and write
- `services/api/cotraining/app/stats/projector.py:88-90`, `app/stats/mapper.py:66,140-144` — the `pact_completed` projection reads `pacts.length_weeks` through `uow.pacts.get_pact`
- `services/api/alembic/versions/0005_planning.py:127-155`, `0006_checkin.py:114-132` — existing `ct_jobs` grants, revision shape
- `services/api/alembic/versions/0010_erasure_export_retention.py:64-65` — the current head
- `services/api/tests/fakes.py:1104-1140` (FakeUnitOfWork creates an empty planning store when none is given), `:594` (`pact_weeks`)
- `services/api/tests/app/checkin_support.py`, `planning_support.py`, `pact_support.py`, `stats_support.py` — worlds and helpers
- `services/api/tests/db/test_planning_events.py:67-92`, `tests/db/test_checkin_events.py:47-116` — the rig and its `jobs` engine
- `services/api/tests/test_alembic_revisions.py` — revisions import nothing from `cotraining`
- `delivery/cotraining/SPEC.md:138,180-183` and `define/BACKLOG.md:86-91` in the platform repo — AC-2.4, AC-5.5 to AC-5.8, E5-4 to E5-6

### Standards to follow

- `CLAUDE.md`, `AGENTS.md` (root), `services/api/AGENTS.md` — commands, AC-X12 stop list, synthetic data, fakes first then a database twin for each command or step
- `docs/DECISIONS.md` convention — "W<n> decisions (slice <slug>, <date>)", taken unattended on the research's recommendation (`docs/DECISIONS.md:482-483,557-558`)
- Revisions are frozen history: grants written as literals, no `cotraining` import (`tests/test_alembic_revisions.py`, W2 decision 8); expand only with a downgrade that reverses exactly what the upgrade did
- Logs carry counts and exception class names only, never a message, name or token (`jobs/tick.py:28,89-96`)
- `tools.scan` (AC-X1 literals, AC-X4 clock and random): no numeric literal in code that a setting owns; time only from the injected `Clock`
- Source-text tests fold `\r\n` (Windows tree is CRLF)

### External dependencies

- None new. Python 3.12 via `uv`, the locked `services/api/uv.lock`; compose Postgres on `127.0.0.1:4711` for `tests/db` (`docker compose -f infra/compose.yaml up -d --wait postgres`, local only).

## Adjacent Code

- `services/api/cotraining/app/checkin/tick.py:355-451` (`close_weeks`, `close_week`) — writes the week status and streak the completion guard reads; unchanged: `require_open`-style refusal of a non-active pact stays, so the order "close the last week, then complete" is the only order (Alternative D rejected)
- `services/api/cotraining/app/pact/commands.py:574-579` (`expire_pauses`) — the sibling due transition over `_due`; unchanged and still unwired (research Alternative B: wiring it alone fails the paused weeks on the next beat)
- `services/api/cotraining/app/planning/tick.py:110-113` and `domain/planning.py:106-131` — create and lock weeks only inside `[starts_on, ends_at)`; unchanged, and the reason "every week row terminal" is the right guard (no week row exists past `ends_at`)
- `services/api/cotraining/app/erasure/tick.py` — waits while a user sits in an active pact; unchanged, and completing pacts lets those requests proceed as designed
- `services/api/cotraining/jobs/tick.py:64-75` (`_plan`) — same step shape; unchanged
- `services/api/cotraining/app/stats/projector.py:88-90` — projects `pact_completed` in the same transaction; unchanged, needs `ct_jobs` SELECT on `pacts.length_weeks` (granted in 0012)

## Simplest Version Considered

The smallest change is calling `PactService.complete_due()` from the tick (research Alternative C). It loses data: at `ends_at` the pact turns `completed`, `close_week` refuses it (`tick.py:381-382`), and the last week's streak and forfeit entries are never written. This plan adds the guard (all weeks terminal), which is the least that keeps the last week. It also adds per-candidate isolation, because without it one failing row stops a whole step every beat, and the completion step would inherit the same weakness. The grants (revision 0012) are the minimum that lets `ct_jobs` run the command: SELECT on the columns `lock_pact`, `get_pact`, `members` and `due_pacts` list, and UPDATE on the columns `update_pact` sets (`FOR UPDATE` and the statement need them). The pause freeze is left out: it needs a product rule (Open Decisions).

## Implementation Checklist

### [ ] Phase 0: Characterisation (before any edit)

<!-- parallelizable: false -->

- [ ] Step 0.1: Install and run the affected suites green on the untouched tree, recording the pass counts in the changes log
  - Commands: `uv sync --project services/api`; `uv run --directory services/api pytest tests/app/test_checkin_tick.py tests/app/test_rescue_tick.py tests/app/test_rescue_properties.py tests/app/test_pact_commands.py tests/app/test_stats_projection.py tests/test_tick.py tests/http/test_pact_routes.py`; with compose Postgres up (`docker compose -f infra/compose.yaml up -d --wait postgres`), `uv run --directory services/api pytest tests/db/test_checkin_events.py tests/db/test_pact_events.py tests/db/test_grants.py tests/db/test_rescue_migration.py`
  - Why: CLAUDE.md non-negotiable 2 (characterisation first; existing behaviour is an acceptance criterion); these are the suites that call `complete_due`, the tick and the grant matrix (research §Evidence)
  - Success: every listed suite passes; a SQLSTATE XX000 on `ct_owner` or a lock error is a concurrent run: wait a minute and rerun, and note it
  - Validation: the commands above

### [ ] Phase 1: Per-candidate isolation in the check-in tick

<!-- parallelizable: true -->

- [ ] Step 1.1: In `services/api/cotraining/app/checkin/tick.py`, add `self._failures: list[str] = []` in `CheckInTick.__init__`; change `_attempt` (lines 114-121) so that after the existing `except (PlanningConflict, PlanningNotFound): return False` a second `except Exception as exc:` appends `type(exc).__name__` to `self._failures` and returns `False` (comment: the candidate's command rolled back; the step goes on to the next candidate, the next beat retries it, F-M1 pattern)
  - Why: research §Selected Approach (1); `tick.py:114-121,174-176,235-237,275-277,315-317,369-370`; pattern `app/erasure/tick.py:92`
  - Success: a candidate whose handler raises `RuntimeError` counts 0 and the next candidate of the same step is still handled
  - Validation: Step 1.4
- [ ] Step 1.2: Add a public method `take_failures(self) -> list[str]` to `CheckInTick` that returns the recorded class names in order and clears the list; update the class docstring ("The five check-in steps; each returns how many commands it completed; a candidate that raised is counted in `take_failures()` by class name")
  - Why: research §Implementation impact ("count it by exception class, never a message")
  - Success: two calls in a row return the classes, then `[]`
  - Validation: Step 1.4
- [ ] Step 1.3: Extend the module docstring of `tick.py` (lines 1-38) with one paragraph: a candidate whose command raises anything but the refusal is rolled back, counted by class in `take_failures()` and skipped, so it never stops the candidates behind it
  - Why: research §Conventions Observed (docstrings carry the step contract)
  - Success: the docstring states the rule
  - Validation: (manual verification) read the docstring
- [ ] Step 1.4: In `services/api/tests/app/test_checkin_tick.py`, add `test_a_candidate_that_raises_is_skipped_and_counted_by_class`: two locked weeks' worth of candidates for `mark_missed` (or two pacts via `world.pair()` twice), a wrapper `uow_factory` whose planning store's `lock_week` raises `RuntimeError` for the first candidate's week only; after `mark_missed()` the second candidate is `missed`, the step returned 1, `take_failures() == ["RuntimeError"]`, the first candidate is unchanged and wrote no event; a second `take_failures()` is `[]`
  - Why: research §Selected Approach (1); AC-X3 shape (the first candidate is retried on the next beat and then succeeds once the fault is removed)
  - Success: the test passes; with Step 1.1's `except Exception` removed it fails with `RuntimeError` escaping `mark_missed` (negative control, record in the changes log)
  - Validation: `uv run --directory services/api pytest tests/app/test_checkin_tick.py -k raises`

### [ ] Phase 2: Pact completion guarded by the week close

<!-- parallelizable: true -->

- [ ] Step 2.1: In `services/api/cotraining/app/pact/model.py`, add `WEEKS_OPEN = "weeks_open"  # a pact completes only after every one of its weeks has closed (W12a)` to `PactHandlerCode`, and a frozen slots dataclass `DueReport` with `done: int` and `failures: tuple[str, ...]` (docstring: the tick's completion step; failures are exception class names, never a message)
  - Why: research §Selected Approach (2); W4 decision 6 (handler refusal codes are `PactHandlerCode` values)
  - Success: `PactHandlerCode.WEEKS_OPEN.value == "weeks_open"`; `DueReport(done=0, failures=())` constructs
  - Validation: `uv run --directory services/api mypy`
- [ ] Step 2.2: In `services/api/cotraining/app/pact/commands.py`, give `_due` (line 552) a keyword parameter `guard: Callable[[UnitOfWork, PactRecord], Awaitable[None]] | None = None`, awaited inside the handler right after `lock_pact` and the `PactNotFound` check and before `_decide`, so the guard reads under the pact's row lock in the same transaction
  - Why: research §Selected Approach (2) ("only when none of the pact's weeks is `locked`"), §Alternative D rejected (keep the pact's `Complete` command the machine)
  - Success: `expire_pauses` behaves as before (no guard); Phase 0 suites for it still pass
  - Validation: `uv run --directory services/api pytest tests/app/test_pact_commands.py`
- [ ] Step 2.3: Add a module-level `async def _weeks_closed(uow: UnitOfWork, pact: PactRecord) -> None` in `commands.py` that reads `await uow.planning.pact_weeks(pact.id)` and raises `PactConflict(PactHandlerCode.WEEKS_OPEN.value)` when any row's `status` is not in `cotraining.domain.pact_week.TERMINAL` (compare `WeekStatus(w.status) in TERMINAL`)
  - Why: research §Evidence "Missing" bullet 2 (`ends_at` equals the last week's end; the rescue window holds the close up to `rescue_window_hours` later; `close_week` refuses a non-active pact); `domain/planning.py:11,106-131` (week rows exist only inside the pact)
  - Success: a pact with a `locked` or `planning` week is refused; a pact with no week rows or only `succeeded`/`failed` rows passes
  - Validation: Step 2.6
- [ ] Step 2.4: Add `async def complete_ended(self) -> DueReport` to `PactService`: for each id from `self._due_pacts(PactStatus.ACTIVE)`, call `self._due(pact_id, lambda at: Complete(at=at), guard=_weeks_closed)` inside `try`; `except Exception as exc` appends `type(exc).__name__` to a local list and continues (the `_due` refusal path still returns `False` for `PactConflict`/`PactNotFound`, including `weeks_open`); return `DueReport(done=..., failures=tuple(...))`. Rewrite `complete_due` (line 581) to `return (await self.complete_ended()).done`, docstring: "Complete every active pact at or past its `ends_at` whose weeks have all closed". Replace the section comment at line 550 ("the tick job does not call them yet, W4 decision 9") with: "`complete_ended` runs in the tick after week close (W12a); `expire_pauses` is not wired (W12a decision 3)"
  - Why: research §Selected Approach (2), §Implementation impact ("the pact's own `Complete` command stays the machine"); isolation mirrors Step 1.1 for the same reason
  - Success: existing `complete_due() == 1` tests still pass (their pacts have no open week: `tests/fakes.py:1104-1140` gives an empty planning store); a pact whose last week is still locked is not completed and writes no event
  - Validation: Step 2.6, Step 2.7
- [ ] Step 2.5: In `services/api/cotraining/composition.py`, add `build_pact_tick(settings: Settings = DEFAULTS) -> PactService | None` after `build_checkin_tick` (line 237-252), the same shape: `None` without `database_configured()`, else one `create_engine_from_env()`, `SystemClock()`, `Uuid7Ids(clock)` and `live_sessions=PlanningLiveSessions(lambda: SqlUnitOfWork(engine, settings))`; docstring: the tick's completion step (W12a) as `ct_jobs`, needs revision 0012's grants, never a seeded random source (T7)
  - Why: research §Implementation impact (`composition.py:237-252`: "a `PactService` over the same `ct_jobs` engine")
  - Success: returns `None` and creates no engine without `COTRAINING_DATABASE_URL`; returns a `PactService` with it
  - Validation: Step 2.9
- [ ] Step 2.6: In `services/api/tests/app/test_pact_commands.py`, add (a) `test_complete_due_waits_while_a_week_is_open`: an active pact at `ends_at` with one `pact_weeks` row inserted into the world's planning store with status `locked` → `complete_due() == 0`, pact still `active`, no `pact_completed` event; set the row `failed` → `complete_due() == 1`, one `pact_completed` event; run again → `0` (AC-X3); (b) `test_complete_ended_skips_a_failing_pact_and_counts_it`: two due pacts, a wrapper `uow_factory` whose pact store's `lock_pact` raises `RuntimeError` for the first → `DueReport(done=1, failures=("RuntimeError",))` and the second is `completed`. The pact world needs a `PlanningWorld`-style planning store for (a): use `tests/app/planning_support.PlanningWorld` there if `PactWorld` cannot reach the store
  - Why: research §Selected Approach (2); Derived objective "completes only when every week row is terminal"
  - Success: both pass; with the `guard=` argument removed from Step 2.4 test (a) fails at its first assertion (negative control, recorded)
  - Validation: `uv run --directory services/api pytest tests/app/test_pact_commands.py -k "complete"`
- [ ] Step 2.7: In `services/api/tests/app/test_checkin_tick.py`, add `test_the_pact_completes_only_after_its_last_week_closes` with `world.pair(length_weeks=1)` and a `PactService` from the world (`world.pacts`): lock and verify the only week, move to `ends_at`; call `world.pacts.complete_ended()` before `close_weeks()` → `done == 0`; `close_weeks()` → 1 and the week has `streak_after` and its forfeit rows as before; `complete_ended()` → `done == 1`; events end `week_closed`, `pact_completed` in that order; a second run of both steps changes nothing (AC-X3)
  - Why: research §Alternative C (the last week must keep its streak and forfeit entries), §Alternative D (event order `week_closed` before `pact_completed` for the badge fold, `app/stats/mapper.py:51-56`)
  - Success: passes; the event order assertion holds
  - Validation: `uv run --directory services/api pytest tests/app/test_checkin_tick.py -k completes`
- [ ] Step 2.8: In `services/api/tests/app/test_rescue_tick.py`, add `test_completion_waits_for_the_last_weeks_rescue_window`: a one-week pact whose last session is missed at the week end with the week's rescue unused; at `ends_at` (and at `ends_at + rescue_window_hours - 1 s`) `close_weeks()` returns 0 and `complete_ended().done == 0`; at `ends_at + rescue_window_hours` the week closes and the pact completes in the same beat order (close, then complete)
  - Why: research matrix AC-5.6 row "week close waits for the window" (`app/checkin/rescue.py:141-158`, `domain/planning_rules.py:213-223`); this is the case Alternative C would lose
  - Success: passes
  - Validation: `uv run --directory services/api pytest tests/app/test_rescue_tick.py -k completion`
- [ ] Step 2.9: In `services/api/cotraining/jobs/tick.py`: import `PactService` and `build_pact_tick`; add `async def _complete(pacts: PactService, log)` that calls `pacts.complete_ended()` in `try`, logs `tick: pacts failed: <Class>` on an exception, else `tick: pacts completed=<done>` plus ` failures=<A,B>` when `report.failures`; in `_check_in` append ` failures=` + `",".join(checkin.take_failures())` to the success line when any (and drain `take_failures()` on the failed path too, so a list never carries into the next beat); add keyword `pacts: PactService | None = None` to `beat_loop` and `run_tick`, run `_complete` right after `_check_in` and before retention; include `pacts` in `run_tick`'s `steps` tuple; `main` passes `pacts=build_pact_tick(DEFAULTS)`; module docstring: add the W12a paragraph (the completion step, as `ct_jobs`, after week close, with revision 0012) and the beat order sentence ("auto-plan, lock, the check-in steps, completion, retention, erasure and drain")
  - Why: research §Implementation impact (`jobs/tick.py:78-96`); Conventions (class names only)
  - Success: one beat with fakes calls check-in, then completion, then retention, in that order
  - Validation: Step 2.10
- [ ] Step 2.10: In `services/api/tests/test_tick.py`, add (mirroring lines 359-442): `test_each_beat_runs_completion_after_check_in_and_before_retention` (recording fakes, call order), `test_a_failed_completion_or_failing_candidates_are_logged_by_class_only` (a fake whose `complete_ended` raises `RuntimeError` → `tick: pacts failed: RuntimeError`; a fake returning `DueReport(1, ("ValueError",))` → `tick: pacts completed=1 failures=ValueError`; a check-in fake whose `take_failures` returns `["RuntimeError"]` → the check-in line ends `failures=RuntimeError`), `test_with_only_completion_run_tick_runs_the_beat_loop`, `test_no_database_builds_no_pact_tick_and_creates_no_engine`, `test_a_database_url_builds_a_pact_tick_on_its_engine`; update the `main` wiring test at line 79 for `pacts`. Existing check-in fakes gain a `take_failures()` returning `[]`
  - Why: services/api/AGENTS.md (fakes first); research §Implementation impact
  - Success: the new and existing `tests/test_tick.py` tests pass; no log line carries a message text
  - Validation: `uv run --directory services/api pytest tests/test_tick.py`

### [ ] Phase 3: Revision 0012 and the grant matrix

<!-- parallelizable: true -->

- [ ] Step 3.1: Add `services/api/alembic/versions/0012_pact_completion_grants.py`: module docstring (the tick's completion step as `ct_jobs`, W12a; expand only, grants only, no table or column change; `down_revision` is 0010 in this tree and the landing order re-points it, 0011 and 0013 to 0016 are reserved by parallel slices); `revision: str = "0012"`, `down_revision: str | Sequence[str] | None = "0010"`, `branch_labels = None`, `depends_on = None`; `_GRANTS` as literals: `"GRANT SELECT (activated_at, created_at, created_by, length_weeks, pause_requested_by, paused_until, renewed_at, renewed_from) ON pacts TO ct_jobs"`, `"GRANT UPDATE (activated_at, ends_at, pause_requested_by, paused_until, renewed_at, starts_on, status) ON pacts TO ct_jobs"`, `"GRANT SELECT (joined_at, signed_at) ON pact_members TO ct_jobs"`; `_REVOKES` the same three as `REVOKE ... FROM ct_jobs`; `upgrade()` and `downgrade()` execute them with `op.execute`; import nothing from `cotraining`. Mirror the header and shape of `0006_checkin.py:100-140` and `0010_erasure_export_retention.py:55-65`
  - Why: research §Implementation impact (grants as column lists, downgrade revokes them); `adapters/db/pacts.py:24-28` (`_PACT_COLUMNS` read by `lock_pact`, `get_pact`, `due_pacts`), `:57-59` (`_UPDATE_PACT` sets seven columns; `FOR UPDATE` needs UPDATE), `:28,80-83` (`_MEMBER_COLUMNS`, ordered by `joined_at`); `ct_jobs` already has SELECT on `pacts (id, status, timezone, starts_on, ends_at, forfeit_text)` and `pact_members (pact_id, user_id, weekly_target, left_at)` from 0005 and 0006, which the downgrade must not revoke
  - Success: `alembic upgrade head` reaches `0012`; `downgrade 0010` leaves 0005 and 0006's grants intact
  - Validation: Step 3.4; `uv run --directory services/api pytest tests/test_alembic_revisions.py`
- [ ] Step 3.2: In `services/api/cotraining/adapters/db/grants.py`, change `"pacts"` → `JOBS` (lines 222-229) to `SELECT` on the full fourteen `_PACT_COLUMNS` and `UPDATE` on `{"status", "starts_on", "ends_at", "activated_at", "pause_requested_by", "paused_until", "renewed_at"}`, comment "the planning steps (W6), week close's forfeit text (W7) and the completion step, which locks, reads and updates the pact and projects its length (W12a, revision 0012)"; `"pact_members"` → `JOBS` (lines 257-261) to `SELECT` on all six `_MEMBER_COLUMNS`; add one sentence to the module docstring for revision 0012
  - Why: `tests/db/test_grants.py:128` compares the catalogs with this mapping after `upgrade head` (grants.py docstring)
  - Success: the declared matrix equals what 0012 produces
  - Validation: Step 3.4 (`test_grant_matrix_matches_database`)
- [ ] Step 3.3: In `services/api/tests/db/support.py` line 41, set `HEAD_REVISION = "0012"`; change no other line, and add no literal head anywhere
  - Why: task ("HEAD_REVISION becomes 0012 ... never a literal")
  - Success: every migration test's head assertion reads `HEAD_REVISION`
  - Validation: `git -C C:/dev/af-wt/wp5-miss-rescue-weekclose grep -n "\"0012\"" -- services/api/tests` shows only `support.py`
- [ ] Step 3.4: Add `services/api/tests/db/test_pact_completion_migration.py` (pattern `tests/db/test_rescue_migration.py:1-55`): `test_head_is_the_completion_grants` (`alembic_version == HEAD_REVISION`); `test_jobs_holds_the_completion_privileges_at_head` (`has_column_privilege('ct_jobs', 'pacts', c, 'SELECT')` for the eight new columns, `'UPDATE'` for the seven, `has_column_privilege('ct_jobs', 'pact_members', c, 'SELECT')` for `joined_at`, `signed_at`); `test_downgrade_to_0010_revokes_them_and_keeps_the_planning_grants` (`downgrade(fresh_db.name, "0010")`: the 0012 privileges false, `pacts.status` and `pact_members.weekly_target` SELECT still true; `upgrade` again: true). The `"0010"` literal is a downgrade target, not a head assertion
  - Why: task (migration tests); research §Implementation impact (a new `tests/db/test_pact_lifecycle_migration.py` or a case in `test_rescue_migration.py`; this plan names it `test_pact_completion_migration.py` after the revision)
  - Success: passes against compose Postgres
  - Validation: `uv run --directory services/api pytest tests/db/test_pact_completion_migration.py tests/db/test_grants.py`
- [ ] Step 3.5: In `services/api/tests/db/test_checkin_events.py`, add a `PactService` over the rig's `jobs` engine to `CheckInRig.__post_init__` (`self.pact_tick = PactService(uow_factory=lambda: SqlUnitOfWork(jobs), clock=self.clock, ids=Uuid7Ids(self.clock), settings=DEFAULTS, live_sessions=PlanningLiveSessions(lambda: SqlUnitOfWork(jobs)))`), and add `test_completion_as_ct_jobs_writes_one_event_and_its_fact`: an active pact with no week rows (signed, never planned), clock at `ends_at` (after the module's earlier pacts are flushed, as `tests/db/test_pact_events.py:133-140` does) → `complete_ended()` returns `DueReport(done=1, failures=())`, exactly one new `pact_completed` row in `domain_events`, one `game_facts` row of kind `pact_completed` with the pact's `length_weeks`; a second run → `done == 0` and no new event; and `test_completion_as_ct_jobs_waits_for_a_locked_week` via `_locked_pair` at `ends_at` → `done == 0`, no event, pact `active`
  - Why: services/api/AGENTS.md ("a database twin" for each step); research §Implementation impact (`tests/db/test_checkin_events.py`); proves 0012's grants are sufficient (a missing one raises SQLSTATE 42501 and shows in `failures`)
  - Success: both pass as `ct_jobs`
  - Validation: `uv run --directory services/api pytest tests/db/test_checkin_events.py -k completion`

### [ ] Phase 4: Docs and decisions

<!-- parallelizable: true -->

- [ ] Step 4.1: Append to `docs/DECISIONS.md`, before `## David's decisions` (line 899), the section `## W12a decisions (slice wp5-miss-rescue-weekclose, 2026-12-30)`, taken unattended on the research's recommendation under cotraining-D10, numbered: (1) **What the manual loop already delivers**: the research matrix condensed (AC-5.5 mark-missed at the local day end, idempotent, a `live` session continues, the partner's rescue offer in the outbox as `session_missed`; AC-5.6 rescue rules and the close waiting for the window; AC-5.7 success, one rescue, idempotency, streak; AC-5.8 forfeit entries; E5-5 reliability; events and projections), with the file and test citations; (2) **Isolation**: a tick candidate that raises anything but the refusal is rolled back, counted by class and skipped (`failures=` in the log), the F-M1 rule of W10 applied to the check-in steps and the completion; (3) **Completion after the last week** (`complete_ended`, refusal `weeks_open`, run after week close each beat; why not Alternative C or D); `expire_pauses` stays unwired until the pause rule (5) exists; (4) **Revision 0012**: the `ct_jobs` grants listed, `down_revision` 0010 in this tree, re-pointed at landing; the hosted step runs only after David's migration applies 0012 (until then a hosted beat logs `failures=` with the database error class and nothing changes); (5) **Paused pacts and the streak (gap, AC-2.4)**: today a resumed pact misses every unstarted session of the pause and fails the week; options and the recommendation (excuse the whole week, `pacts.paused_at`, a new closed-week outcome) for David, named follow-up `wp5-pause-freeze`; (6) **Rescue window anchor**: kept at detection time (`missed_at` = the beat's `now`), so a miss found late still gets the full `rescue_window_hours`; (7) **Named follow-ups**: snap-related misses and the AC-5.7 `missed_count + snap_count` property (media, WP4 gate), `week_closed` and `rescue_expiring` notifications (wp7-triggers-nudges), `wp5-pause-freeze`. Decision (3) also states that it closes the `complete_due` part of W4 handoff 14 (docs/DECISIONS.md:367), which itself is not edited
  - Why: task ("Add the slice's own DECISIONS section"); research §Open Decisions for the User, §Potential Next Research
  - Success: the section exists with the seven decisions; no earlier section is edited
  - Validation: `grep -n "W12a decisions (slice wp5-miss-rescue-weekclose" docs/DECISIONS.md`
- [ ] Step 4.2: In `services/api/AGENTS.md`: line 5 and line 24, the tick's steps read "... the check-in steps (auto-end, expire-dispute, mark-missed, auto-approve, week close), then pact completion ..." with `composition.build_pact_tick()` named beside `build_checkin_tick()`; line 93 replaces "`expire_pauses` and `complete_due` exist as commands; the tick job does not call them yet (W4 pact-api decision 9)" with "`complete_ended` (behind `complete_due`) runs in the tick after week close and refuses `weeks_open` while any week of the pact is not closed (W12a decision 3); `expire_pauses` is a command the tick does not call (W12a decision 5)"; line 96 ("Check-in") adds one sentence: a candidate that raises is rolled back, counted by class (`take_failures()`) and skipped (W12a decision 2)
  - Why: CLAUDE.md non-negotiable 7 (docs ship with the code); research §Implementation impact (Docs)
  - Success: no line in `services/api/AGENTS.md` still says the tick does not call `complete_due`
  - Validation: `grep -n "does not call them yet" services/api/AGENTS.md` prints nothing

### [ ] Phase 5: Validation

<!-- parallelizable: false -->

- [ ] Step 5.1: Run the targeted suites, then the project-wide verification with the slice staged
  - Commands: `uv run --directory services/api ruff check`; `uv run --directory services/api ruff format --check`; `uv run --directory services/api mypy`; `uv run --directory services/api python -m tools.scan`; `uv run --directory services/api pytest` (compose Postgres up; on SQLSTATE XX000 on `ct_owner` or a lock error wait a minute and rerun, and note it); `git -C C:/dev/af-wt/wp5-miss-rescue-weekclose add -- <the files listed above>` (staging only; never commit); `node scripts/check.mjs` from the worktree root
  - Success: every command exits 0; `node scripts/check.mjs` exits 0
- [ ] Step 5.2: Run the three negative controls and restore each with `git -C <worktree> checkout -- <file>` only for an unstaged file, or by re-applying the edit (never a /tmp copy): remove Step 1.1's `except Exception` (Step 1.4 fails); drop `guard=_weeks_closed` (Steps 2.6a, 2.7, 2.8 fail); remove the `pact_members` grant line from 0012 (`test_grants.py::test_grant_matrix_matches_database` and Step 3.5 fail). Record each red and the restored green in the changes log
- [ ] Step 5.3: Fix minor issues inline (lint, formatting, obvious type errors)
- [ ] Step 5.4: For anything beyond minor (a Phase 0 suite turning red for a reason outside this plan, a grant the command needs that this plan does not list, a new dependency): stop, document in the changes log, hand back to Review

## Success Criteria

### Automated (scriptable — Implement runs the command)

- One failing candidate no longer stops a check-in step — Command: `uv run --directory services/api pytest tests/app/test_checkin_tick.py -k raises` — Traces to: research §Selected Approach (1)
- A pact completes only after its last week has closed, including after the rescue window — Command: `uv run --directory services/api pytest tests/app/test_checkin_tick.py tests/app/test_rescue_tick.py tests/app/test_pact_commands.py -k "complet"` — Traces to: research §Selected Approach (2), AC-5.6
- The beat runs completion after check-in and logs only counts and class names — Command: `uv run --directory services/api pytest tests/test_tick.py` — Traces to: research §Implementation impact, Conventions
- `ct_jobs` completes a pact with one event and its projection; refused while a week is locked — Command: `uv run --directory services/api pytest tests/db/test_checkin_events.py -k completion` — Traces to: research §Implementation impact (tests/db)
- Revision 0012 is the head, grants exactly the listed privileges and reverses them — Command: `uv run --directory services/api pytest tests/db/test_pact_completion_migration.py tests/db/test_grants.py tests/test_alembic_revisions.py` — Traces to: task (migration rules)
- Every existing suite stays green — Command: `uv run --directory services/api pytest` — Traces to: CLAUDE.md non-negotiable 2
- The slice verifies — Command: `node scripts/check.mjs` (with the slice staged) — Traces to: task Verification

### Manual (requires human verification — Review surfaces, Implement does not fake-pass)

- The DECISIONS section states the delivered matrix, the pause gap and the follow-ups accurately — How to verify: read "W12a decisions (slice wp5-miss-rescue-weekclose, 2026-12-30)" against research §Evidence — Traces to: task ("establish ... and list it", "Add the slice's own DECISIONS section")
- The hosted completion step is not live until David applies revision 0012 — How to verify: David's migration step on the hosted database (not this slice's action) — Traces to: research §Potential Next Research (hosted tick login); A10/D6 bounds

## Testing

Characterisation first (Phase 0): the suites that already call `complete_due`, run the tick or compare the grant matrix pass on the untouched tree, and are rerun unchanged afterwards; the change is additive for them because their pacts have no open week. New behaviour is tested on the fakes first (`tests/app/test_checkin_tick.py`, `test_rescue_tick.py`, `test_pact_commands.py`, `tests/test_tick.py`), each AC-X3 case running the step twice, then on the database as `ct_jobs` (`tests/db/test_checkin_events.py`, `tests/db/test_pact_completion_migration.py`, `tests/db/test_grants.py`). Negative controls (Step 5.2): removing the isolation, the guard or a grant each turns a named test red. DB tests share one compose Postgres with parallel slices: a SQLSTATE XX000 on `ct_owner` or a lock error is a concurrent run, rerun after a minute and note it.

Why it was not caught: N/A - change task; the gaps were known handoffs (W4 decision 14) rather than defects that escaped a test

## Falsifiable Verification

- A check-in candidate that raises is skipped and later candidates are handled. Fails when: `test_a_candidate_that_raises_is_skipped_and_counted_by_class` reports `RuntimeError` escaping `mark_missed`, or the second session is not `missed`
- The last week closes before its pact completes, with its streak and forfeit rows. Fails when: `complete_ended().done == 1` while the week is `locked`, or the event list shows `pact_completed` before `week_closed`, or `streak_after` is `None` after completion
- Completion waits for the last week's rescue window. Fails when: at `ends_at + rescue_window_hours - 1 s` the pact status is `completed`
- The tick completes pacts each beat after check-in. Fails when: the recorded call order in `tests/test_tick.py` has completion before check-in or after retention, or `main` passes no `pacts`
- `ct_jobs` holds exactly the privileges 0012 lists. Fails when: `test_grant_matrix_matches_database` reports a difference, or `test_completion_as_ct_jobs_writes_one_event_and_its_fact` shows `failures=("DBAPIError",)` or `ProgrammingError` (SQLSTATE 42501)
- The downgrade reverses only 0012. Fails when: after `downgrade 0010`, `has_column_privilege('ct_jobs','pacts','status','SELECT')` is false, or a 0012 privilege is still true
- Logs carry no message text. Fails when: a `tests/test_tick.py` assertion sees an exception message in a `tick:` line

## Bug Class and Guard

N/A - task kind is `change`; no bug class is fixed, so no fix count or guard decision applies.

## Risks

- Parallel slices also edit `grants.py`, `tests/db/support.py`, `docs/DECISIONS.md`, `services/api/AGENTS.md` and add revisions 0011, 0013 to 0016 — Mitigation: the task fixes the revision numbers and the landing order re-points `down_revision`; this slice's edits are separate blocks (a new `JOBS` set, a new DECISIONS section, single sentences in AGENTS.md); list them in `editedFiles` so /wf-wave serialises overlapping slices
- Isolation swallows a systemic error (database down) as per-candidate failures — Mitigation: each is still logged by class (`failures=`), the listing read outside `_attempt` still fails the step as before, and the next beat retries everything
- A pact whose weeks never lock (planning tick off) never completes — Mitigation: the planning and check-in steps share the same database condition in composition, so they run together; recorded in DECISIONS (3)
- The hosted tick runs the new step before 0012 is applied there — Mitigation: the command fails with a privilege error inside `_due`, is rolled back and counted by class; nothing changes until David applies 0012 (DECISIONS (4))
- Shared compose Postgres gives XX000 or lock errors under parallel runs — Mitigation: wait a minute and rerun, note it in the changes log
- `has_column_privilege` checks depend on role names — Mitigation: use the literal `ct_jobs` in the test as `tests/db/test_grants.py` does, or `cotraining.adapters.db.roles.JOBS`

## Open Decisions (resolve before implementing)

- Pause freeze (AC-2.4, "no streak loss") — Recommended: build nothing here; record the gap in DECISIONS (5) and name follow-up `wp5-pause-freeze` (excuse the whole week for any pause day, streak carried, no forfeit; needs `pacts.paused_at` and a new closed-week outcome; a pact-rule change under AC-X12, so David's). Taken unattended on the research's recommendation. Impact if deferred: a resumed pact still fails its paused weeks, as today
- Rescue window anchor — Recommended: keep detection time (`missed_at` = the beat's `now`) and record it in DECISIONS (6). Taken unattended. Impact if deferred: none; the behaviour is unchanged
- Completion wiring belongs to WP2's lifecycle, not WP5 — Recommended: include it, because it decides whether the last week closes (research Open Decision 3). Taken unattended; if David wants it out at the plan gate, Phases 1, 4 (decisions 1, 2, 5 to 7) and 5 stand alone without Phases 2 and 3. Impact if deferred: pacts never complete and the pact-completed badge never fires

## Out of Scope

- Snap-related misses (missed snap windows, `missed_count`, AC-5.2, the AC-5.7 `missed_count + snap_count` property) — Reason: needs the media job and camera loop (D6, WP4 gate); named follow-up
- `week_closed` and `rescue_expiring` notifications — Reason: catalogued triggers with no enqueue; wp7-triggers-nudges owns them and runs in parallel; this slice writes no outbox row
- Wiring `expire_pauses` and the pause freeze — Reason: needs a product rule (Open Decisions 1); wiring it alone would fail paused weeks
- Changing the rescue window anchor to the day end — Reason: decided to keep detection time (Open Decisions 2)
- Any HTTP route, OpenAPI or contracts change — Reason: none needed; `weeks_open` is never returned by a route
- Applying revision 0012 to any hosted database, any deploy, az, gh or eas call, any git remote, commit or push — Reason: D6/A10 bounds; David's
- `apps/`, `scripts/spikes/`, `infra/` — Reason: forbidden by the task
