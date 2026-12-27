<!-- markdownlint-disable-file -->
<!-- skill: rpi-plan 1.1.0 | 9902e1db174e | workflow: wf-wave run wf-wave-wp6-projections-stats-api-r3 | agent: plan:wp6-projections-stats-api-r3 -->
# Implementation Plan: wp6-projections-stats-api-r3 (F-M4 claimed rescue after the week end, F-m3 replay against live writers)

**Research:** `.rpi-tracking/research/2026-12-27/wp6-projections-stats-api-r3-research.md`
**Date:** 2026-12-27
**Task kind:** new - STAGE-INPUT `taskKind` (authoritative); in substance round 3 fixes two review findings in round 2's staged code
Recurrence verdict: DOWN - streak state drifting from the week close rule goes down because `_owed` computes liveness through the close's own `week_close_at` function, and replay racing live writers goes down because one shared advisory lock is taken by every projection writer and tested

Worktree: `C:/dev/af-wt/wp6-projections-stats-api-r3` (repository cotraining). Every path below is relative to it. Rules: the repo's `CLAUDE.md`, `AGENTS.md`, `services/api/AGENTS.md`. Verification command: the task's `node scripts/check.mjs --full`.

Assumptions logged (nobody could be asked): the research's four recorded choices are taken as recommended (see Open Decisions); the research said "ten" replay call sites, a grep finds four (`tests/app/test_stats_projection.py:80`, `:250`; `tests/db/test_stats_events.py:179-180`, `:313-314`), and the plan uses the grep; the planner had no Agent tool and did the work in its own context.

## Overview

Make a claimed or verified Sunday rescue keep its week live in `streak_state` until the rescue's own window or the close (F-M4), and make the replay take one exclusive advisory lock, which the live projection hook takes shared, before it reads the events (F-m3).

## Objectives

### User Requirements

- "(1) F-M4 (Major): once a Sunday miss's rescue is claimed after the week end, the stats service's _owed skips that week, and a rescue row's owed deadline is the week end, which has passed. So a claimed rescue in flight reads building instead of at_risk (AC-6.7), and a verified rescue reads building instead of rescued until the close. The week a rescue belongs to stays the current week for streak_state until its rescue window ends or the week closes, whichever comes first, matching main's week close rule (week close waits for the rescue window); use the rescue's own window deadline, not the week end." — Source: STAGE-INPUT `task`
- "(2) F-m3 (Minor): the replay reads the events, then clears the tables before taking any pact lock, so a fact committed by a live command in between is lost. Take the locks (or one advisory lock that live projection writers also take) before reading, or otherwise make replay safe against concurrent writers, and document the rule in services/api/AGENTS.md." — Source: STAGE-INPUT `task`
- "Fix exactly these, with a test for each that fails before the fix" and "Change nothing else in round 2's behaviour; re-run round 2's negative controls." — Source: STAGE-INPUT `task`
- "File ownership: as round 2 (services/api/, packages/contracts generated, the slice's own W7 decisions section in docs/DECISIONS.md). Do not edit apps/ or infra/." — Source: STAGE-INPUT `task`
- "Bounds (D6): synthetic only, no secrets, no cloud, no git remote, no push, camera, media, realtime or network I/O." — Source: STAGE-INPUT `task`
- "Verification: `node scripts/check.mjs --full` exits 0 with the slice staged; negative controls: revert the F-M4 fix and see the claimed-after-week-end rescue test fail (at_risk, then rescued); interleave a live write between replay's read and clear and see its test fail without the fix; restore with git checkout --." — Source: STAGE-INPUT `task`

### Derived Objectives

- A locked week is live while `now` has not passed `week_close_at(week_end, unclaimed open deadlines + each claimed rescue row's window deadline)` — Derived from: research §Selected Approach (F-M4), planning_rules.py:218-223, week_close.py:94-96
- A rescue row still owed contributes `max(week_end, rescue_deadline(original.missed_at))`, so mid-week rescue rows keep round 2's week-end deadline — Derived from: research §Alternatives B, "change nothing else"
- The replay signature becomes `replay_projections(uow, read_events)`, a zero-argument async callable the caller supplies, so the lock precedes the read — Derived from: research §Selected Approach (F-m3)
- Lock order everywhere: replay lock (shared or exclusive), then pact, then user — Derived from: research §Selected Approach (F-m3), deadlock avoidance
- The `StreakInputs` docstring ("the earlier of the week end and that item's rescue window", domain/streak.py:55-62) says what is actually supplied — Derived from: research §Alternatives B

## Root Cause and Fix

N/A - task kind is `new` (STAGE-INPUT). For the record: F-M4's cause is that `_owed` (service.py:170-171) skips a past-end week when `week_rescue_counts` returns no open deadline, and that list drops every claimed miss (rescue.py:152-156), while rescue rows get `week_end` as their deadline (service.py:172-176). F-m3's cause is that `replay_projections` clears (replay.py:40) after the caller read the events (test_stats_events.py:179) and before any lock (replay.py:55).

## Context

### Files this plan touches

- services/api/cotraining/app/stats/service.py — modify: `_owed` (lines 146-179), imports (line 66), module docstring (lines 10-19)
- services/api/cotraining/domain/streak.py — modify: `StreakInputs` docstring only (lines 55-62)
- services/api/cotraining/app/ports.py — modify: `StatsStore` protocol (from line 770), two lock methods
- services/api/cotraining/adapters/db/stats.py — modify: two lock statements beside `_LOCK` (line 52), two methods beside `lock_pact` (lines 275-279), the docstring of `read_events_for_replay` (line 373) and the module docstring (line 11)
- services/api/cotraining/app/stats/projector.py — modify: `apply_event` (lines 121-133) takes the shared lock first
- services/api/cotraining/app/stats/replay.py — modify: signature, order, docstring
- services/api/tests/fakes.py — modify: `InMemoryStatsStore` records both locks (beside lines 654-658)
- services/api/tests/app/test_stats_projection.py — modify: two replay call sites (lines 80, 250); add F-M4 tests and fake F-m3 tests
- services/api/tests/app/stats_support.py — read-only reference (helpers `lock_next`, `verify_all_but`, `rescued_week`, `monday_rescued`); modify only if a small Sunday-claim helper is needed
- services/api/tests/app/rescue_support.py — read-only reference (`locked_week_days`, `beat`, `missed_at_day_end`, `finish`, `verify_rescue`)
- services/api/tests/db/test_stats_events.py — modify: two replay call sites (lines 179-180, 313-314); add the interleaving database test
- services/api/AGENTS.md — modify: "Stats and projections" paragraph (line 94): the live-week rule and the replay lock rule
- docs/DECISIONS.md — modify: the slice's own section "W7 decisions (slice wp6-projections-stats-api, 2026-12-27)" (line 576), append items 20 and 21 only
- packages/contracts/openapi.json, packages/contracts/src/schema.d.ts — regenerated by `npm run generate -w @cotraining/contracts`; expected unchanged (no API shape change)
- services/api/cotraining/app/checkin/rescue.py, services/api/cotraining/domain/planning_rules.py, services/api/cotraining/app/checkin/tick.py, services/api/cotraining/domain/week_close.py — read-only reference

### Standards to follow

- `CLAUDE.md`, `AGENTS.md` (repo root) — install with `uv sync --project services/api` and `npm ci` before checks; `node scripts/check.mjs --full` is the task's verification
- `services/api/AGENTS.md` — hexagonal layering (app never imports adapters), the injected clock (no `datetime.now`, AC-X4 scan), "a new stats command adds a fake test and a database twin", `lock_next` for reads near a week's end
- mypy strict, ruff check and ruff format — every edited Python file
- Negative controls restored with `git checkout --` (task; platform memory "verify the verification step": confirm the revert actually changed the file before reading the red)

### External dependencies

- PostgreSQL advisory locks: `pg_advisory_xact_lock_shared(bigint)` conflicts with `pg_advisory_xact_lock(bigint)` on the same key and not with another shared lock; both release at transaction end — https://www.postgresql.org/docs/current/functions-admin.html#FUNCTIONS-ADVISORY-LOCKS (research: documented behaviour, page not fetched; the database test in Step 3.3 exercises the wait)
- Postgres on localhost via the repo's compose (`docker compose -f infra/compose.yaml`) as `check.mjs` runs it; nothing in the cloud

## Adjacent Code

- services/api/cotraining/app/checkin/rescue.py:140-158 `week_rescue_counts` — the close's deadline source; drops claimed misses. Not changed: the close and the rescue API (wp5) depend on it; `_owed` adds the claimed windows itself.
- services/api/cotraining/app/checkin/tick.py:394-395 and domain/week_close.py:94-96 — the close waits for terminal rows and `week_close_at`. Not changed: F-M4 mirrors it rather than altering it.
- services/api/cotraining/domain/streak.py:71-90 `streak_state` — reads `owed_deadlines` and `rescue_used_this_week`. Logic not changed; only its `StreakInputs` docstring.
- services/api/cotraining/app/stats/projector.py:109-118 `rebuild_user` (takes `lock_user`) and `rebuild_pact` — not changed; the replay lock is taken before them in both callers.
- services/api/cotraining/app/stats/projector.py:136-147 `project` — the `run_command` hook; calls `apply_event`, so it gains the shared lock through it. Not changed itself.
- services/api/cotraining/adapters/db/stats.py:373-394 `read_events_for_replay` — the SQL reader; signature unchanged, the caller now passes `lambda: read_events_for_replay(uow.connection)` (or a `functools.partial`).
- services/api/cotraining/app/stats/service.py `week_recap` (around line 267) — reads `rescued` per member from the week; not changed (F-M4 concerns `streak_state` only).
- services/api/alembic/versions/0008_game_projections.py — not changed: advisory locks hold no table and need no grant.

## Simplest Version Considered

F-M4: the review's "keep every locked week live until it closes" (research Alternative A) is one line, but it ignores the rescue's window, which the task names, and keeps a week live for as long as any row stays non-terminal. F-m3: documenting "stop the writers" (Alternative C) is smaller still but leaves the race the task asks to close. This plan adds, for F-M4, one window lookup per rescue row and the close's own `week_close_at`; for F-m3, two lock methods on the port, one call in the hook and a reader callable in the replay. That is the smallest pair that meets both requirements as stated.

## Implementation Checklist

### [ ] Phase 0: Install and baseline

<!-- parallelizable: false -->

- [ ] Step 0.1: Install per the repo's `CLAUDE.md`: `uv sync --project services/api` and `npm ci` at the worktree root
  - Why: task "Install what CLAUDE.md says before running checks"
  - Success: both exit 0
  - Validation: `uv sync --project services/api && npm ci`
- [ ] Step 0.2: Record round 2's baseline: run `uv run --directory services/api pytest tests/app/test_stats_projection.py tests/app/test_stats_service.py tests/db/test_stats_events.py` (database tests need the compose Postgres up, as `check.mjs` starts it) and note the pass count in the changes log
  - Why: "Change nothing else in round 2's behaviour" — a characterisation baseline
  - Success: all pass; count recorded
  - Validation: the command above

### [ ] Phase 1: F-M4 tests first (red)

<!-- parallelizable: false -->

- [ ] Step 1.1: Add `test_a_claimed_rescue_after_the_week_end_reads_at_risk` to `services/api/tests/app/test_stats_projection.py`: a pair's locked week with every session verified but one Sunday session (`locked_week_days`, `verify_all_but`), `lock_next` for the following week, the Sunday miss recorded at the week end (`beat` / `missed_at_day_end`), `world.at` to week end plus 9 h, the rescue claimed; `pact_stats` for both members reads `streak_state == "at_risk"`
  - Why: task (1), research §Tests 1, AC-6.7
  - Success: fails on the current code with `building`
  - Validation: `uv run --directory services/api pytest tests/app/test_stats_projection.py -k claimed_rescue_after_the_week_end`
- [ ] Step 1.2: Add `test_a_verified_rescue_after_the_week_end_reads_rescued_before_the_close` beside it: the same setup, then `verify_rescue`; the week is still `locked`; both members read `rescued`; `_replayed(world, events)` equals the live rows
  - Why: task (1) "a verified rescue reads building instead of rescued until the close", research §Tests 2
  - Success: fails on the current code with `building`
  - Validation: as Step 1.1 with `-k verified_rescue_after_the_week_end`
- [ ] Step 1.3: Add `test_a_rescued_sunday_week_after_its_window_and_close_is_not_live`: continue Step 1.2's world past the window end (`missed_at + rescue_window_hours`), run the close (`finish`); `streak_state` is what the closed week gives (`building` or `milestone`, assert the exact value the fold yields), not `rescued`
  - Why: task (1) "until its rescue window ends or the week closes, whichever comes first", research §Tests 3
  - Success: passes before and after the fix (guards the other end)
  - Validation: as Step 1.1 with `-k after_its_window_and_close`
- [ ] Step 1.4: Add `test_a_mid_week_rescue_row_keeps_the_week_end_deadline`: a Monday miss claimed Tuesday, not verified (`monday_rescued`-style setup without the verify); at Thursday read `building` (not `at_risk`), at week end minus 12 h (with `lock_next`) read `at_risk`
  - Why: "Change nothing else in round 2's behaviour", research §Tests 4 and §Alternatives B
  - Success: passes before and after the fix
  - Validation: as Step 1.1 with `-k mid_week_rescue_row`

### [ ] Phase 2: F-M4 fix

<!-- parallelizable: false -->

- [ ] Step 2.1: In `services/api/cotraining/app/stats/service.py` `_owed` (lines 164-178): import `rescue_deadline` and `week_close_at` from `cotraining.domain.planning_rules` (line 66). Per locked week, build `by_id = {s.id: s for s in sessions}`; for each rescue row `r`, its window is `rescue_deadline(by_id[r.rescue_of].missed_at, self._settings)` when the original exists and has `missed_at`, else `week_end` (never raise). Compute `ready_at = week_close_at(week_end, (*deadlines, *claimed_windows))` where `claimed_windows` are the windows of rescue rows still in `_OWED`; replace the skip test with `if is_past(now, ready_at): continue`. Owed planned sessions keep `week_end`; each owed rescue row contributes `max(week_end, window)`; `owed.extend(open_deadlines)` and the `rescue_used` line are unchanged
  - Why: research §Selected Approach (F-M4); task (1) "use the rescue's own window deadline, not the week end"
  - Success: Steps 1.1 and 1.2 pass; 1.3 and 1.4 still pass; the Phase 0 baseline set still passes
  - Validation: `uv run --directory services/api pytest tests/app/test_stats_projection.py tests/app/test_stats_service.py`
- [ ] Step 2.2: Update the `_owed` docstring and the module docstring (service.py:10-19) to say: a locked week is live until the close's ready time (`week_close_at` over its open unclaimed deadlines and its claimed rescues' windows); a rescue row owes `max(week end, its window)`
  - Why: services/api/AGENTS.md "docs ship with the code"; research §Implementation impact
  - Success: the docstrings name the rule the code runs
  - Validation: (manual verification) read the diff
- [ ] Step 2.3: Update `StreakInputs`'s `owed_deadlines` sentence in `services/api/cotraining/domain/streak.py:55-62` to "the instant it stops being possible: the week end for a planned session, the later of the week end and its rescue window for a rescue row, and the window end for an open rescue deadline"
  - Why: research §Alternatives B (the docstring is the wrong sentence)
  - Success: docstring only; no code line in streak.py changes
  - Validation: `git -C C:/dev/af-wt/wp6-projections-stats-api-r3 diff -- services/api/cotraining/domain/streak.py` shows docstring lines only

### [ ] Phase 3: F-m3 tests first (red)

<!-- parallelizable: false -->

- [ ] Step 3.1: In `services/api/tests/fakes.py` `InMemoryStatsStore`, add `async def lock_replay(self) -> None` appending `"replay"` and `async def lock_projection(self) -> None` appending `"projection"` to `self.locks`, and in `services/api/cotraining/app/ports.py` `StatsStore` the two matching protocol methods with docstrings ("exclusive: the replay, before it reads the events"; "shared: every live projection writer, before the pact lock"); in `services/api/cotraining/adapters/db/stats.py` add `_LOCK_SHARED = text("SELECT pg_advisory_xact_lock_shared(hashtext(:key))")` and the two methods on key `"projections:replay"` (exclusive `_LOCK`, shared `_LOCK_SHARED`)
  - Why: research §Selected Approach (F-m3), pattern stats.py:52, :275-279, fakes.py:654-658; mypy strict requires the fake and SQL store to implement the protocol together
  - Success: `mypy` passes; nothing calls the new methods yet
  - Validation: `uv run --directory services/api mypy`
- [ ] Step 3.2: Add fake tests to `services/api/tests/app/test_stats_projection.py`: (a) `test_the_replay_locks_before_it_reads`: a reader callable that asserts `"replay" in store.locks` and that the store has not been cleared yet (facts still present) when called, then returns `list(world.event_log.rows)`; the replay's rows equal the live rows; (b) `test_the_live_hook_takes_the_projection_lock_before_the_pact`: after one mapped command, `store.locks` has `"projection"` before the first `"pact:<id>"`. Change the two existing call sites (lines 80, 250) to pass a reader callable
  - Why: research §Tests 5 and 7
  - Success: (a) and (b) fail before Phase 4 (no lock recorded; the old signature rejects a callable)
  - Validation: `uv run --directory services/api pytest tests/app/test_stats_projection.py -k "locks_before_it_reads or projection_lock_before"`
- [ ] Step 3.3: Add `test_a_live_write_during_the_replay_is_kept` to `services/api/tests/db/test_stats_events.py`: build a week (`_week(rig)`); open the replay unit as the owner login and call `replay_projections` with a reader that, after reading the events, starts a live mapped command (as `ct_api`, its own connection and `SqlUnitOfWork`, through the rig's command path) as an `asyncio` task and waits briefly (`asyncio.wait_for(..., timeout=...)` on a "fact inserted" condition, or `asyncio.sleep` on the order of 0.5 s) before returning, so the live write is interleaved between read and clear; then commit the replay and await the live task. Assert the live command's fact is in `game_facts` and `_rows(rig.db)` equals the rows of a fresh replay of the whole log. Change the two existing call sites (179-180, 313-314) to `replay_projections(uow, lambda: read_events_for_replay(uow.connection))`
  - Why: task "interleave a live write between replay's read and clear and see its test fail without the fix"; research §Tests 6
  - Success: fails before Phase 4 (the live fact commits between read and clear and is deleted, or the old signature fails); the test uses no clock but the injected one for domain time (the wait is test scheduling only, AC-X4 scan permits test code as it does today — confirm with `tools.scan`)
  - Validation: `uv run --directory services/api pytest tests/db/test_stats_events.py -k live_write_during_the_replay`

### [ ] Phase 4: F-m3 fix

<!-- parallelizable: false -->

- [ ] Step 4.1: In `services/api/cotraining/app/stats/replay.py`, change the signature to `replay_projections(uow: UnitOfWork, read_events: Callable[[], Awaitable[Iterable[StoredEvent]]]) -> ReplayCounts`; order: `await stats.lock_replay()`, `events = await read_events()`, `await stats.clear()`, the existing loop and rebuilds unchanged. Rewrite the docstring: the exclusive lock comes first, the live hook takes it shared, so no live fact commits between read and clear; the lock waits (no timeout) and a live command waits with it
  - Why: research §Selected Approach (F-m3); task (2)
  - Success: Steps 3.2(a) and 3.3 pass
  - Validation: `uv run --directory services/api pytest tests/app/test_stats_projection.py tests/db/test_stats_events.py`
- [ ] Step 4.2: In `services/api/cotraining/app/stats/projector.py` `apply_event` (line 127), call `await stats.lock_projection()` before `lock_pact` — after `fact_for` returns a fact, so an unmapped or factless event takes no lock
  - Why: research §Selected Approach (F-m3), lock order replay-or-shared, then pact, then user
  - Success: Step 3.2(b) passes; Step 3.3 passes
  - Validation: as Step 4.1
- [ ] Step 4.3: Update the `read_events_for_replay` docstring and the module docstring in `services/api/cotraining/adapters/db/stats.py` (lines 11, 373) to name the replay lock and say the reader runs only under it
  - Why: docs ship with the code
  - Success: docstrings updated
  - Validation: (manual verification) read the diff

### [ ] Phase 5: Docs

<!-- parallelizable: false -->

- [ ] Step 5.1: In `services/api/AGENTS.md` line 94 ("Stats and projections"): replace the live-week sentence with the close-ready rule (a locked week is live until `week_close_at` over its open unclaimed deadlines and its claimed rescues' windows; a rescue row owes the later of the week end and its window) and add the replay rule: `replay_projections(uow, read_events)` takes the exclusive advisory lock `projections:replay` before it reads, the live hook takes it shared before the pact lock, lock order is replay lock, pact, user; a future replay entrypoint needs no stop-the-writers step; the lock has no timeout
  - Why: task (2) "document the rule in services/api/AGENTS.md"; research §Evidence AGENTS.md:94
  - Success: both rules in the paragraph
  - Validation: `grep -n "projections:replay" services/api/AGENTS.md`
- [ ] Step 5.2: Append items 20 (F-M4: live until the close's ready time; `max(week_end, window)` for a rescue row; a rescue row owed past its window reads `building` until the close) and 21 (F-m3: one shared/exclusive advisory lock, reader callable, lock order) to the slice's own section in `docs/DECISIONS.md` (heading at line 576), and nothing else in that file
  - Why: file ownership "the slice's own W7 decisions section"; research §Conventions Observed
  - Success: `git diff -- docs/DECISIONS.md` touches only that section
  - Validation: `git -C C:/dev/af-wt/wp6-projections-stats-api-r3 diff -- docs/DECISIONS.md`

### [ ] Phase 6: Validation and negative controls

<!-- parallelizable: false -->

- [ ] Step 6.1: Regenerate contracts and confirm no shape change: `npm run generate -w @cotraining/contracts`, then `git diff --stat -- packages/contracts` shows nothing new beyond round 2's staged diff
  - Why: file ownership "packages/contracts generated"; research §Implementation impact
  - Success: no new diff
  - Validation: the two commands above
- [ ] Step 6.2: F-M4 negative control: first stage the round 3 edits (`git -C <worktree> add` of the files above; no commit), so `git checkout --` restores them. Then edit `_owed` in service.py back to round 2's body (the skip test `if is_past(now, week_end) and not open_deadlines: continue` and `week_end` for every owed row), confirm with `git diff -- services/api/cotraining/app/stats/service.py` that the revert applied, run Steps 1.1 and 1.2: see `building` where `at_risk`, then `rescued`, are expected; restore with `git checkout -- services/api/cotraining/app/stats/service.py` and re-run them green. Record both outputs in the changes log
  - Why: task's negative control; research §Tests negative control
  - Success: red with `building` (twice), then green
  - Validation: `uv run --directory services/api pytest tests/app/test_stats_projection.py -k "after_the_week_end"`
- [ ] Step 6.3: F-m3 negative control: in the same way, revert replay.py to its round 2 order with only the signature kept (or remove the `lock_replay()` call), confirm the edit applied, run Step 3.3's test: it fails (the live fact is missing); also remove only `lock_projection()` from `apply_event` and see it fail; restore with `git checkout --` of the touched file (the round 3 edits are staged in Step 6.2, so it restores them) and re-run green
  - Why: task "interleave a live write between replay's read and clear and see its test fail without the fix; restore with git checkout --"
  - Success: red, then green, both recorded
  - Validation: `uv run --directory services/api pytest tests/db/test_stats_events.py -k live_write_during_the_replay`
- [ ] Step 6.4: Re-run round 2's negative controls as round 2's changes log (`.rpi-tracking/changes/2026-12-27/wp6-projections-stats-api-r2-changes.md`) records them, each red then green, restored with `git checkout --`
  - Why: task "re-run round 2's negative controls"
  - Success: every one red before restore, green after; listed in the changes log
  - Validation: the commands that changes log names
- [ ] Step 6.5: Stage the slice (`git -C <worktree> add` of the files above, no commit) and run `node scripts/check.mjs --full`
  - Why: task Verification "exits 0 with the slice staged"
  - Success: exit 0 (secret scan, ruff, format, mypy, pytest, scan, contracts, mobile checks, compose smoke)
  - Validation: `node scripts/check.mjs --full`
- [ ] Step 6.6: Fix minor issues inline (lint, formatting, obvious type errors) and re-run Step 6.5
- [ ] Step 6.7: For anything beyond minor: stop, document in the changes log, hand back to Review

## Success Criteria

### Automated (scriptable — Implement runs the command)

- A claimed Sunday rescue after the week end reads `at_risk` for both members — Command: `uv run --directory services/api pytest tests/app/test_stats_projection.py -k claimed_rescue_after_the_week_end` — Traces to: task (1), AC-6.7
- A verified Sunday rescue reads `rescued` while the week is locked, and replays equal — Command: `... -k verified_rescue_after_the_week_end` — Traces to: task (1)
- Mid-week rescue and closed-week behaviour unchanged — Command: `... -k "mid_week_rescue_row or after_its_window_and_close"` plus the full round 2 stats suites — Traces to: "change nothing else"
- The replay locks before reading; the hook takes the shared lock before the pact lock — Command: `... -k "locks_before_it_reads or projection_lock_before"` — Traces to: task (2)
- A live write interleaved between the replay's read and clear survives — Command: `uv run --directory services/api pytest tests/db/test_stats_events.py -k live_write_during_the_replay` — Traces to: task (2)
- Both negative controls and round 2's go red then green — Command: Steps 6.2-6.4 — Traces to: task Verification
- The whole check passes with the slice staged — Command: `node scripts/check.mjs --full` — Traces to: task Verification
- Contracts unchanged — Command: `npm run generate -w @cotraining/contracts` then `git diff --stat -- packages/contracts` — Traces to: file ownership

### Manual (requires human verification — Review surfaces, Implement does not fake-pass)

- AGENTS.md and the DECISIONS items state the rules the code runs — How to verify: read services/api/AGENTS.md line 94 and the slice's DECISIONS items 20-21 against service.py `_owed` and replay.py — Traces to: task (2), docs ship with code
- The diff touches only the files listed, nothing under `apps/` or `infra/` — How to verify: `git -C <worktree> diff --cached --stat` against round 2's staged set — Traces to: file ownership

## Testing

Characterisation first: Phase 0 records round 2's stats suites green. Then each fix is test-first: Phase 1 adds two red F-M4 tests and two guards that pass before and after; Phase 3 adds red F-m3 tests in the fakes and against Postgres. Suites: `tests/app/test_stats_projection.py`, `tests/app/test_stats_service.py`, `tests/db/test_stats_events.py`, then the whole `check.mjs --full`. Negative controls: Steps 6.2 (F-M4), 6.3 (F-m3, both the exclusive and the shared call), 6.4 (round 2's), each confirming the revert actually changed the file before reading the red.

Why it was not caught: N/A - task kind is new; for the record, round 2's `rescued_week` helper verifies and closes in one call, so no test read the state between claim, verify and close (stats_support.py:173-199), and no test interleaved a writer with the replay.

## Falsifiable Verification

- A claimed Sunday rescue at week end plus 9 h makes `streak_state` `at_risk`. Fails when: the test reports `building` (or any value other than `at_risk`) for either member
- A verified Sunday rescue before the close makes `streak_state` `rescued`. Fails when: the test reports `building` while the week status is still `locked`
- After the window ends and the close runs, the week is no longer live. Fails when: `streak_state` still reads `rescued` or `at_risk` from that week after `finish`
- A mid-week rescue row keeps round 2's week-end deadline. Fails when: Thursday reads `at_risk`, or week end minus 12 h reads anything but `at_risk`
- The replay takes its lock before reading. Fails when: the reader callable's assertion `"replay" in store.locks` raises, or `clear` ran before the reader
- A live write interleaved during the replay survives. Fails when: the live command's fact is absent from `game_facts`, or the rows differ from a fresh full replay
- The negative controls bite. Fails when: reverting the `_owed` change or removing either lock call leaves the corresponding test green
- The slice passes the repo's whole check. Fails when: `node scripts/check.mjs --full` exits non-zero

## Bug Class and Guard

N/A - task kind is new (STAGE-INPUT `taskKind`). The repo's `Repeat threshold: 3` (CLAUDE.md:85) applies to bug plans; each fix here ships with its own failing-first test, which is the instance guard.

## Risks

- The database interleaving test is timing-dependent and could flake — Mitigation: wait on an observable condition (the live task blocked on the lock: `pg_locks` row with `granted = false` for the advisory key, read from a third connection) rather than a fixed sleep where possible; keep the wait bounded; run the test five times in a row before staging
- Deadlock between the hook and the replay — Mitigation: one lock order everywhere (replay lock, pact, user); the hook takes the shared lock before `lock_pact`; the replay takes the exclusive lock before anything
- The live hook now waits during a replay — Mitigation: accepted and documented (no production replay entrypoint today, DECISIONS item 7); shared mode costs nothing against other live commands
- `_owed` change shifts a round 2 expectation — Mitigation: `max(week_end, window)` keeps mid-week deadlines; Phase 0 baseline and Step 1.4 catch a shift
- A rescue row whose original is missing or has no `missed_at` — Mitigation: fall back to `week_end`, never raise (research underspecification sweep)
- A negative-control revert that silently no-ops — Mitigation: check `git diff` after each revert before reading the red

## Open Decisions (resolve before implementing)

- A rescue row still owed after its window ends (verified late, or left `due`) reads `building` from the window end until the close — Recommended: as the task states ("window ends or the week closes, whichever comes first"); assumption taken. Impact if deferred: none for this round; David can ask for "live until the close" later (Alternative A)
- A rescue row's owed deadline is `max(week_end, window)`, not the window alone — Recommended: `max`, to keep mid-week behaviour; DECISIONS item 20. Impact if deferred: none
- Replay API `replay_projections(uow, read_events)` with a reader callable — Recommended: the new signature; there is no production caller (DECISIONS item 7), only four test call sites. Impact if deferred: none
- The replay lock has no timeout — Recommended: none, documented in AGENTS.md. Impact if deferred: a hosted replay entrypoint revisits it

## Out of Scope

- Any replay entrypoint or runbook — Reason: DECISIONS slice item 7; not asked
- `week_rescue_counts`, the week close and the rescue API — Reason: wp5 code; F-M4 mirrors the close and does not change it
- RT7 (recap row for a member who left), RT18 (incremental fold in the hook) — Reason: round 2 notes, not in the task
- Migration 0008 and its downgrade — Reason: advisory locks hold no table; no schema change
- `apps/`, `infra/` — Reason: file ownership forbids them
- Money columns of `forfeit_entries` — Reason: E6-4, AC-X12
