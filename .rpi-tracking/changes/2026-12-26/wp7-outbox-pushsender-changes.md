<!-- markdownlint-disable-file -->
<!-- skill: rpi-implement 1.0.4 | fc18a1a671ed | workflow: wf-wave run wf-wave-wp7-outbox-pushsender | agent: implement:wp7-outbox-pushsender -->
<!-- skill: fabrik-data 1.0.1 | 960379dedae6 | workflow: wf-wave run wf-wave-wp7-outbox-pushsender | agent: implement:wp7-outbox-pushsender -->
# Changes: wp7-outbox-pushsender (transactional outbox, PushSender port, tick drain, quiet hours)

**Related plan:** `.rpi-tracking/plans/2026-12-26/wp7-outbox-pushsender-plan.md`
**Research:** `.rpi-tracking/research/2026-12-26/wp7-outbox-pushsender-research.md`
**Implementation date:** 2026-12-26
**Cadence:** run-to-handoff (unattended, `/wf-wave` stage `implement`; STAGE-INPUT `autonomy: pause` concerns the workflow's gates, not a per-phase pause inside Implement)
**Repository:** `C:/dev/cotraining`, worktree `C:/dev/af-wt/wp7-outbox-pushsender`, branch `run/wp7-outbox-pushsender`, base `2a8fe8e`. Rules read: worktree `CLAUDE.md`, `AGENTS.md`, `services/api/AGENTS.md`, `docs/DECISIONS.md`. Verification commands come from that `CLAUDE.md`.

## Summary

This slice adds the transactional notification outbox (E7-1, AC-7.1). Revision 0004 creates `notification_outbox`, which a command writes through `uow.outbox` inside `run_command`'s one transaction. Its UNIQUE `dedupe_key` (`<trigger>:<entity_id>:<recipient_id>`, `ON CONFLICT DO NOTHING`) means one cause yields one message per recipient. The slice also adds the `PushSender` port with only a recording in-memory fake (D6), and `OutboxDrainer`, which drains one row per transaction with `FOR UPDATE SKIP LOCKED`, retries with capped exponential backoff and gives up at `outbox_max_attempts`. Beside these: the tick job's drain loop, off in production because no sender exists before the WP4 gate; the pure `cotraining.domain.quiet_hours.release_at` (AC-7.3, in the recipient's time zone, DST-correct); six settings keys; the grant matrix; the head pins moved to 0004; docs. Message bodies come from `cotraining.domain.push_copy.render`. No trigger is wired (W16). There is no Expo SDK, no HTTP client and no network call. `node scripts/check.mjs --full` exits 0 with the slice staged, and both negative controls fail as required and were restored.

**Round 2 (rework of `.rpi-tracking/reviews/2026-12-26/wp7-outbox-pushsender-review.md`).** F-M1: the drain now applies quiet hours again, both to the claim instant (a row claimed late inside the window is held to its end with no send and no attempt counted) and to every retry's `send_after`. To do that, `enqueue_push` keeps the recipient's zone and the quiet policy in the payload (`tz`, `quiet`). F-m1: a pass that raises after its claim is counted as a `drain_error` attempt against that row in a fresh unit, so the row no longer blocks the queue; a payload that cannot be read is given up as `malformed`. F-m2: `heartbeat.StopOnSignal` is now public. F-m3: seven new negative controls, each failing and restored. F-m4: a test runs `run_tick` with a drainer. F-m5: kept, as the review allowed. DECISIONS gains W5 decisions 12 and 13. `check.mjs --full` exits 0 with 26 staged files (1502 passed, 0 skipped).

## Changes

### Added

- `services/api/alembic/versions/0004_notification_outbox.py`: revision 0004 (down 0003). It creates the table, the `notification_outbox_dedupe_key_key` UNIQUE, the attempts/settled CHECKs and the partial due index. Following 0003's pattern, it wraps the owner change in the guarded schema-CREATE grant/revoke. Grants: `ct_api`, `ct_jobs` (outbox delivery columns plus `devices (user_id, expo_push_token)`) and `ct_readonly` (no `payload`). The downgrade revokes the devices column grant and drops the table.
- `services/api/cotraining/domain/quiet_hours.py`: `QuietPolicy` (`hold`, `exempt`), `release_at`, `MINUTES_PER_DAY`. Pure, with no literal beyond 0/1.
- `services/api/cotraining/app/outbox.py`: `dedupe_key`, `retry_delay`, `enqueue_push`, `DrainReport`, `OutboxDrainer`, and the five fixed error codes.
- `services/api/cotraining/adapters/db/outbox.py`: `SqlOutboxStore` (in-transaction `INSERT ... ON CONFLICT DO NOTHING RETURNING id`) and `SqlOutboxDrainUnit` (own connection/transaction, `FOR UPDATE SKIP LOCKED` claim, three marks).
- `services/api/tests/domain/test_quiet_hours.py`: 17 cases: the window edges, exempt, a same-day window, an empty window, spring-forward, both folds of fall-back, the recipient's zone, naive and out-of-range refusals.
- `services/api/tests/app/test_outbox.py`: 8 fake-level tests (dedupe key, one cause one message, both partners, commit, rollback, copy catalogue, quiet hours, recipient zone).
- `services/api/tests/app/test_outbox_drain.py`: 20 fake-level tests (send to every device, not yet due, backoff, the `retry_delay` table, the give-up limit, the cap, no device, unregistered, a sender exception, mixed outcomes, the batch limit, disjoint claims, the error-code set, the `PushMessage` repr).
- `services/api/tests/test_tick.py`: 5 tests (drain off without a drainer; `main` wires none; the loop drains, beats and outlives a failed drain logging only the class name; a real drainer through the loop; `build_outbox_drainer(None)` reads no environment).
- `services/api/tests/db/test_outbox_migration.py`: 8 Postgres tests (ownership and index, dedupe UNIQUE, CHECKs, downgrade to 0003 and back, `ct_readonly` without `payload`, the `ct_jobs` column limits on the outbox and `devices`, `ct_api` with no UPDATE or DELETE).
- `services/api/tests/db/test_outbox_store.py`: 5 Postgres tests as `ct_api` and `ct_jobs` (one cause one message, rolled-back command leaves no row, commit writes the event and the row, drain retry then send, SKIP LOCKED disjoint claims). Each test uses its own migrated database.

### Modified

- `services/api/cotraining/settings.py`: six keys under `# Outbox (W5, wp7-outbox-pushsender)`.
- `services/api/cotraining/app/ports.py`: `OutboxMessage`, `OutboxRecord`, `OutboxStore`, `OutboxDrainUnit`, `PushMessage` (its repr omits the token and body), `PushOutcome`, `PushSender`; `UnitOfWork.outbox`.
- `services/api/cotraining/app/events.py`: `_HandlerView.outbox` forwards the port; docstring.
- `services/api/cotraining/adapters/db/uow.py`: `SqlUnitOfWork.outbox`; docstring.
- `services/api/cotraining/adapters/db/grants.py`: the `notification_outbox` entry; `devices` gains `JOBS` SELECT on `user_id` and `expo_push_token`; docstring.
- `services/api/cotraining/composition.py`: `build_outbox_drainer(sender, settings)`. It returns `None` for no sender before touching the environment.
- `services/api/cotraining/jobs/tick.py`: `drain_loop`, `run_tick`, `DRAIN_OFF`; `main` passes `build_outbox_drainer(None)`; docstring.
- `services/api/tests/fakes.py`: `OutboxRow`, `OutboxTables`, `InMemoryOutboxStore`, `InMemoryOutboxDrainUnit`, `RecordingPushSender`. `FakeUnitOfWork` gains `outbox=` and includes it in snapshot and restore.
- `services/api/tests/test_settings.py`: six `EXPECTED` entries; the count goes from 74 to 80.
- `services/api/tests/db/test_migration_admin.py`: head pin `("0004",)` at both sites, `OUTBOX_TABLES` in both table loops, a `0004-without-schema-create` STRIPPED case, docstring.
- `services/api/tests/db/test_migration.py`: head pin `"0004"`; docstring.
- `services/api/tests/db/test_identity_migration.py`: head pin `"0004"`; comment.
- `services/api/tests/db/test_pact_migration.py`: head pin `"0004"`. The assertion follows `upgrade(head)`, so it moves, as the plan's condition says.
- `services/api/AGENTS.md`: Overview, Boundaries (domain, app ports, jobs.tick, adapters.db, the `run_command` exception, D6), the Migrations paragraph ("0001 to 0004"), and a new "Outbox" convention.
- `docs/DECISIONS.md`: a new section `## W5 decisions (slice wp7-outbox-pushsender, 2026-12-26)` with decisions 1 to 11, inserted before the W4 hosting section. Decision 7 records that the Expo adapter waits for the WP4 gate. Round 2 adds a "Round 2" paragraph with decisions 12 (amends 3) and 13 (amends 4).

### Modified in round 2

- `services/api/cotraining/app/outbox.py`: payload keys `BODY`/`ZONE`/`QUIET`; `enqueue_push` writes `{"body", "tz", "quiet"}`; `_read_payload` and `_Quiet`; `OutboxDrainer._release` applied at the claim (`mark_held`, outcome `held`) and to the retry's `send_after`; `_record_failure` (claim by id in a fresh unit, `drain_error` retry or give-up); codes `malformed` and `drain_error`; `DrainReport.held`; docstring.
- `services/api/cotraining/app/ports.py`: `OutboxDrainUnit.claim(record_id)` and `mark_held(record_id, send_after)`; `OutboxMessage` docstring names the payload keys.
- `services/api/cotraining/adapters/db/outbox.py`: `_CLAIM_ID` (`WHERE id = :id AND` unsettled, `FOR UPDATE SKIP LOCKED`), `_MARK_HELD` (`send_after` only), `SqlOutboxDrainUnit.claim` and `mark_held`; docstring.
- `services/api/cotraining/jobs/heartbeat.py`: `_StopOnSignal` renamed `StopOnSignal` (public), `run_job` uses it.
- `services/api/cotraining/jobs/tick.py`: imports `StopOnSignal` directly; the log line adds `held=`.
- `services/api/tests/fakes.py`: `InMemoryOutboxDrainUnit.claim` and `mark_held`.
- `services/api/tests/app/test_outbox_drain.py`: the rig writes the full payload and takes a unit factory; 8 new tests (retry pushed to the window's end, late claim held, exempt late claim, exempt retry not moved, unreadable row given up with 4 cases, a raising pass counted, a raising pass given up at the limit); `claim` checked in the disjoint-claims test; the error-code set is seven.
- `services/api/tests/app/test_outbox.py`: the payload assertion names `tz` and `quiet`.
- `services/api/tests/test_tick.py`: log lines with `held=0`; the real-drainer payload is complete; new `test_with_a_drainer_run_tick_runs_the_drain_loop`.
- `services/api/tests/db/test_outbox_store.py`: new `test_a_row_claimed_inside_quiet_hours_is_held_as_ct_jobs` and `test_claim_by_id_locks_one_open_row` (both as `ct_jobs`).
- `services/api/AGENTS.md`: the "Outbox" convention names the payload keys, the drain-side quiet hours, the failed-pass rule and the seven codes.
- `docs/DECISIONS.md`: W5 decisions 12 and 13.

### Removed

- None.

## Validation

### Phase 0: Environment

- `uv sync --project services/api`: pass. `npm ci`: pass (deprecation warnings only).
- Baseline `uv run --directory services/api pytest -q` (addopts cleared): **1281 passed, 137 skipped** (the DB tests skipped, Postgres down) on the untouched tree.

### Phase 1: Settings and quiet hours

- `uv run --directory services/api pytest tests/test_settings.py -q`: pass (85).
- `uv run --directory services/api python -m tools.scan`: `scan: clean`.
- `uv run --directory services/api pytest tests/domain/test_quiet_hours.py -q`: pass (17).

### Phase 2: Ports, enqueue, drainer, fakes

- `uv run --directory services/api mypy`: pass (strict, 146 files).
- `uv run --directory services/api pytest tests/app -q`: pass. `tests/app/test_outbox.py`: 8 passed. `tests/app/test_outbox_drain.py`: 20 passed.

### Phase 3: Revision 0004, SQL adapters, grants

- `ruff check`, `mypy`: pass. `tests/test_alembic_revisions.py`: pass (in the full run).

### Phase 4: Tick and composition

- `pytest tests/test_tick.py tests/test_entrypoints.py tests/test_heartbeat.py tests/test_composition.py tests/test_layout.py -q`: 51 passed.

### Phase 5: Database tests and head pins

- `grep -rn '"0003"\|("0003",)' services/api/tests`: only `tests/test_layout.py:44` remains, an ADR-number list that is not a head pin. `test_outbox_migration.py` asserts `"0003"` only after an explicit downgrade to 0003.
- `docker compose -f infra/compose.yaml up -d --wait postgres`, then `COTRAINING_REQUIRE_DB=1 uv run --directory services/api pytest tests/db -q`: **151 passed**. That includes `test_grants.py`, the non-superuser admin run at head 0004 and `0004-without-schema-create`. The first run failed on a test-helper bug (`.scalar()` on an INSERT with no RETURNING), which was fixed in the test rig.

### Phase 6: Documentation

- `grep -n "^## W5 decisions (slice wp7-outbox-pushsender, 2026-12-26)" docs/DECISIONS.md`: line 302.
- `grep -n "0001, 0002 and 0003" services/api/AGENTS.md`: no match.

### Phase 7: Project-wide validation and negative controls

- `ruff check`: pass. `ruff format --check`: pass (152 files). `mypy`: pass. `COTRAINING_REQUIRE_DB=1 pytest`: **1489 passed**. `python -m tools.scan`: clean. `node scripts/secret-scan.mjs`: 0 findings.
- Staged: `git -C C:/dev/af-wt/wp7-outbox-pushsender add services/api docs/DECISIONS.md` (25 files, nothing committed).
- `node scripts/check.mjs --full` with the slice staged: **exit 0, `check: all 20 steps ok (--full)`**. Secret scan: 585 files, 0 findings (staged diff included). pytest: 1489 passed, 0 skipped, so the DB tests ran. The compose smoke reached all six services healthy, `GET /health` returned 200, and the stack was brought down with `down -v`.
- **Negative control 1 (dedupe):** in `app/outbox.py`, `dedupe_key=dedupe_key(trigger, entity_id, recipient.id)` was replaced with `dedupe_key=str(message_id)`. `git diff --stat` showed `1 insertion(+), 1 deletion(-)`. With Postgres up and `COTRAINING_REQUIRE_DB=1`, both tests failed:
  - `tests/app/test_outbox.py::test_one_cause_yields_one_message`: `assert ([True], [True]) == ([True], [False])`
  - `tests/db/test_outbox_store.py::test_one_cause_yields_one_message`: `assert True is False` (the second enqueue wrote a row)
  - Restored with `git checkout -- services/api/cotraining/app/outbox.py`: `git diff` printed 0 lines, and both tests passed again.
- **Negative control 2 (atomicity):** in `adapters/db/outbox.py`, `SqlOutboxStore.insert` was moved onto `async with self._connection.engine.begin() as other:` (a separate, self-committing connection). `git diff` showed the patch. Results:
  - `tests/db/test_outbox_store.py::test_rolled_back_command_leaves_no_outbox_row` FAILED with `assert 1 == 0` (one row survived the rollback).
  - `test_committed_command_writes_event_and_row_together` still passed.
  - Restored with `git checkout --`: diff 0 lines.
- **Fake-level atomicity control:** in `tests/fakes.py`, `self._outbox.restore(self._saved_outbox)` was replaced with `pass`. `tests/app/test_outbox.py::test_rolled_back_command_leaves_no_row_and_no_event` FAILED (`assert [OutboxRow(...)] == []`). Restored with `git checkout --`: diff 0 lines, and `tests/app/test_outbox.py` gave 8 passed.
- The Postgres container this step started was stopped with `docker compose -f infra/compose.yaml down -v`. No other compose project was touched.
- `node scripts/check.mjs --full` rerun after the restores: **exit 0, `check: all 20 steps ok (--full)`**, 1489 passed, secret scan 0 findings.
- D6: `git diff --cached --stat -- services/api/pyproject.toml services/api/uv.lock package.json package-lock.json` printed nothing. No added line under `services/api/cotraining` imports expo, httpx, aiohttp, requests or urllib.
- `git status --short` lists only the plan's files plus `.rpi-tracking/`.

### Round 2: rework validation

- `uv run ruff format cotraining tests` (touched only this slice's files), `uv run ruff check tests cotraining`: pass.
- `uv run pytest -q -o addopts="" tests/app tests/domain tests/test_tick.py tests/test_settings.py`: 1090 passed. The first run failed `test_the_loop_sends_through_a_real_drainer`: its payload had only `body`, so the drain gave it up as `malformed`; the test rig now writes the full payload.
- Staged: `git -C C:/dev/af-wt/wp7-outbox-pushsender add services docs` (26 files, `2504 insertions(+), 44 deletions(-)`, nothing committed).
- `node scripts/check.mjs --full` with the slice staged: **exit 0, `check: all 20 steps ok (--full)`**, pytest 1502 passed, 0 skipped, the compose smoke healthy and down.
- Postgres up with `docker compose -f infra/compose.yaml up -d --wait postgres` (127.0.0.1:4711). Then `COTRAINING_REQUIRE_DB=1 uv run pytest tests/db/test_outbox_store.py tests/db/test_outbox_migration.py`: 15 passed.
- **Negative controls, round 2** (one scripted patch each; the script checks the patch matches exactly once, prints `git diff --shortstat`, runs the named tests with `COTRAINING_REQUIRE_DB=1`, then restores with `git checkout --` and checks the diff is 0 lines). Each one failed as expected and was restored to a 0-line diff:
  - NC-A (F-M1, the check at the claim): `hold_until = self._release(now, quiet)` became `hold_until = now`. Result: 2 failed, `test_a_row_claimed_late_inside_quiet_hours_is_held_without_a_send` and its DB twin `test_a_row_claimed_inside_quiet_hours_is_held_as_ct_jobs`.
  - NC-B (F-M1, the retry): the retry's `send_after` without `_release`. Result: 1 failed, `test_a_retry_that_would_land_in_quiet_hours_waits_for_their_end`.
  - NC-C (F-m3, quiet hours): in `release_at`, `if not inside:` became `if True:`. Result: 10 failed: 9 in `tests/domain/test_quiet_hours.py` (the window edges, the same-day window, spring-forward, both fall-back folds, the recipient's zone) and `test_outbox.py::test_quiet_hours_set_send_after`.
  - NC-D (F-m3, backoff): the doubling `* (1 << attempts)` dropped. Result: 7 failed: 5 `retry_delay` table cases, `test_successive_failures_follow_the_backoff_then_give_up` and `test_the_cap_bounds_the_wait`.
  - NC-E (F-m3, give-up): `if attempts >= outbox_max_attempts` became `if False`. Result: 1 failed, `test_successive_failures_follow_the_backoff_then_give_up`.
  - NC-F (F-m1): the `except` re-raises instead of recording. Result: 2 failed, `test_a_pass_that_raises_counts_an_attempt_and_the_rows_behind_it_go` and `test_a_pass_that_keeps_raising_is_given_up_at_the_limit`.
  - NC-G (F-m1, malformed): `_read_payload` without its checks. Result: 4 failed, all four `test_an_unreadable_row_is_given_up_and_blocks_nothing` cases.
- **The task's required controls, re-run on the round-2 tree** with the same script, each failing and then restored to a 0-line diff:
  - NC-1 (dedupe dropped, `dedupe_key=str(message_id)`): 2 failed, `test_one_cause_yields_one_message` on the fakes and on the DB.
  - NC-2 (outbox insert on `self._connection.engine.begin()`, outside the domain transaction): 1 failed, `tests/db/test_outbox_store.py::test_rolled_back_command_leaves_no_outbox_row`.
  - NC-3 (fake `self._outbox.restore(...)` became `pass`): 1 failed, `test_rolled_back_command_leaves_no_row_and_no_event`.
- `docker compose -f infra/compose.yaml down -v`, then `node scripts/check.mjs --full` again after the restores: **exit 0, `check: all 20 steps ok (--full)`**, 1502 passed, 0 skipped.
- D6: `git diff --cached --stat` on `services/api/pyproject.toml services/api/uv.lock package.json package-lock.json` printed nothing. No added line under `services/api/cotraining` imports expo, httpx, aiohttp, requests or urllib.

### Manual verification (pending human)

- The DECISIONS section states that the Expo adapter waits for the WP4 gate, and the grant widening (`ct_jobs` reads push tokens) is acceptable to David. How to verify: read `docs/DECISIONS.md` "W5 decisions (slice wp7-outbox-pushsender, 2026-12-26)", decisions 6 and 7. Status: **pending human verification**
- The proposed numbers are acceptable: 22:00-07:00, 5 attempts, 60 s base, 3600 s cap, batch 50. How to verify: David reads DECISIONS decisions 4 and 8. Status: **pending human verification**
- Round 2: the drain applies quiet hours again, and a pass that raises counts against its row. How to verify: David reads DECISIONS decisions 12 and 13. Status: **pending human verification**

## Rework 2

Work list: `.rpi-tracking/reviews/2026-12-26/wp7-outbox-pushsender-review.md` (round 1: 1 Major, 5 Minor). The review log and the findings log were not edited.

| Finding or defect | Files changed | Note |
|---|---|---|
| F-M1 (RT1, RT15) | `cotraining/app/outbox.py`, `cotraining/app/ports.py`, `cotraining/adapters/db/outbox.py`, `tests/fakes.py`, `tests/app/test_outbox_drain.py`, `tests/app/test_outbox.py`, `tests/test_tick.py`, `tests/db/test_outbox_store.py`, `docs/DECISIONS.md`, `services/api/AGENTS.md` | Implements the review's option. The payload keeps `tz` and `quiet`. `_deliver` holds a row claimed inside the window (`mark_held`, no send, no attempt), and the retry's `send_after` goes through `release_at`. Tests cover a retry pushed to 07:00, a late claim held (fake and DB), and both exempt cases. Negative controls NC-A and NC-B. W5 decision 12 amends decision 3. No column or revision change. |
| F-m1 (RT2) | `cotraining/app/outbox.py`, `cotraining/app/ports.py`, `cotraining/adapters/db/outbox.py`, `tests/fakes.py`, `tests/app/test_outbox_drain.py`, `tests/db/test_outbox_store.py`, `docs/DECISIONS.md`, `services/api/AGENTS.md` | A pass that raises after its claim is rolled back, then counted in a fresh unit: `claim(id)` plus a `drain_error` retry, or a give-up at the limit. An unreadable payload is given up as `malformed` in the same unit. Tests and NC-F, NC-G. W5 decision 13. |
| F-m2 (RT4, RT12, RT16, RT21) | `cotraining/jobs/heartbeat.py`, `cotraining/jobs/tick.py` | `StopOnSignal` is public, and the tick imports it with no private alias. |
| F-m3 (RT9) | none (verification only) | Recorded negative controls for quiet hours (NC-C), backoff (NC-D) and give-up (NC-E), plus NC-A, NC-B, NC-F and NC-G for the new code. All failed, then were restored. |
| F-m4 (RT10) | `tests/test_tick.py` | `test_with_a_drainer_run_tick_runs_the_drain_loop` runs `run_tick` with a drainer, with `StopOnSignal` and `heartbeat_path` patched and `job_heartbeat_seconds=0`. It checks that the idle job is not called, the heartbeat is written and the log lines. |
| F-m5 (RT19) | none | Kept as is. The review called it an option, not a verdict, and `build_outbox_drainer`'s sender branch is plan Step 4.1, which fixes the wiring shape for the Expo slice. |
| Notes RT3, RT5 to RT8, RT11, RT13, RT14, RT17, RT18, RT20 | none | Notes, not findings, and no change was asked for. RT13's case (an invalid stored zone) is now `malformed` on the drain side. RT6 and RT18 (`last_error` kept on send) stay as the review's "Discovered during review" follow-up. |

No path dirty at the start was restored or deleted. Every changed path is in the table above.

## Plan step status

The plan is read-only after its gate: every step's mark lives here, never in the plan file.

| Step | Status | Note |
|---|---|---|
| Step 0.1 | `[x]` | `uv sync`, `npm ci`; baseline 1281 passed, 137 skipped |
| Step 1.1 | `[x]` | `cotraining/settings.py`: six keys |
| Step 1.2 | `[x]` | `tests/test_settings.py`: six entries, count 80 |
| Step 1.3 | `[x]` | `cotraining/domain/quiet_hours.py` |
| Step 1.4 | `[x]` | `tests/domain/test_quiet_hours.py`; the fall-back case uses 02:30, not 01:30 (see Deviations) |
| Step 2.1 | `[x]` | `cotraining/app/ports.py`; `PushOutcome.unregistered` and a narrower `OutboxRecord` (see Deviations) |
| Step 2.2 | `[x]` | `cotraining/app/events.py` |
| Step 2.3 | `[x]` | `cotraining/app/outbox.py` |
| Step 2.4 | `[x]` | `tests/fakes.py` |
| Step 2.5 | `[x]` | `tests/app/test_outbox.py` (plus one recipient-zone test) |
| Step 2.6 | `[x]` | `tests/app/test_outbox_drain.py` |
| Step 3.1 | `[x]` | `alembic/versions/0004_notification_outbox.py` |
| Step 3.2 | `[x]` | `cotraining/adapters/db/grants.py` |
| Step 3.3 | `[x]` | `cotraining/adapters/db/outbox.py` |
| Step 3.4 | `[x]` | `cotraining/adapters/db/uow.py` |
| Step 4.1 | `[x]` | `cotraining/composition.py` |
| Step 4.2 | `[x]` | `cotraining/jobs/tick.py` |
| Step 4.3 | `[x]` | `tests/test_tick.py` |
| Step 5.1 | `[x]` | head pins in the four db tests; the admin STRIPPED case |
| Step 5.2 | `[x]` | `tests/db/test_outbox_migration.py` |
| Step 5.3 | `[x]` | `tests/db/test_outbox_store.py` |
| Step 6.1 | `[x]` | `services/api/AGENTS.md` |
| Step 6.2 | `[x]` | `docs/DECISIONS.md` W5 section, decisions 1 to 11 |
| Step 7.1 | `[x]` | fast checks green |
| Step 7.2 | `[x]` | staged; `check.mjs --full` exit 0 |
| Step 7.3 | `[x]` | dedupe control failed at both levels; restored |
| Step 7.4 | `[x]` | atomicity controls (db and fake) failed; restored; compose down -v |
| Step 7.5 | `[x]` | `check.mjs --full` exit 0 after the restores |
| Rework 2: F-M1 (added) | `[x]` | drain-side quiet hours; see `## Rework 2` |
| Rework 2: F-m1 (added) | `[x]` | failed-pass recording, `malformed` |
| Rework 2: F-m2 (added) | `[x]` | public `StopOnSignal` |
| Rework 2: F-m3 (added) | `[x]` | negative controls NC-A to NC-G |
| Rework 2: F-m4 (added) | `[x]` | `run_tick` with a drainer test |
| Rework 2: F-m5 (added) | `[x]` | kept, no change |
| Rework 2: validation (added) | `[x]` | `check.mjs --full` exit 0 before and after the controls |

## Additional or Deviating Changes

- **`PushOutcome.invalid_token` became `PushOutcome.unregistered`, and the error code `invalid_token` became `unregistered`.**
  - Reason: in Python, a constant named after an invalid token and holding that same word as its string value is a string of 8 or more characters assigned to a name containing `token`. The repository's secret scan rule `generic-assignment` flags that, and so does ruff S105, which failed `ruff check`. `unregistered` keeps the meaning (Expo's `DeviceNotRegistered`) and trips neither. The scan allowlist is in `tools/` and `scripts/`, outside this slice's ownership.
  - Recorded as DECISIONS W5 decision 11 and in AGENTS.md "Outbox".
  - Trace: Steps 2.1, 2.3, 2.6, 6.1, 6.2; plan Open Decision D-7 (the code set).
- **`OutboxRecord` carries only the columns `ct_jobs` may read:** `id, user_id, kind, payload, send_after, attempts, sent_at, last_error, given_up_at`. It does not have `dedupe_key` or `created_at`.
  - Reason: the plan's Step 2.1 said "the same plus" `OutboxMessage`'s fields. But Step 3.1's grants give `ct_jobs` no SELECT on `dedupe_key` or `created_at`, and `SqlOutboxDrainUnit.claim_next` runs as `ct_jobs`. Reading them would need a wider grant than the plan chose (D-6).
  - Trace: Steps 2.1, 3.3.
- **The CHECK constraints are named** (`ck_notification_outbox_attempts`, `ck_notification_outbox_settled`).
  - Reason: this mirrors 0003's `ck_*` names, and lets the migration test match the constraint.
  - Trace: Step 3.1.
- **The fall-back DST test uses local 02:30 on 2026-10-25, both folds, not 01:30.**
  - Reason: in Europe/Copenhagen the repeated hour is 02:00-03:00, so 01:30 is not ambiguous. The expected instant (06:00Z, 07:00 CET) is unchanged.
  - Trace: Step 1.4.
- **No `attempts` increment when there is no device.** `no_device` gives up with the row's attempts unchanged, because no send was made. Every outcome that sent something increments it.
  - Trace: Step 2.3.
- **`tests/db/test_outbox_store.py` uses a fresh migrated database per test** (`fresh_db` plus `upgrade`), not the module-scoped `migrated_db`.
  - Reason: a drain claims every due row in the database, so tests sharing one database would see each other's rows.
  - Trace: Step 5.3.
- **Added tests beyond the plan's list:**
  - `test_quiet_hours_follow_the_recipients_zone` (fake enqueue)
  - `test_the_cap_bounds_the_wait`
  - `test_retry_delay_refuses_negative_attempts`
  - `test_error_codes_are_the_fixed_set`
  - `test_main_wires_no_drainer`
  - `test_the_loop_sends_through_a_real_drainer`
  - Trace: Steps 2.5, 2.6, 4.3.
- **`tick.py` imports `heartbeat._StopOnSignal` as `StopOnSignal`** (round 1).
  - Reason: the plan says `heartbeat.py` does not change, and the signal handler is needed for the drain loop.
  - Trace: Step 4.2.
  - **Superseded in round 2 (F-m2):** `heartbeat.py` now changes after all, renaming the class to the public `StopOnSignal`. This deviates from the plan's "heartbeat.py unchanged" on the review's recommendation.
- **Round 2: the drain's port grows two methods** (`claim`, `mark_held`), and the payload grows two keys (`tz`, `quiet`). Neither is in the plan, whose D-3 resolved quiet hours only at enqueue. The review's F-M1 option chose the payload over a new column. That keeps revision 0004, its grants and its migration tests unchanged: `ct_jobs` already reads `payload`, and `mark_held` writes only `send_after`, which `ct_jobs` may update.
  - Trace: rework F-M1 and F-m1; W5 decisions 12 and 13.
- **Round 2: `DrainReport` gains `held`, and the tick's log line gains `held=`.** A held row is neither sent, retried nor given up, so the report needed its own count.
  - Trace: rework F-M1.
- **fabrik-data, run because this slice adds a schema** (flag `schemaChange`):
  - Revision 0004 is expand-only (a new, empty table plus one column grant). It is reversible: the downgrade revokes the grant and drops the table, as `test_downgrade_to_0003_drops_the_outbox_and_the_token_grant` tests. It is not auto-applied anywhere. It was run only against the compose Postgres on 127.0.0.1:4711.
  - No backfill and no reconciliation are needed: there is no existing data, and no trigger writes rows yet.
  - `payload` holds a partner's first name, the same personal-data category as `users.display_name`, so it is no AC-X12 stop. It is flagged for `fabrik-privacy` and the erasure slice in DECISIONS W5 decision 10.
  - `delivery/cotraining/MIGRATION-PLAN.md` lives in the platform repository, which this stage must not edit. This note stands in for that deliverable; its entry there is the main session's to write.
- **STATUS.json not touched.** The worktree has no `delivery/` directory, and the platform's `delivery/cotraining/` is out of bounds for this task.

## Blockers

None.

## Release Summary

- **Files:** 26 under `services/api/` and `docs/` after round 2 (10 added, 16 modified; `2504 insertions(+), 44 deletions(-)` per `git diff --cached --shortstat`), plus this log. All are staged, none committed. Round 2 added `cotraining/jobs/heartbeat.py` to the set.
- **Round 2 behaviour change for operators:** the drain may now hold a row (`held=` in the tick log) and records two more `last_error` codes, `malformed` and `drain_error`. Revision 0004 is unchanged.
- **Deployment:**
  - Revision 0004 must be applied with `alembic upgrade head` before code that enqueues runs. No code enqueues in this slice, so the order is safe either way.
  - Applying it hosted is David's step (`docs/DEPLOY.md`). It needs no maintenance window: it is expand-only, on a new empty table.
  - The tick job stays an idle heartbeat in production and needs no new secret.
- **Operator notes:**
  - `ct_jobs` now reads `devices.expo_push_token`.
  - The Expo adapter, the trigger wiring (W16), erasure of outbox rows and retention are later slices (DECISIONS W5 decisions 7, 9 and 10).
- **Review focus:**
  - The two deviations: the `unregistered` naming and the narrower `OutboxRecord`.
  - Decision 5: the drain's bookkeeping writes no event.
  - Decision 6: the grant widening.
  - Round 2: decisions 12 and 13. Check that the failed-pass path's `except Exception` catches only what comes after the claim, and that a second failure propagates to the tick.
