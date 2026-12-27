<!-- markdownlint-disable-file -->
<!-- skill: rpi-implement 1.0.4 | fc18a1a671ed | workflow: wf-wave run wf-wave-wp6-projections-stats-api-r3 | agent: implement:wp6-projections-stats-api-r3 -->
# Changes: wp6-projections-stats-api-r3 (F-M4 claimed rescue after the week end, F-m3 replay against live writers)

**Related plan:** `.rpi-tracking/plans/2026-12-27/wp6-projections-stats-api-r3-plan.md`
**Research:** `.rpi-tracking/research/2026-12-27/wp6-projections-stats-api-r3-research.md`
**Implementation date:** 2026-12-27
**Cadence:** run-to-handoff (unattended, `/wf-wave` stage `implement`; nobody could be asked)
**Worktree:** `C:/dev/af-wt/wp6-projections-stats-api-r3` (repository cotraining, branch `run/wp6-projections-stats-api-r3`, base `main` 40c4f6c with round 2's diff staged)

## Summary

Round 3 fixes the two findings round 2's review left open, each test first. **F-M4:** `StatsService._owed` now keeps a locked week live until the close's own ready time, `week_close_at(week end, open unclaimed rescue deadlines + each rescue row's window)`. A rescue row still owed now owes the later of the week end and its window (`rescue_deadline` of the original's `missed_at`). A Sunday rescue claimed after the week end now reads `at_risk`. Once verified, it reads `rescued` until its window ends or the week closes. Mid-week rescue rows keep round 2's week-end deadline. **F-m3:** `replay_projections(uow, read_events)` takes an exclusive advisory transaction lock on `projections:replay` before it calls its reader in the same transaction, then clears and rebuilds. The live hook (`apply_event`) takes the same key shared before the pact lock. A live command that projects during a replay therefore waits for it, and no fact commits between the replay's read and its clear. The rule is in `services/api/AGENTS.md` and in DECISIONS slice items 20 and 21. There is no schema change, no API shape change (contracts regenerate unchanged) and nothing under `apps/` or `infra/`.

## Changes

### Added

- `services/api/tests/app/test_stats_projection.py`: the F-M4 tests `test_a_claimed_rescue_after_the_week_end_reads_at_risk` and `test_a_verified_rescue_after_the_week_end_reads_rescued_before_the_close`, which were red before the fix. The guards `test_a_rescued_sunday_week_after_its_window_and_close_is_not_live` and `test_a_mid_week_rescue_row_keeps_the_week_end_deadline` pass before and after the fix. The helper `_sunday_claimed` sets them up. The F-m3 fake tests are `test_the_replay_locks_before_it_reads` and `test_the_live_hook_takes_the_projection_lock_before_the_pact`. `_reading(events)` is the reader the replay now takes.
- `services/api/tests/db/test_stats_events.py`: `test_a_live_write_during_the_replay_is_kept`. A mapped live command (B approves, as `ct_api`) is started inside the replay's reader, between the read and the clear. `_committed_or_blocked` waits, bounded, until that command has committed or a connection waits on an advisory lock (`pg_locks`). The test then asserts that the live fact survived, that the command was `blocked`, and that the rows equal a fresh replay of the whole log.

### Modified

- `services/api/cotraining/app/stats/service.py`: `_owed` computes a window per rescue row and skips a week only once `is_past(now, week_close_at(...))`. A rescue row still owed contributes `max(week_end, window)`. Imports `rescue_deadline` and `week_close_at`. The module docstring and the `_owed` docstring state the rule.
- `services/api/cotraining/domain/streak.py`: the `StreakInputs` docstring only (the `owed_deadlines` sentence now says what is supplied). No code line changed.
- `services/api/cotraining/app/ports.py`: `StatsStore.lock_replay` (exclusive) and `StatsStore.lock_projection` (shared), with docstrings.
- `services/api/cotraining/adapters/db/stats.py`: adds `_LOCK_SHARED` (`pg_advisory_xact_lock_shared`), the key `_REPLAY_KEY = "projections:replay"` and the two lock methods. The module docstring and the `read_events_for_replay` docstring name the lock.
- `services/api/cotraining/app/stats/replay.py`: the signature is now `replay_projections(uow, read_events: Callable[[], Awaitable[Iterable[StoredEvent]]])`. The order is `lock_replay`, then `read_events()`, then `clear`. The loop and rebuilds are unchanged. The docstring states the live-writer rule and the lock order.
- `services/api/cotraining/app/stats/projector.py`: `apply_event` takes `lock_projection()` before `lock_pact`, after `fact_for` returned a fact. An unmapped or factless event takes no lock.
- `services/api/tests/fakes.py`: `InMemoryStatsStore.lock_replay` and `lock_projection` record `"replay"` and `"projection"` in `locks`.
- `services/api/tests/app/test_stats_projection.py`: the two existing replay call sites (`_replayed` and `test_the_replay_clears_what_was_there`) pass a reader. Adds imports for `uuid`, `Awaitable`, `Callable` and `verify_rescue`.
- `services/api/tests/db/test_stats_events.py`: the two existing replay call sites pass `lambda: read_events_for_replay(uow.connection)`. The module docstring names the new test.
- `services/api/AGENTS.md`: the "Stats and projections" paragraph now gives the live-week rule (the close's ready time; a rescue row owes the later of the week end and its window) and the replay lock rule (the exclusive and shared lock on `projections:replay`, lock order, the reader runs in the replay's transaction, no timeout, a new projection writer takes `lock_projection` first).
- `docs/DECISIONS.md`: a "Round 3" paragraph and items 20 (F-M4) and 21 (F-m3) are appended to the slice's own section "W7 decisions (slice wp6-projections-stats-api, 2026-12-27)". Nothing else in the file changed.

### Removed

- None.

## Validation

### Phase 0: Install and baseline

- `uv sync --project services/api && npm ci`: pass.
- Baseline, round 2 as staged: `uv run pytest tests/app/test_stats_projection.py tests/app/test_stats_service.py tests/db/test_stats_events.py` gave **41 passed**.
  - The first two runs used the shared compose Postgres (127.0.0.1:4711, which this stage had started). They gave 2 errors each, in different tests each time: `duplicate key value violates unique constraint "pg_authid_rolname_index"`. `pg_stat_activity` showed a `ct_api` session and a leftover `ct_test_*` database that were not this run's. Round 2 recorded the same collision with another writer on 4711.
  - Every database test in this stage therefore ran on a private `postgres:16.16` container on `127.0.0.1:4791` (`COTRAINING_TEST_DB_PORT=4791 COTRAINING_REQUIRE_DB=1`), with synthetic data on localhost only. The compose Postgres this stage started was stopped again (`docker compose down`, no `-v`).

### Phase 1: F-M4 tests (red)

- `pytest tests/app/test_stats_projection.py -k "after_the_week_end or after_its_window_and_close or mid_week_rescue_row"` before the fix: **2 failed, 2 passed**.
  - `test_a_claimed_rescue_after_the_week_end_reads_at_risk`: `assert <StreakState.BUILDING: 'building'> is <StreakState.AT_RISK: 'at_risk'>`.
  - `test_a_verified_rescue_after_the_week_end_reads_rescued_before_the_close`: `assert <StreakState.BUILDING: 'building'> is <StreakState.RESCUED: 'rescued'>`.
  - The two guards passed.

### Phase 2: F-M4 fix

- `pytest tests/app/test_stats_projection.py tests/app/test_stats_service.py`: **39 passed**.
- `ruff check`, `ruff format --check`: pass. One docstring line was over 100 characters and was re-wrapped.
- `git diff -- services/api/cotraining/domain/streak.py`: docstring lines only.

### Phase 3: F-m3 tests (red)

- `uv run mypy`: pass (199 source files) once the protocol, the SQL store and the fake had the two lock methods.
- `pytest tests/app/test_stats_projection.py` before the fix: the replay tests fail with `TypeError: 'function' object is not iterable` (the old signature). `test_the_live_hook_takes_the_projection_lock_before_the_pact` fails with `assert 'pact:…03f0' == 'projection'`.
- `pytest tests/db/test_stats_events.py -k live_write_during_the_replay` before the fix: 1 failed (`TypeError`, old signature). The negative control in Phase 6 shows the behavioural red.

### Phase 4: F-m3 fix

- `pytest tests/app/test_stats_projection.py tests/app/test_stats_service.py tests/db/test_stats_events.py`: **48 passed**. That is the 41 of the baseline plus 7 new.
- `pytest tests/db/test_stats_events.py -k "live_write_during_the_replay or serialise"` was run 5 times in a row: 2 passed each time (about 4.7 s per run), so there was no flake.
- `ruff check`, `ruff format --check`, `mypy`: pass.

### Phase 5: Docs

- `grep -n "projections:replay" services/api/AGENTS.md`: line 94.
- `git diff -- docs/DECISIONS.md`: one hunk (`@@ -600,6 +600,11 @@`), inside the slice's own section.

### Phase 6: Contracts and negative controls

- `npm run generate -w @cotraining/contracts`: `git diff --stat -- packages/contracts` is empty, so there is no shape change.
- The round 3 edits were staged first (`git add`, no commit), so that `git checkout -- <file>` restores the fixed version. `git diff --stat` was checked after each revert (non-empty) and after each restore (empty).
- **F-M4 control.** `_owed` was put back to round 2's body: the skip test `is_past(now, week_end) and not open_deadlines`, and `week_end` for every owed rescue row. `git diff --stat` showed 2 insertions and 4 deletions. Result: **2 failed**.
  - `test_a_claimed_rescue_after_the_week_end_reads_at_risk`: `building` where `at_risk` was expected.
  - `test_a_verified_rescue_after_the_week_end_reads_rescued_before_the_close`: `building` where `rescued` was expected.
  - Restored with `git checkout --`, then **4 passed**.
- **F-m3 control (a).** The `lock_replay()` call was replaced by `pass`. Result: **2 failed**.
  - `test_a_live_write_during_the_replay_is_kept`: `assert 13 in set()`. The live command committed between the read and the clear, and the replay deleted its fact.
  - `test_the_replay_locks_before_it_reads`: `assert [] == ['replay']`.
  - Restored with `git checkout --`.
- **F-m3 control (b).** The `lock_projection()` call was replaced by `pass`. Result: **2 failed**.
  - `test_a_live_write_during_the_replay_is_kept`: `assert 13 in set()`.
  - `test_the_live_hook_takes_the_projection_lock_before_the_pact`: `'pact:…' == 'projection'`.
  - Restored with `git checkout --`, then **3 passed**.
- **Round 2's negative controls re-run.** Each was restored with `git checkout --`, and `git diff --stat` was empty afterwards.
  - (a) `_replayed` fed `events[:-1]`. The three replay-equals-live tests failed. So did every `_state` test that compares live with replay, including the new verified-rescue and after-the-window tests. That is more than round 2's three, because `_state` replays through `_replayed`.
  - (b) `Depends(require_member)` was removed from `getPactStats`. Two failures, `test_route_answers_404_to_a_non_member[GET /v1/pacts/{pact_id}/stats]` and `test_enumeration_flags_a_route_without_the_member_check`. With the membership check in `_member_pact` also removed, two more failed: `test_stats_routes.py::test_a_non_member_gets_404_on_the_stats` and `test_stats_service.py::test_a_non_member_reads_nothing`. That is 4 failed and 144 passed, as in round 2.
    - A first attempt at (b2) replaced the `_member_pact` call with a raw `pact()` read plus an `assert`. It failed far more routes, because the `assert` turned a 404 into a server error. It was restored and redone by removing only `pact.member(user_id) is None` from the check. The numbers above come from that run.
  - (c) The mapper skipped a rescue row's `session_verified` and set `rescue_count=0`. Five failures, the same five as round 2: `test_a_verified_rescue_row_is_a_rescue`, `test_a_closed_week_carries_its_rescued_count`, `test_rescued_week_projects_like_the_close[approved]` and `[auto-approved]`, and `test_the_recap_of_a_rescued_week`.
  - F-M1/F-M2: `_owed` read only the latest locked week (`[-1:]`). Five failures: round 2's three "after the next week locked" tests, plus this round's claimed and verified tests.
  - F-M3: `op.execute(_REFUSE_WITH_SETTLED)` was replaced by `pass`. `test_the_downgrade_refuses_while_an_entry_is_settled` failed.
  - F-m1: the `REVOKE SELECT, INSERT ON forfeit_entries FROM ct_jobs` line was dropped from 0008. `test_ct_api_settles_but_never_reads_or_writes_the_amount` and `test_grant_matrix_matches_database` failed.

### Phase 6: Project-wide validation

- `node scripts/check.mjs --full`, with the slice and this log staged, ran twice.
  - Run 1: fail in one step, `mobile test`. Two jest cases hit the default 5000 ms timeout on cold start: `components/streak-motion.test.tsx` and `components/PactBand.test.tsx`, the first case of each. These are the same two cases round 2's run 2 recorded. Every other step before it was ok: pytest **1835 passed**, contracts ok. The slice touches nothing under `apps/`. Run alone afterwards, `npm test -w @cotraining/mobile` gave **59 suites, 844 passed**.
  - Run 2: **pass, exit 0, "all 20 steps ok (--full)"**. Pytest 1835 passed (alembic upgrade head and downgrade base included), mobile test 844 passed, web lint, typecheck, test and build ok, contracts ok, and the compose smoke `GET http://127.0.0.1:4710/health -> 200`.

### Manual verification (pending human)

- AGENTS.md and DECISIONS items 20 and 21 should state the rules the code runs. How to verify: read `services/api/AGENTS.md` line 94 and the slice's items 20 and 21 against `service.py` `_owed` and `replay.py`. Status: **pending human verification**.
- The diff should touch only the files listed, and nothing under `apps/` or `infra/`. How to verify: compare `git -C C:/dev/af-wt/wp6-projections-stats-api-r3 diff --cached --stat` with round 2's staged set plus the files above. Status: **pending human verification**.
- DECISIONS items 20 and 21 are proposals taken unattended: rescue rows owe `max(week end, window)`, a rescue row still owed after its window reads `building` until the close, and the replay lock has no timeout. How to verify: David confirms the rules or gives others. Status: **pending human verification**.

## Plan step status

The plan is read-only after its gate: every step's mark lives here, never in the plan file.

| Step | Status | Note |
|---|---|---|
| Step 0.1 | `[x]` | `uv sync`, `npm ci` |
| Step 0.2 | `[x]` | baseline 41 passed (private Postgres on 4791; see Validation) |
| Step 1.1 | `[x]` | claimed test, red `building` |
| Step 1.2 | `[x]` | verified test, red `building` |
| Step 1.3 | `[x]` | guard passes before and after; runs only the close at the window end (see Deviations) |
| Step 1.4 | `[x]` | guard passes before and after; every other session verified so only the rescue row is owed (see Deviations) |
| Step 2.1 | `[x]` | `_owed` in service.py; the ready time counts every rescue row's window, not only owed ones (see Deviations) |
| Step 2.2 | `[x]` | module and `_owed` docstrings |
| Step 2.3 | `[x]` | `StreakInputs` docstring only |
| Step 3.1 | `[x]` | ports.py, adapters/db/stats.py, fakes.py; mypy pass |
| Step 3.2 | `[x]` | two fake tests plus two call sites |
| Step 3.3 | `[x]` | database interleaving test plus two call sites |
| Step 4.1 | `[x]` | replay.py signature, order, docstring |
| Step 4.2 | `[x]` | projector.py `apply_event` |
| Step 4.3 | `[x]` | adapters/db/stats.py docstrings |
| Step 5.1 | `[x]` | services/api/AGENTS.md line 94 |
| Step 5.2 | `[x]` | DECISIONS items 20 and 21 (and a one-paragraph Round 3 lead-in, as rounds 1 and 2 have) |
| Step 6.1 | `[x]` | contracts unchanged |
| Step 6.2 | `[x]` | F-M4 control red, then green |
| Step 6.3 | `[x]` | F-m3 controls (exclusive and shared) red, then green |
| Step 6.4 | `[x]` | round 2's controls (a), (b), (c), F-M1/F-M2, F-M3 and F-m1 all red, then green |
| Step 6.5 | `[x]` | `node scripts/check.mjs --full`; see Validation |
| Step 6.6 | `[x]` | minor fixes inline (one E501 in a docstring) |
| Step 6.7 | `[x]` | nothing beyond minor |

## Additional or Deviating Changes

- Step 2.1 says `claimed_windows` are "the windows of rescue rows still in `_OWED`". The ready time counts the window of **every** rescue row of the week instead.
  - Reason: a verified rescue row is not in `_OWED`. Counted that way, the verified Sunday rescue would still be skipped once the week end had passed, so Step 1.2's success criterion ("reads `rescued` before the close") could not hold. The research's Selected Approach says "window deadline of each claimed rescue row", and the task says "until its rescue window ends or the week closes". The owed deadlines themselves still come only from rows in `_OWED`.
  - Trace: Step 2.1, research §Selected Approach.
- Step 1.3 runs `checkin_tick.close_weeks()` at the window end, not the whole tick beat.
  - Reason: at that instant, the next week's Monday reaches its day end. The beat's `mark_missed` would miss it, and that miss's own open rescue window reads `at_risk` for reasons of the next week, not this one. The test asserts the closed week's own result (`building`).
  - Trace: Step 1.3.
- Step 1.4 verifies every other planned session of the week (`verify_all_but`), so that the claimed rescue row is the only thing owed. The plan's setup leaves them owed. It also does not use `lock_next`.
  - Reason: other owed planned sessions also owe the week end, so the guard would not isolate the rescue row's deadline. The instants used are week end minus 3 days and minus 12 h, both before the next week's lock instant.
  - Trace: Step 1.4.
- Step 5.2 adds a one-paragraph "Round 3" lead-in before items 20 and 21, as the section already has for round 2.
  - Reason: consistency with the section.
  - Trace: Step 5.2.
- The database tests ran on a private `postgres:16.16` on `127.0.0.1:4791`, not on the shared compose Postgres on 4711.
  - Reason: another writer on 4711 produced cluster-global role collisions (see Phase 0). The container is localhost only and holds synthetic data. It is removed at the end of the stage.
  - Trace: out-of-band, Step 0.2.

## Blockers

None.

## Release Summary

11 source, test and doc files were changed on top of round 2's staged diff:

- `services/api/cotraining/app/stats/service.py`, `replay.py`, `projector.py`
- `services/api/cotraining/app/ports.py`
- `services/api/cotraining/adapters/db/stats.py`
- `services/api/cotraining/domain/streak.py` (docstring only)
- `services/api/tests/fakes.py`, `tests/app/test_stats_projection.py`, `tests/db/test_stats_events.py`
- `services/api/AGENTS.md`
- `docs/DECISIONS.md`

There is no migration, no grant and no contract change. Advisory locks need no table privilege, and 0008 is untouched.

Operator note: `replay_projections` now takes a reader callable and runs it under the exclusive lock `projections:replay`. A live command that reaches its projection while a replay runs waits for the replay to commit (no timeout). There is still no replay entrypoint (DECISIONS slice item 7). Nothing is pushed, merged or deployed; that is David's.
