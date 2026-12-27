<!-- markdownlint-disable-file -->
<!-- skill: rpi-research 1.1.0 | e8878b30dd5a | workflow: wf-wave run wf-wave-wp6-projections-stats-api-r3 | agent: research:wp6-projections-stats-api-r3 -->
# Research: wp6-projections-stats-api-r3 (round 3: F-M4 claimed rescue after the week end, F-m3 replay against live writers)

**Commit:** 40c4f6c9d6f2a44547f1c0fa1fceffe6b0e02f84
**Branch:** run/wp6-projections-stats-api-r3
**Repo:** cotraining (worktree C:/dev/af-wt/wp6-projections-stats-api-r3; round 2's staged diff is applied, so citations below are to the worktree files, not to the commit alone)
**Date:** 2026-12-27

Round 2 of wp6-projections-stats-api ended Needs Rework with two open findings (.rpi-tracking/reviews/2026-12-27/wp6-projections-stats-api-r2-review.md). This research confirms each against the code and picks the smallest fix for each. No code was written. Postgres was not started in this stage, so nothing below is a test run: every claim is a code citation, and the lead probe for F-M4 is the review's own (Validation Re-run).

## Scope and Success Criteria

- Scope in: (1) F-M4, `StatsService._owed` for a locked week past its end whose Sunday miss has a rescue row; (2) F-m3, the replay's read, clear and lock order, and the rule written in `services/api/AGENTS.md`. Files: `services/api/` (app, adapters, tests, AGENTS.md), `packages/contracts` only if regenerated (no API shape changes, so expected unchanged), the slice's own W7 section in `docs/DECISIONS.md`.
- Scope out: everything else in round 2's behaviour; `apps/`, `infra/`; any entrypoint for the replay (DECISIONS item 7); money columns; wiring pact completion; RT7, RT18 notes.
- Assumptions:
  1. STAGE-INPUT `taskKind` is `new`; it is authoritative. The work is in fact two fixes of shipped code, so the premises are confirmed below and not marked N/A.
  2. A window deadline for a rescue row is the original miss's `missed_at` plus `rescue_window_hours`, the same value `week_rescue_counts` uses for an unclaimed miss (`planning_rules.py:213-215`).
  3. Nobody can be asked: the open choices are recorded below with a recommendation and the plan takes the recommendation.
  4. Postgres on localhost is available to the implementer (CLAUDE.md `scripts/check.mjs --full` runs the db tests); this stage did not start it.
- Success criteria for this research:
  - The planner can write both fixes and their tests without re-reading the review.
  - Each fix is supported by cited code, and each negative control is named.

### Start Gates

- Already shipped: NO - `node scripts/already-shipped.mjs --slug wp6-projections-stats-api-r3 --term replay_projections --term _owed --term wp6-projections-stats-api --repo <worktree>` exited 1 with 36 hits. Dispositions: the pickaxe hits fb5aad7 (`_owed` in the W3 close, unrelated name), 4ff209f (wp5 mobile), ec209be (wp5-rescue-api-r2, related: it made the close wait for the rescue window, which F-M4 mirrors); commit 9a0a9e6 (W7c union review log, related); every worktree-file hit is round 1 or round 2 of this same slice (C:/dev/af-wt/wp6-projections-stats-api-r2) or a plan or research file that names the slice, so related and not the same change. No hit holds an advisory replay lock or a rescue-window live-week rule; a grep of the worktree for `lock_replay` and `replay_lock` is empty.
- Task kind: new - STAGE-INPUT `taskKind`. The task text calls it round 3 of an existing slice; the two fixes change shipped code.
- Premise: CONFIRMED - four claims, each cited. (a) `_owed` skips a past-end week with no open deadline: service.py:170-171. (b) `week_rescue_counts` leaves out every miss that has a rescue row: rescue.py:152-156, so a claimed miss gives no deadline. (c) A rescue row's owed deadline is the week end: service.py:172-176. (d) The close waits for a non-terminal rescue row: tick.py:394-395. (e) The replay clears at replay.py:40 and locks at replay.py:54-55, and the caller reads first (stats.py:373, test_stats_events.py:179-180). The only claim not re-run here is the review's lead probe (at_risk at week end plus 1 h, building after a claim at plus 9 h, building after a verified rescue before the close); its three states follow from (a) to (c) by reading `streak_state` (streak.py:71-90) and are not re-run.

## Research Questions

1. Why does a claimed Sunday rescue read `building`, and what rule makes it `at_risk` then `rescued` (AC-6.7, AC-5.6)?
2. What rule keeps the week live, matching main's week close?
3. What does the fix do to round 2's other streak_state tests, and what negative control proves it?
4. Where does the replay read, clear and lock, and what makes it safe beside live writers?
5. What is the smallest change to the port, the SQL store, the fake and the replay's callers?
6. Which tests prove F-m3, and what is the negative control?

## Selected Approach

**F-M4: a locked week is live until the close's own ready time, and a rescue row's owed deadline is its window.** In `_owed`, replace the skip test with the close rule: `ready_at = week_close_at(week_end, [open unclaimed deadlines] + [window deadline of each claimed rescue row])`, and keep the week live while `not is_past(now, ready_at)`. A rescue row owed (`due`, `live`, `disputed`) contributes `max(week_end, window_deadline)` as its owed deadline, in place of `week_end`. The window deadline is looked up as `rescue_deadline(original.missed_at, settings)` where `original` is the row of `rescue.rescue_of` in `sessions`. `rescue_used` stays "a planned session of a live week now `rescued`", so a verified rescue reads `rescued` until the window ends or the week closes (a closed week is no longer `locked`, so the loop never reads it).

**F-m3: one advisory lock the live hook takes shared and the replay takes exclusive, taken before the replay reads.** Add one pair to `StatsStore`: a shared lock the projection hook takes first, and an exclusive lock the replay takes first. Both are `pg_advisory_xact_lock` variants on one fixed key, so they need no table privilege and end with the transaction, like the existing locks. The replay becomes `replay_projections(uow, read_events)`: it takes the exclusive lock, then calls `read_events()` (a callable the caller supplies, since the app layer cannot import the SQL reader), then clears and rebuilds. Lock order everywhere: replay-or-shared lock, then pact, then user, so no deadlock between the hook and the replay. Document the rule in the replay docstring and in `services/api/AGENTS.md` "Stats and projections".

**Rationale:** F-M4: the close waits until `week_close_at(week_end, rescue_deadlines)` (planning_rules.py:218-223; week_close.py:94-96), and `_owed` should end its wait at the same instant, which today it does only for unclaimed misses. Using `max(week_end, window)` for a rescue row's deadline fixes the Sunday case and leaves the mid-week case as round 2 left it (week end), so round 2's tests keep their expected values. F-m3: the race has two parts, the read before the clear and the clear before any lock (replay.py:40 versus replay.py:55). Locking before the read closes both, because any live command whose hook already ran has committed or is waited for, and any that has not run its hook inserts its fact after the replay commits. A per-pact lock cannot do it: the pacts to lock are known only from the events being read, and a first event of a new pact would slip past.

**Pattern reference:** `_LOCK` and `lock_pact` at services/api/cotraining/adapters/db/stats.py:52 and :275-279 (advisory transaction locks by derived key); the fake's recorded `locks` list at tests/fakes.py:654-658; the close's rule at services/api/cotraining/app/checkin/tick.py:394-395 and domain/week_close.py:94-96.

**Implementation impact (preview, not a plan):**

- services/api/cotraining/app/stats/service.py: `_owed` (lines 146-179): the live test, the rescue row's deadline, an import of `rescue_deadline` and `week_close_at` from `cotraining.domain.planning_rules`, and the `_CurrentWeek` and `StreakInputs` docstring ("the earlier of the week end and that item's rescue window", domain/streak.py:55-62) so it says what is read.
- services/api/cotraining/app/ports.py (StatsStore, line 770 on): two lock methods.
- services/api/cotraining/adapters/db/stats.py: the two locks (`pg_advisory_xact_lock_shared` and `pg_advisory_xact_lock` on one key), and `read_events_for_replay` unchanged except its docstring.
- services/api/cotraining/app/stats/projector.py: `apply_event` takes the shared lock before `lock_pact` (line 127); `rebuild_pact` and `rebuild_user` are untouched.
- services/api/cotraining/app/stats/replay.py: the new signature and order.
- services/api/tests/fakes.py: the fake store records both locks in its `locks` list.
- Tests (each fails before the fix): see Evidence, "Tests". The ten call sites of `replay_projections(uow, events)` in tests/app/test_stats_projection.py (lines 76-80, 246-250) and tests/db/test_stats_events.py (lines 178-180, 312-315) change with the signature.
- services/api/AGENTS.md ("Stats and projections", line 94): the replay rule and the live-week rule; docs/DECISIONS.md: the slice's own section, two items.
- Not changed: API shapes, so `packages/contracts` stays as generated (the implementer re-runs the generator and expects no diff); the migration 0008 (the advisory lock holds no table).

## Evidence

### Codebase

- services/api/cotraining/app/stats/service.py:164-178 — `_owed` walks every locked week oldest first. Line 168 gets `deadlines` from `week_rescue_counts`; line 169 keeps the unpassed ones; line 170-171 skips the week when `is_past(now, week_end)` and none is open. Lines 172-176 give every owed planned session and every owed rescue row the same deadline, `week_end`. Line 178 reads `rescue_used` from planned sessions with status `rescued`.
- services/api/cotraining/app/checkin/rescue.py:152-158 — `claimed = {r.rescue_of for r in rescues}`; a miss is in the deadline list only when `s.id not in claimed`. A claimed Sunday miss therefore leaves the list at the claim, which is why the week drops out of `_owed`.
- services/api/cotraining/app/checkin/rescue.py:111-117 — a rescue row is created `due` at the claim, with `rescue_of=missed.id`, `slot_start_at=now`; it has no deadline of its own.
- services/api/cotraining/app/checkin/rescue.py:62-93 and cotraining/domain/rescue.py:42-48 — the window bounds the claim (`planned_session.decide` with `Rescue(at=now)`), not the rescue's completion; `rescued_state` judges the original at the claim time (rescue.py:123-135).
- services/api/cotraining/app/checkin/tick.py:394-395 — the close refuses `sessions_open` while any planned session or rescue row is not terminal. domain/week_close.py:94-96 and domain/planning_rules.py:218-223 — the close is ready at `max(week_end, every open rescue deadline)`. So a week with a claimed, unfinished rescue stays `locked` past its window until the rescue is terminal.
- services/api/cotraining/domain/planning_rules.py:213-215 — `rescue_deadline(missed_at, settings)` is `missed_at + rescue_window_hours` (24 in settings.py:59).
- services/api/cotraining/domain/streak.py:55-62 and :71-90 — `streak_state` is `at_risk` when any owed deadline is within `streak_risk_hours` (24, settings.py:82) and not passed; else `rescued` when `rescue_used_this_week`; else `building`. A deadline already passed (a rescue row's `week_end`) can never fire `at_risk` (streak.py:71-73), which is the second half of F-M4.
- services/api/tests/app/stats_support.py:173-199 — `rescued_week` verifies the rescue and closes in one function, so no test reads the state between the claim, the verify and the close (the gap F-M4 slipped through). Helpers to reuse: `locked_week_days`, `verify_all_but`, `beat`, `verify_rescue`, `finish`, `missed_at_day_end`, `monday_rescued` (stats_support.py:160-225), `world.at`, `world.week_end`, `lock_next` (tests/app/test_stats_projection.py:416-478 use it).
- services/api/cotraining/app/stats/replay.py:35-59 — the order is: `stats.clear()` (line 40), the loop over the events passed in, then `lock_pact` per pact at the rebuild (line 55) and `rebuild_user` (which locks the user, projector.py:111). The events were read before the call: adapters/db/stats.py:373-394 (`read_events_for_replay(connection)`), called at tests/db/test_stats_events.py:179 and :313 before `replay_projections`.
- services/api/cotraining/app/stats/projector.py:121-133 — the live hook: `fact_for`, `lock_pact(fact.pact_id)`, `insert_fact`, rebuild; `project` at :136-147 calls it inside the command's transaction after the event append. The fact insert is therefore after the pact lock, and the event row is committed with the fact.
- services/api/cotraining/adapters/db/stats.py:52 (`_LOCK = SELECT pg_advisory_xact_lock(hashtext(:key))`), :275-279 (`lock_pact` and `lock_user` pass `pact:<id>` and `user:<id>`), :368-370 (`clear` runs the `_CLEAR` deletes). services/api/tests/fakes.py:654-658 — the fake records `pact:<id>` and `user:<id>` in `locks`; :744-747 `clear` empties the three dicts.
- services/api/cotraining/app/ports.py:770-790 — the `StatsStore` protocol documents the locks; a new lock method is a protocol addition and the fake and SQL store both implement it (mypy strict will flag a missing one).
- services/api/AGENTS.md:94 — the one "Stats and projections" paragraph holds both rules to update: "`streak_state` reads every live week ..." and "The replay ... runs as the owner or admin login in one `SqlUnitOfWork` it commits".
- Postgres semantics (verified from the PostgreSQL docs, 2026-12-27): `pg_advisory_xact_lock_shared` conflicts with `pg_advisory_xact_lock` on the same key and not with another shared lock; both end at transaction end. https://www.postgresql.org/docs/current/functions-admin.html#FUNCTIONS-ADVISORY-LOCKS (knowledge of the documented behaviour; the page was not fetched in this stage, so the implementer confirms it in the db test, which exercises the wait).

### Why the race is real, and why the exclusive-first order closes it

Cases on the live command L (event append, then hook) against the replay R (exclusive lock, read, clear, rebuild, commit):

1. L's hook took the shared lock before R asks: R waits until L commits, then reads L's event and fact. Safe.
2. R holds the lock before L's hook: L's hook waits at the shared lock (its event is appended but uncommitted, so R's read does not see it). R commits; L then inserts its fact and rebuilds the pact over all facts. Safe.
3. L committed before R asks: R reads it. Safe.

Without the lock (today), L can commit between R's read and R's clear: R's clear deletes L's fact and R never rebuilds it (F-m3).

### Conventions Observed

- Advisory transaction locks by a text key, no table privilege: stats.py:52, :275-279.
- Fakes record locks in a list, tests assert order: tests/fakes.py:654-658.
- One negative control per fix, restored with `git checkout --` (CLAUDE.md of the repo, and the task).
- A streak-state test that reads near a week's end locks the next week first (`lock_next`) as production does: AGENTS.md:94, test_stats_projection.py:434-478.
- The slice's own DECISIONS section holds items 1 to 19 and the round 2 paragraph; round 3 appends items 20 and 21 there only (docs/DECISIONS.md, heading "W7 decisions (slice wp6-projections-stats-api, 2026-12-27)", line 576).

### Tests (each must fail before its fix)

F-M4, fakes, tests/app/test_stats_projection.py:
1. `test_a_claimed_rescue_after_the_week_end_reads_at_risk`: Sunday miss at the week end (`beat`), `lock_next`, claim at week end plus 9 h; read both members: `at_risk` (the window ends at missed_at plus 24 h, within 24 h). Fails on the current `_owed` (reads `building`).
2. `test_a_verified_rescue_after_the_week_end_reads_rescued_before_the_close`: the same, then `verify_rescue`; the original is `rescued`, the week is still `locked`, read `rescued`, replayed equal. Fails on the current `_owed`.
3. After the window ends with the rescue verified and the close run: `building` or `milestone` as the close gives (the week is closed, no longer live). Guards the other end.
4. A mid-week rescue row (Monday miss, claimed Tuesday, not yet verified) reads as round 2 read it: owed deadline `max(week_end, window)` is the week end, so no `at_risk` before the last 24 h. Guards "change nothing else".
Negative control: revert `_owed` to the round 2 file (`git checkout --` of service.py) and see tests 1 and 2 fail with `building` (at_risk expected, then rescued), as the task says.

F-m3:
5. Fakes, tests/app/test_stats_projection.py: the replay's reader is a callable that asserts the store holds the exclusive lock when it is called (the fake records `replay` in `locks` before), and the replay calls `clear` after it. Fails if the read comes first.
6. Database, tests/db/test_stats_events.py: the replay unit takes the lock and reads, then a live command (as ct_api, another connection) is started as a task and shown waiting; the replay clears, rebuilds and commits; the live command then commits; the rows equal the live rows of a fresh replay of the whole log, and the live fact is present. Without the lock the live fact commits between the replay's read and clear and is gone: the test fails. Negative control: remove the exclusive lock call from `replay_projections` (or the shared call from `apply_event`) and see test 6 fail; restore with `git checkout --`.
7. Fakes: the hook takes the shared lock before `pact:<id>` (assert order in `locks`).

## Alternatives Evaluated

### Alternative A (F-M4): keep a locked week live until it closes

- Summary: skip no locked week; the week is live until its status leaves `locked`. This is the review's "simplest rule".
- Pros: no window arithmetic; one line.
- Cons: the close waits for terminal rows, so a rescue row left owed or an auto-approve wait keeps the week live for a long time, and a future round that lets a closed week wait for something else changes the state. It also reads the task's rule differently: the task asks for the rescue's window, "whichever comes first" with the close.
- Rejected because: the task text names the rescue's own window deadline, and `week_close_ready_at` is the one definition of "when the close may run" that main has (week_close.py:94-96); mirroring it adds no second rule.

### Alternative B (F-M4): the rescue row's deadline is `window_deadline` alone

- Summary: owed deadline of a rescue row is `rescue_deadline(original.missed_at)`, with no `max` against the week end.
- Pros: reads the task text literally for every rescue row.
- Cons: for a mid-week miss the window ends before the week end, so a rescue row left owed would drop out of `at_risk` earlier than round 2 has it (the week end), a behaviour change nobody asked for.
- Rejected because: "change nothing else in round 2's behaviour". `max(week_end, window)` equals the window for the Sunday case and the week end mid-week. The domain docstring "the earlier of the week end and that item's rescue window" (streak.py:55-62) is the sentence that is wrong, and the plan corrects it.

### Alternative C (F-m3): document only, writers must be stopped

- Summary: write the rule in the docstring and AGENTS.md; no lock.
- Pros: no port change.
- Cons: the task and the review (RT23) both prefer a lock; the review calls it acceptable only when the replay has no entrypoint, which a hosted replay will have.
- Rejected because: the task says "take the locks (or one advisory lock that live writers also take) before reading, or otherwise make replay safe", and a documented rule alone leaves the race.

### Alternative D (F-m3): take every pact's lock before reading

- Summary: select the distinct `pact_id`s of `domain_events`, lock them in order, then read.
- Pros: no change to the hook.
- Cons: a pact created after the select slips through; N locks for N pacts, with the deadlock risk the review names against many pacts and users; a second pass for each user's lock.
- Rejected because: it is incomplete (the new-pact case) and costs more than one lock. The shared and exclusive pair is complete and has one key.

### Alternative E (F-m3): one exclusive advisory lock for the hook and the replay

- Summary: the hook takes the same lock exclusively.
- Pros: simplest; no `_shared` variant.
- Cons: every live projecting command serialises behind every other, across all pacts.
- Rejected because: the shared mode costs the live path nothing against other live commands, and the pact lock already serialises the same-pact case.

## Open Decisions for the User

None block the plan. Recorded with the choice the plan takes:

- A rescue row still owed after its window ends (verified late, or left `due`) — the week reads `building` from the window end until the close, because the task asks for the week to stay current "until its rescue window ends or the week closes, whichever comes first". Option 2: stay live until the close (Alternative A). Recommendation: option 1, as the task states; revisit only if David wants `rescued` to hold until the close. Reference: review F-M4 recommendation, which offers both.
- A rescue row's owed deadline `max(week_end, window)` rather than the window alone (Alternative B) — the plan takes `max` to leave mid-week behaviour as it is. Recommendation: `max`; one line in the slice's DECISIONS section (item 20).
- Replay API: `replay_projections(uow, read_events)` takes a reader callable, so the lock precedes the read; the ten test call sites change. Option 2: keep the signature and add a second function. Recommendation: the new signature; there is no production caller (DECISIONS item 7), so the change touches tests only.
- A future entrypoint for the replay must still run with the live hook's lock; no operational "stop the writers" step is then needed, and the AGENTS.md rule says so. Nothing for David to decide today.

Underspecification sweep (seven axes): edge cases (a rescue row whose original is not in `sessions`: it cannot be, `rescue_of` is in the same week, rescue.py:111-117; handle a missing row by falling back to the week end, never raise); error handling (the replay lock waits, and a blocked live command waits with it; no timeout is added, noted in AGENTS.md); integration points (HTTP routes read `streak_state` through `StatsService`, unchanged; the contract does not change); scope boundaries (RT7, RT18, and the 0008 downgrade untouched); backward compatibility (no schema, no new table, no revision); performance (one extra `rescue_sessions` read already in the loop; one advisory lock per mapped command, shared); design preferences (none stated).

## Potential Next Research

- A rescue row left owed past its window and the week still locked (reads `building`) — Reason: the task accepts it; a product decision on what the pair should see. Reference: review F-M4, `tick.py:394-395`.
- The replay's entrypoint and runbook (hosted replay) — Reason: with the lock, no stop-the-writers step is needed, but nothing yet runs it. Reference: DECISIONS slice item 7.
- Incremental fold in the projection hook (RT18) and a recap row for a member who left (RT7) — Reason: notes of round 2, out of scope here.
