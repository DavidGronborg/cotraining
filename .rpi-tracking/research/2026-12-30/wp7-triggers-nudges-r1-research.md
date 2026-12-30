<!-- markdownlint-disable-file -->
<!-- skill: rpi-research 1.1.0 | e8878b30dd5a | workflow: wf-wave run wf-wave-wp7-triggers-nudges-r1 | agent: research:wp7-triggers-nudges-r1 -->
# Research: wp7-triggers-nudges-r1 (integration and rework round 1: conflicts, migration 0013 on 0012, final-week week_closed)

**Commit:** 5ce5a26dc94384ed052992ccd30e3bb71207c0ad (round-0 work staged on top, with conflict markers)
**Branch:** run/wp7-triggers-nudges-r1
**Repo:** cotraining (worktree C:/dev/af-wt/wp7-triggers-nudges-r1)
**Date:** 2026-12-30

Round 0 of wp7-triggers-nudges (reviewed Complete) is applied with `git apply --3way` onto main 5ce5a26, which gained wp5-miss-rescue-weekclose (completion step, migration 0012), wp10 metrics and others. This round resolves ten conflicted files, re-points migration 0013 to 0012, fixes the W12a union review RT1 (final week's `week_closed` never reaches the members) and checks integration. Research only: nothing was edited. Verification command comes from the task (`node scripts/check.mjs`); the repo's CLAUDE.md names `npm run generate -w @cotraining/contracts` for the contracts (CLAUDE.md:48).

## Scope and Success Criteria

- Scope in: the ten conflicted files; 0013's `down_revision` and `HEAD_REVISION`; the `week_closed` scan and guard in `app/notify/tick.py`, with a test; tick ordering; analytics check; DECISIONS round-1 entry. Out: apps/, scripts/spikes/, infra/, other slices' revision numbers (0014, 0015), any sender, any dependency.
- Assumptions: the compose-Postgres retry rule applies to DB tests (note each retry); `HEAD_REVISION` is 0013 because this slice lands on 0012 and the parallel rounds re-point later.
- Success criteria:
  - the planner can resolve every conflict hunk without re-reading both sides (table below);
  - the RT1 fix is specified to the function, store read and test.

### Start Gates

- Already shipped: NO - `scripts/already-shipped.mjs` exited non-zero on an unrelated worktree (`C:/dev/af-wt/wp4b-pair-chat-api` is not a git repository), so I ran the manual search in C:/dev/cotraining: `git log --all -i -F --grep` and `-S` for `NotifyTick`, `partner_nudges`, `week_closed_final` returned no commit; `git branch -a --list "*wp7-triggers*"` returns only this run branch. The same-change hit is round 0 itself (staged here, not merged).
- Task kind: change - STAGE-INPUT taskKind; it integrates and hardens an existing slice.
- Premise: CONFIRMED - (1) wp5 completes a pact once its weeks close: `services/api/cotraining/app/pact/commands.py:605-620` (`complete_ended`, guard `_weeks_closed` at :124-133). (2) `week_closed` scans only active pacts: `app/notify/tick.py` `week_closed` loops `store.active_pacts()`, and `adapters/db/planning.py:42-44` `_ACTIVE` is `WHERE status = 'active'`. (3) `remind_week_closed` refuses a non-active pact: `PlanningConflict(PACT_NOT_ACTIVE)` in the handler. (4) the window is due at `max(Monday 07:00, closed_at)`: `domain/notify.py:247-255`. (5) DECISIONS wp5 follow-up names this slice as owner (docs/DECISIONS.md:979).

## Research Questions

1. Which conflicted hunks are mechanical keep-both, which are regenerated?
2. What does migration 0013 need to sit on 0012?
3. How does a completed pact reach the `week_closed` reminder, and what is the smallest correct change?
4. Does tick order matter, and does the Analytics port have a catalogue name for any of this slice's events?

## Selected Approach

Resolve keep-both, regenerate contracts, re-point 0013, and widen `week_closed` to completed pacts through a bounded store read.

**Rationale:** The union review recommended the wp7 fix as the smaller change over delaying completion (review F-M1, "Recommended action"); delaying would postpone `pact_completed` and XP (wp5 decision 3, DECISIONS.md:973). Completed pacts still have their members and weeks readable, and `ct_jobs` already reads every `pacts` and `pact_members` column after 0012 (alembic/versions/0012_pact_completion_grants.py:9-14,35-38), so no new grant is needed.

**Pattern reference:** `NotifyTick.week_closed` / `remind_week_closed` (app/notify/tick.py) for the two-phase list-then-command shape; `PlanningStore.active_pacts` (ports.py:678, adapters/db/planning.py:376, tests/fakes.py:396) for the store read.

**Implementation impact (preview, not a plan):**

- Resolve conflicts (table in Evidence). Contracts: delete both hunks, then `npm run generate -w @cotraining/contracts`, never hand-merge.
- `alembic/versions/0013_partner_nudges.py`: `Revises: 0012`, `down_revision = "0012"`, docstring lines naming 0010 and the reserved-revision sentence (0012 is now landed; 0014 to 0016 stay reserved). `tests/db/support.py`: `HEAD_REVISION = "0013"`. `tests/db/test_nudge_migration.py:120-130` downgrades to "0010" and checks `"0010"`; change to "0012" so the test proves 0013 alone (0012 stays, its grants kept). Check `tests/db/test_grants.py` against `adapters/db/grants.py`: keep both docstring sentences (0012 for ct_jobs on pacts, 0013 nudges) and both matrix entries.
- RT1: add a store read for pacts whose week closed recently, status `active` or `completed`, in `ports.py`, `adapters/db/planning.py` and `tests/fakes.py`; `NotifyTick.week_closed` uses it; `remind_week_closed` accepts `active` and `completed`. Test in `tests/app/test_notify_tick.py` (completed pact, final week closed at `ends_at`, both members get one `week_closed` at Monday 07:00; none before; none after the bound; second beat 0) plus a DB-level test of the store read in `tests/db/test_planning_store.py`.
- `jobs/tick.py`: keep both `pacts` and `notify` params; docstring keeps both paragraphs.
- DECISIONS.md: round-1 entry under the wp7 section (decision on bounded read, order, number re-point); update the line at 979 only by a back reference, not by rewriting wp5's text.

## Evidence

### Codebase

- `services/api/cotraining/jobs/tick.py` conflicts at 25-46 (docstring), 205-209 (`beat_loop` params), 228-234 (loop body), 253-257 (`run_tick` params), 271-275 (`steps`), 286-290 (`beat_loop` call), 307-311 (`main`): each is `pacts` (main) against `notify` (slice). Resolution: keep both everywhere; `steps = (drainer, planner, checkin, pacts, notify, retention, erasure)`. `tests/test_tick.py:98-110` mirrors it: the `seen` tuple and fake `run_tick` signature take both, in the same order, and the assertions further down need the matching position (read them when resolving).
- Tick order: wp5's docstring puts completion after week close (jobs/tick.py:25-36 ours). With the RT1 fix the reminder step no longer depends on pact status, so order is free; recommend check-in, completion, reminders, retention, erasure, drain. A reminder before completion would also work, but this order matches the review's note that the pact is already completed when reminders run, which the new test pins.
- `composition.py`: imports (45-50) keep `MetricsService` and add `NudgeService`, `NotifyTick`; 286-316 are two builders, `build_pact_tick` (main, needs `live_sessions=PlanningLiveSessions(...)`) and `build_notify_tick`: keep both functions whole, not interleaved (the conflict zipped their bodies). `build_notify_tick` passes no `live_sessions`.
- `settings.py:201-218` and `tests/test_settings.py:133-166`: keep both key groups (`metrics_survival_days`, `metrics_renewal_window_hours`, `notify_schedule`); key count main 102 plus 1 = 103, and the comment lists both ("2 metrics keys (W12b) + 1 notify schedule key (W12a)"). `EXPECTED` gets both.
- `adapters/db/grants.py:49-57`: both docstring sentences (0012 then 0013). `git grep` for the matrix itself shows whether 0012 changed code rows too (0012 adds ct_jobs grants on `pacts` and `pact_members`); keep those and add 0013's `partner_nudges` rows. `tests/db/support.py:41-45`: `HEAD_REVISION = "0013"`.
- `alembic/versions/0012_pact_completion_grants.py:28-29`: `revision = "0012"`, `down_revision = "0010"`; 0013 at present says `Revises: 0010` (0013_partner_nudges.py:4). `alembic/versions` holds 0010, 0012, 0013, so no 0011; chain 0010 to 0012 to 0013 is linear.
- `services/api/AGENTS.md` conflicts at 5-9, 26-34, 111-118: keep both sides (not read in full; planner to read).
- `packages/contracts/openapi.json:1071-1183`, `src/schema.d.ts:1473-1517`: generated; regenerate with the CLAUDE.md command after the Python side resolves (union review RT6 says the same).
- RT1 mechanics: last week closes at `ends_at` or up to `rescue_window_hours` later; `complete_ended` completes in the same or next beat; `week_closed_window` is due `max(morning, closed_at)` and lasts `week_closed_late_hours` (24) (domain/notify.py:247-255). Members of a completed pact still resolve: `_MEMBERS` reads `left_at IS NULL` only (adapters/db/planning.py:45-49).
- Existing test to mirror: `tests/app/test_notify_tick.py:397-421` (`test_week_closed_goes_to_both_on_the_monday_morning`, `test_an_open_week_gets_no_week_closed`); fixtures in `tests/app/notify_support.py`.
- Analytics: `app/analytics.py:36-43` `AnalyticsEvent` is closed to `session_started`, `session_submitted`, `session_verified`, `session_disputed`, `session_missed`, `rescue_claimed`; the docstring says "snap, push and live ones follow". Nothing in the catalogue names a reminder, nudge, call-out or week_closed. Premise for (3): emit no analytics event from this slice; adding a name is a reviewed code change (analytics.py:7-9). Round 0's `session_started` push (commands.py, review lower-confidence note) does not touch the recorder; a merged `checkin/commands.py` must keep main's `_record` calls untouched (RT2 belongs to wp4's rebase).

### External

- None.

### Conventions Observed

- One command per reminder under the week's row lock, list first then act, no-op on a stale or already-keyed reminder (app/notify/tick.py header).
- Generated contracts are regenerated, never hand-merged (CLAUDE.md:48; union review RT6).
- Migrations are frozen history with literal role names; the grants module and `tests/db/test_grants.py` carry the head matrix (0013_partner_nudges.py docstring).

## Alternatives Evaluated

### Alternative A: delay completion until the week_closed window has passed (wp5 side)

- Summary: `_weeks_closed` also waits out the reminder window.
- Pros: wp7's scan stays on active pacts.
- Cons: delays `pact_completed` and XP; edits wp5, a landed slice.
- Rejected because: review F-M1 calls the wp7 fix the smaller change, and the task says to fix it here.

### Alternative B: scan all completed pacts every beat

- Summary: `week_closed` lists every completed pact.
- Pros: no new store method conditions.
- Cons: unbounded growth of the scan; one list per beat forever.
- Rejected because: the reminder only matters for about a day after a close; a read bounded by `closed_at >= now - (late hours + margin)` costs one indexed-by-week lookup.

### Alternative C: a pact_completed trigger carrying the final-week text

- Summary: new row in `notify.POLICY`.
- Pros: also notifies the end of a pact.
- Cons: new copy, a new trigger and a policy-table test; the spec says the final week's reminder reaches both members, not a new message.
- Rejected because: out of scope; recorded under Open Decisions as a follow-up (review "Discovered during review").

## Open Decisions for the User

- Bound for the new store read (recommend `closed_at >= now - week_closed_late_hours - 2 days`, the 2 days covering the Monday morning after an early close and a DST shift; the window itself still decides) - alternative: no bound (rejected above). Taken unattended on the recommendation.
- Whether a `pact_completed` message should exist - recommend no in this round (see Alternative C).
- Order in the beat: recommend completion before reminders; either is correct after the fix.

## Potential Next Research

- `pact_completed` notification trigger - Reason: the end of a pact sends nothing but `week_closed`. Reference: union review "Discovered during review".
- Analytics names for push events (`reminder_queued`, nudge, call-out) - Reason: the catalogue is closed to the manual loop and counsel's consent answer is pending. Reference: app/analytics.py:36-43.
- A terminal path for a week whose lock is refused - Reason: such a pact never completes. Reference: docs/DECISIONS.md:973.
