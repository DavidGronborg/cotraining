<!-- markdownlint-disable-file -->
<!-- skill: rpi-implement 1.0.4 | fc18a1a671ed | workflow: wf-wave run wf-wave-wp4-moment-job-r1 | agent: implement:wp4-moment-job-r1 -->
# Changes: wp4-moment-job-r1 (rework round 1 of the moment job, E4-5; W15f)

**Related plan:** `.rpi-tracking/plans/2026-12-31/wp4-moment-job-r1-plan.md`
**Related research:** `.rpi-tracking/research/2026-12-31/wp4-moment-job-r1-research.md`
**Carried review (work list, read-only):** `.rpi-tracking/reviews/2026-12-31/wp4-moment-job-review-carried.md` (F-C1, F-M1, F-m1 to F-m8)
**Implementation date:** 2026-12-31
**Cadence:** run-to-handoff (unattended; STAGE-INPUT `autonomy` pause applies to the workflow's gates, not to phase pauses inside Implement)
**Worktree:** `C:/dev/af-wt/wp4-moment-job-r1` (repository `C:/dev/cotraining`, branch `run/wp4-moment-job-r1`, base `e316212`, round 0 staged). Rules from its `CLAUDE.md`, `AGENTS.md` and `services/api/AGENTS.md`; installs per `CLAUDE.md` (`uv sync` through `uv run`, `npm ci`). The rpi skills and `SKILLS.lock.json` were read in the platform checkout; the loaded `rpi-implement` header (1.0.4, fc18a1a671ed) equals the lock.

## Summary

Round 1 closes the carried review's Critical and Major. F-C1: a running moment-job execution no longer depends on a second execution starting while it runs (S-2 shows the scaler starts none). `MomentPass.run_once` is now a rolling pass: it re-reads the due window every `moment_reread_seconds` (5 s), admits each new moment whose `fire_at` is at or before its admission limit (deadline less `foreground_ack_seconds`), ends by its own deadline (`moment_replica_timeout_seconds - moment_pass_margin_seconds`, 570 s), cuts a tail that would outlive it (`MomentOutcome.CUT`: fired and pushed, no probe, no `moment_missed`), rings the doorbell once at its end when a moment it did not take is still due (the relay), and with nothing to run ends after `moment_wake_ttl_seconds` (the linger, so an empty execution cannot chain: F-m7). A fake KEDA scaler test drives two overlapping rings and a moment drawn mid-run, and fails on round 0's single-read pass (negative control a). F-M1: the snap-now push carries `expires_at` (the window's end) in its payload, and the outbox drain gives a row claimed at or after its expiry up as `window_closed` with no send, so a dead owner's push never goes out after the window (also closes F-m1); an unreadable or naive expiry fails closed as `malformed`. No migration, no new dependency, no infra or `apps/` change. The cheap Minors are taken (F-m2 to F-m7); F-m8 is kept. DECISIONS W15b items 2, 3, 10, 11 and 13 now say what the code does, and one "Rework round 1" line records the round.

Round 2 (STAGE-INPUT round 2, work list `.rpi-tracking/reviews/2026-12-31/wp4-moment-job-r1-review.md`) closes that review's two Majors and five Minors. F-M1: a failed `due_moments` re-read inside the rolling loop is caught, named by class in `failures`, and the pass keeps looping, gathers its tasks and relays, so no moment in flight is dropped. F-M2: `moment_late_catchup_seconds` is 90 (was 60), and `test_moment_pass_timing_relations` now asserts `foreground_ack + reread + poll + moment_start_budget < catchup` (75 < 90); `FakeScaler` takes a start delay and the overlap test runs at 0 and at the full 60 s start budget (it fails at catch-up 60). F-m1: the relay skips only moments whose task returned an outcome, so a task that raised before its trigger is relayed. F-m2: the drain and both `give_up` calls after the trigger go through `MomentService._bookkeep`, which logs a failure by class and continues to the window and missed record. F-m3: a fake-scaler test with an ended-session moment asserts exactly one execution and one ring. F-m4: the cut test filters events by the tail moment's id. F-m5: DECISIONS item 2 names the relayed moment as an expected AC-4.7 outlier and gives the real numbers. Settings only; no infra, migration, dependency or `apps/` change.

## Changes

### Added

- `.rpi-tracking/changes/2026-12-31/wp4-moment-job-r1-changes.md`: this log.

### Modified

- `services/api/cotraining/app/outbox.py`: payload key `EXPIRES = "expires_at"`; `enqueue_push(..., expires_at=None)` writes it as an aware ISO instant (a payload without it is unchanged); `_read_payload` returns `(body, quiet, expiry | None)` and fails closed on an unparseable or naive expiry; `_deliver` gives a row claimed at or past its expiry up (`window_closed`, no token read, no send); `_record_failure` follows the new shape; module docstring.
- `services/api/cotraining/app/moment/service.py`: `MomentOutcome.CUT`; `MomentService.run(moment, *, deadline=None)` (give-up at `min(window end, deadline)`, cut when the grace would end after the deadline; without a deadline round 0's behaviour); the trigger passes `expires_at=event.window_ends_at`; `PassReport` gains `cut` and `relayed` (printed before any failures); `MomentPass` takes `sleep` and `wake`, exposes a read-only `wake` property, and runs the rolling read, admission, deadline, linger and relay (`_relay`, a failed read or ring named by class only); module and class docstrings.
- `services/api/cotraining/settings.py`: `moment_reread_seconds` 5 and `moment_pass_margin_seconds` 30.
- `services/api/cotraining/composition.py`: `_queue_wake` builds the `AzureQueueWake` under the `WAKE_ENV` guard; `build_moment_wake` uses it (same behaviour) and `build_moment_pass` hands it to `MomentPass` for the relay; the placeholder marker above `probe=NoCaptureYet()` (F-m2); a `TYPE_CHECKING` import.
- `services/api/cotraining/app/moment/wake.py`: docstring only (F-m3): a ring while an execution runs starts nothing; coverage is the rolling read and the relay; the catch-up-versus-budget margin is asserted.
- `services/api/cotraining/jobs/moment.py`: docstring only (rolling pass, relay, linger).
- `services/api/tests/app/test_outbox_drain.py`: `bad-expiry` and `naive-expiry` in the unreadable-row parametrisation; past-expiry, at-expiry, before-expiry, no-expiry and retry-claimed-after-expiry (F-m1) cases.
- `services/api/tests/app/test_moment_service.py`: `UnfiredMoments` (the real read's fired-row filter, appendable mid-run), `FakeScaler` (queueLength 1, no consumer, poll 5 s, cap 8; asserts at most one execution runs at any poll), `test_no_moment_is_lost_while_an_execution_runs`, the linger, mid-run admission, the deadline cut without a wake, a failed relay named by class, the dead owner's push after and inside the window, the no-device case (F-m6), the lost-and-skipped report (RT15); the trigger test asserts the payload's `expires_at`; the two existing pass tests pass the virtual `sleep`; the two-close-moments test asserts the first read is round 0's window and every later read one reread step apart; the window-close test's comment describes the failing sender only (F-m6).
- `services/api/tests/test_settings.py`: the two keys in `EXPECTED`, the count 118 and its comment, `test_moment_pass_timing_relations` (F-m4; `pollingInterval` read from the template's `momentJob` block), the per-moment run-bound comment.
- `services/api/tests/test_moment_job.py`: the report line gains `cut=0 relayed=0`.
- `services/api/tests/test_composition.py`: `build_moment_pass` has a wake only with the database and every queue variable.
- `services/api/AGENTS.md`: the outbox bullet names `expires_at`; the Moment job bullet describes the rolling pass, deadline, cut, relay, linger and the payload expiry.
- `docs/DECISIONS.md`: W15b items 2, 3, 10, 11 and 13 corrected; `### Rework round 1 (W15f, wp4-moment-job-r1)` with one line.
- `docs/spikes/S-2.md`: step 5b also counts executions per ring, the relay handoff within the start budget, and moments lost across back-to-back periods.

Round 2:

- `services/api/cotraining/app/moment/service.py`: the rolling loop's `due_moments` read is guarded (class name to `failures`, empty read, keep looping); tasks are kept with their moment id and the relay gets the set of moments whose task returned an outcome (`handled`), so a task that raised is relayed when still due; `MomentService._bookkeep` wraps the post-trigger `drain_once` and both `give_up` calls (logs `moment: outbox call failed <Class>`); `_relay` docstring.
- `services/api/cotraining/settings.py`: `moment_late_catchup_seconds` 60 to 90.
- `services/api/tests/test_settings.py`: `EXPECTED` 90; the relay relation includes `moment_start_budget_seconds` and drops the pass margin (the relay rings by the deadline, so the margin is not lateness).
- `services/api/tests/app/test_moment_service.py`: `FakeScaler(start_delay=)`; the overlap test parametrised at 0 and the start budget (times relative to execution 1's own start); `_types_of`; the cut test filters by the tail id; `FailingReads`, `RecordingWake`; four tests (failed re-read mid-pass, relay after a pre-trigger task failure, failed drain after the trigger, ended-session moment starts one execution).
- `services/api/AGENTS.md`: the Moment job bullet names the unhandled relay, the guarded re-read and the guarded outbox calls.
- `docs/DECISIONS.md`: W15b item 2 (the relay's real lateness bound, 75 s below 90 s, and the AC-4.7 outlier), item 3 (catch-up 90), and one round-2 line under the rework section.
- `.rpi-tracking/changes/2026-12-31/wp4-moment-job-r1-changes.md`: this round.

### Removed

- None.

## Validation

### Baseline (before Phase 1)

- `uv run --directory services/api pytest tests/app/test_moment_service.py tests/app/test_outbox_drain.py tests/test_moment_job.py tests/test_settings.py tests/test_composition.py -q -p no:cacheprovider` — pass (round 0 code).

### Phase 1: The drain refuses a late snap_now row

- `uv run pytest tests/app/test_outbox_drain.py -q -p no:cacheprovider` — pass.
- `uv run mypy` — pass.
- `uv run pytest tests/app/test_moment_service.py -q -p no:cacheprovider` — pass (trigger test asserts `expires_at`).

### Phase 2: Settings

- `uv run pytest tests/test_settings.py -q -p no:cacheprovider` — pass. With `moment_pass_margin_seconds` set to 60 the new relation test fails (checked by a one-off call with a replaced `DEFAULTS`; nothing written).

### Phase 3: The rolling pass

- `uv run ruff check`, `uv run ruff format --check`, `uv run mypy` — pass.
- `uv run pytest tests/app/test_moment_service.py tests/test_moment_job.py -q -p no:cacheprovider` — the three expected failures after the rewrite (the old single-read window assertion, the pass test with real `asyncio.sleep`, the old report line), fixed by Steps 4.3 and 4.6 as planned; then pass.
- `uv run pytest tests/test_composition.py -q -p no:cacheprovider` — pass.

### Phase 4: Tests

- `uv run pytest tests/app/test_moment_service.py -q -p no:cacheprovider` — pass (25 cases).
- `uv run pytest tests/app/test_moment_service.py -k "lost_while or mid_run or lingers or dead_owner or no_device or lost_and" -rA` — 7 passed.
- Negative controls (Step 4.7, F-m5), each restored from saved bytes and checked byte-equal afterwards; the throwaway file `services/api/tests/app/test_zz_negctl_round0.py` was deleted with `unlink`, never by `git checkout`:
  - (a) round 0's single-read `run_once` patched into `MomentPass`, scenario of Step 4.2: **fails** — `assert set(triggers) == {str(a.moment_id), str(b.moment_id), str(c.moment_id)}` → `AssertionError: assert {'00000000-00...0000f15f0001'} == {...}` (only A fired; B and C lost).
  - (b) `_deliver`'s expiry check replaced by `if False:`: `test_a_row_past_its_expiry_is_given_up_without_a_send` **fails** — `assert await rig.drain(sender) == DrainReport(given_up=1)` → `DrainReport(sent=1, ...) != DrainReport(given_up=1, ...)`.
  - (c1) the AC-7.6 ended-session guard (`raise _SessionEnded` → `pass`): `test_an_ended_session_gets_no_push_and_no_event` **fails** — `assert outcome is early is MomentOutcome.SKIPPED_ENDED` → `<MomentOutcome.TRIGGERED_MISSED: 'missed'> is <MomentOutcome.SKIPPED_ENDED ...>`.
  - (c2) the AC-4.7 wait to `fire_at` removed: `test_it_triggers_at_fire_at_and_not_one_step_before` **fails** — `at = _triggered_at(rig.new_events(before)[0], ...)` → `IndexError: list index out of range` (the domain's not-before-`fire_at` check refused the early trigger, so no event).
  - (c3) the AC-4.10 missed record (`await self._missed(...)` → `pass`): `test_the_trigger_writes_one_event_and_one_exempt_snap_now_push` **fails** — `assert [e.type for e in events] == [MOMENT_TRIGGERED, MOMENT_MISSED]` → `['moment_triggered'] == [...]`.
  - `git status` after the controls: no stray file; the two mutated files' bytes equal the saved bytes.

### Phase 5: Decisions and S-2

- `grep -n "Two executions can overlap" docs/DECISIONS.md` — prints nothing.
- `grep -c "relayed=" docs/spikes/S-2.md` — 1 (step 5b).

### Phase 6: Project-wide validation

- `uv run --directory services/api ruff check` — pass.
- `uv run --directory services/api ruff format --check` — pass (347 files already formatted).
- `uv run --directory services/api mypy` — pass (331 source files).
- `uv run --directory services/api pytest tests/app/test_moment_service.py tests/app/test_moment_wake.py tests/azure tests/test_settings.py tests/test_tick.py tests/test_moment_job.py tests/app/test_outbox_drain.py tests/app/test_outbox.py tests/app/test_notify_policy_table.py tests/test_composition.py -q -p no:cacheprovider` — pass.
- `node infra/verify.mjs --self-test` — pass.
- `git -C C:/dev/af-wt/wp4-moment-job-r1 diff --cached --stat e316212 -- apps services/api/alembic/versions services/api/pyproject.toml services/api/uv.lock infra package.json package-lock.json` — only round 0's `infra/AGENTS.md`, `infra/main.bicep`, `infra/verify.mjs`; their blob hashes (`3c2bab99…`, `9167e70c…`, `8b0e7bce…`) equal STAGE-INPUT `since.dirty`, so round 1 changed no infra file.
- `node scripts/check.mjs` with the slice staged — **pass, exit 0**, first run, no retry ("check: all 18 steps ok (--fast)"; pytest 2689 passed in 1222 s; mobile 1819 passed). It ran before this log was staged; the secret scan was then rerun alone with the log staged.
- `node scripts/secret-scan.mjs` with this log staged — pass (1463 files, 0 findings).

### Round 2 (review r1 work list)

- `uv run pytest tests/app/test_moment_service.py tests/test_settings.py tests/test_moment_job.py tests/test_composition.py tests/app/test_moment_wake.py -q -p no:cacheprovider` — pass.
- `uv run ruff check`, `uv run ruff format --check` (347 files), `uv run mypy` (331 source files) — pass.
- Negative controls. Each file was copied to the scratchpad first, restored from that copy, and checked by `sha1sum -c` afterwards (both OK). `git checkout` was not used, because the round's edits were unstaged at the time:
  - (r2-a) `moment_late_catchup_seconds` set back to 60: `test_no_moment_is_lost_while_an_execution_runs[60]` **fails** — `assert set(triggers) == {...}` → C (`...f15f0003`) is missing, so it was lost.
  - (r2-b) re-read guard removed: `test_a_failed_reread_mid_pass_keeps_the_moments_in_flight` **fails** — `ConnectionError: synthetic read failure` escapes `run_once`.
  - (r2-c) the relay given `taken` again: `test_a_moment_whose_task_failed_before_its_trigger_is_relayed` **fails** — the `PassReport` differs (`relayed=0`).
  - (r2-d) `_bookkeep` re-raises: `test_a_failed_drain_after_the_trigger_still_writes_the_missed_record` **fails** — `ConnectionError: synthetic drain failure`.
- `node scripts/check.mjs` with the slice staged — **pass, exit 0**, first run, no retry ("check: all 18 steps ok (--fast)"; pytest 2694 passed in 552 s; mobile 1819 passed). It ran before this log's round-2 Validation entry was written; the secret scan was rerun alone afterwards with the log staged (below).
- `node scripts/secret-scan.mjs` with this log staged — pass (1463 files, 0 findings).
- Bounds: `git diff --cached --stat e316212 -- apps services/api/alembic services/api/pyproject.toml services/api/uv.lock infra` shows only round 0's infra files, which round 2 did not touch.

### Manual verification (pending human)

- The relay/linger handoff holds on the hosted scaler — How to verify: David runs `docs/spikes/S-2.md` step 5b with synthetic testers and reads the three new counts (executions per ring, relay-to-next-start within 60 s, moments lost = 0) — Status: **pending human verification**
- DECISIONS items 2, 3, 10, 11, 13 read true to the code — How to verify: the reviewer reads them against `services/api/cotraining/app/moment/service.py` — Status: **pending human verification**
- Negative controls recorded — How to verify: Phase 4 above lists five failing tests with their assertion lines — Status: **pending human verification** (recorded here; Review confirms)

## Rework 1

The work list is the carried review (STAGE-INPUT `reviewPath` is null; the round's steps are the plan's).

| Finding | Files changed | Note |
|---|---|---|
| F-C1 (Critical, RT1) | `app/moment/service.py`, `composition.py`, `settings.py`, `tests/app/test_moment_service.py`, `tests/test_settings.py`, `tests/test_composition.py`, `tests/test_moment_job.py` | Rolling pass, deadline, cut tail, relay, linger; fake-scaler overlap test; negative control (a) fails on a single-read pass |
| F-M1 (Major, RT2) | `app/outbox.py`, `app/moment/service.py`, `tests/app/test_outbox_drain.py`, `tests/app/test_moment_service.py` | `expires_at` in the payload, the drain refuses past it; dead-owner tests after and inside the window |
| F-m1 | `app/outbox.py`, `tests/app/test_outbox_drain.py` | A retry claimed after the expiry is given up (the claim-time check covers a row `give_up` could not cancel) |
| F-m2 | `composition.py` | PLACEHOLDER marker at `probe=NoCaptureYet()` |
| F-m3 | `app/moment/wake.py` | Docstring names the relay and the asserted margin |
| F-m4 | `settings.py`, `tests/test_settings.py` | `test_moment_pass_timing_relations` |
| F-m5 | this log | Five negative controls recorded with their assertion lines |
| F-m6 | `tests/app/test_moment_service.py` | Comment fixed; no-device case added |
| F-m7 | `app/moment/service.py`, `tests/app/test_moment_service.py` | The linger; one ring with nothing due starts one execution |
| F-m8 | none | Kept: `moment_wake_lead_seconds` stays for S-2's old rows (plan Open Decision 3) |
| RT15 (note) | `tests/app/test_moment_service.py` | Lost-and-skipped report test |

## Rework 2

Work list: `.rpi-tracking/reviews/2026-12-31/wp4-moment-job-r1-review.md` (STAGE-INPUT `reviewPath`, round 2). Its notes (RT15, RT18 and the others) are not findings and were left.

| Finding | Files changed | Note |
|---|---|---|
| F-M1 (Major; RT1, RT2, RT12, RT20) | `app/moment/service.py`, `tests/app/test_moment_service.py` | Re-read guarded, named by class, loop continues; `test_a_failed_reread_mid_pass_keeps_the_moments_in_flight` (reads 2 and 3 fail; M fires and gets `moment_missed`; report `failures=ConnectionError,ConnectionError`) |
| F-M2 (Major; RT9, RT10, RT11) | `settings.py`, `tests/test_settings.py`, `tests/app/test_moment_service.py`, `docs/DECISIONS.md` | Settings-only fix of the two the review offered: catch-up 90; relation `ack + reread + poll + start_budget < catchup`; `FakeScaler(start_delay=)`; overlap test at 0 and 60 s; DECISIONS item 2 numbers match the assertion |
| F-m1 (RT3) | `app/moment/service.py`, `tests/app/test_moment_service.py` | The relay excludes only handled moments; `test_a_moment_whose_task_failed_before_its_trigger_is_relayed` |
| F-m2 (RT4) | `app/moment/service.py`, `tests/app/test_moment_service.py` | `_bookkeep`; `test_a_failed_drain_after_the_trigger_still_writes_the_missed_record` |
| F-m3 (RT13) | `tests/app/test_moment_service.py` | `test_an_ended_session_moment_starts_exactly_one_execution` |
| F-m4 (RT14) | `tests/app/test_moment_service.py` | `_types_of` filters by the tail moment's id |
| F-m5 (RT22) | `docs/DECISIONS.md`, `tests/app/test_moment_service.py` | Documented as an expected AC-4.7 outlier (item 2); the overlap test's comment names it and asserts its lateness is at least the start delay |
| (docs) | `services/api/AGENTS.md` | Moment job bullet follows the code |

Stray? — for David: none. The untracked review log and findings log of round 1 are the reviewer's and were left as they were.

## Plan step status

The plan is read-only after its gate: every step's mark lives here, never in the plan file.

| Step | Status | Note |
|---|---|---|
| Step 1.1 | `[x]` | `app/outbox.py`: `EXPIRES`, `enqueue_push(expires_at=)` |
| Step 1.2 | `[x]` | `app/outbox.py`: `_read_payload` 3-tuple, fail closed; `_record_failure` |
| Step 1.3 | `[x]` | `app/outbox.py`: `_deliver` refuses past expiry; docstring |
| Step 1.4 | `[x]` | `tests/app/test_outbox_drain.py`: six cases plus two parametrisations (and an at-expiry case) |
| Step 1.5 | `[x]` | `app/moment/service.py` trigger passes `expires_at`; trigger test asserts it |
| Step 2.1 | `[x]` | `settings.py` two keys |
| Step 2.2 | `[x]` | `tests/test_settings.py` keys, count 118, relations test, comment |
| Step 3.1 | `[x]` | `MomentOutcome.CUT`, `run(..., deadline=)` |
| Step 3.2 | `[x]` | `MomentPass` rolling loop (see Deviations 1 and 2) |
| Step 3.3 | `[x]` | relay, `PassReport.cut`/`relayed`, `due = len(taken)` (see Deviation 1) |
| Step 3.4 | `[x]` | docstrings of `service.py`, `MomentPass`, `jobs/moment.py` |
| Step 3.5 | `[x]` | `wake.py` docstring |
| Step 3.6 | `[x]` | `composition.py` wake for the pass, placeholder comment (see Deviation 3) |
| Step 4.1 | `[x]` | `UnfiredMoments`, `FakeScaler` |
| Step 4.2 | `[x]` | `test_no_moment_is_lost_while_an_execution_runs` |
| Step 4.3 | `[x]` | linger, mid-run admission, two-close-moments read assertion |
| Step 4.4 | `[x]` | dead-owner tests; `services/api/AGENTS.md` updated (it described the pass's one read) |
| Step 4.5 | `[x]` | comment fix, no-device, lost-and-skipped |
| Step 4.6 | `[x]` | `tests/test_moment_job.py`, `tests/test_composition.py` |
| Step 4.7 | `[x]` | five negative controls, see Validation Phase 4 |
| Step 5.1 | `[x]` | `docs/DECISIONS.md` |
| Step 5.2 | `[x]` | `docs/spikes/S-2.md` step 5b |
| Step 6.1 | `[x]` | see Phase 6 |
| Step 6.2 | `[x]` | ruff format on the touched test files; three long lines wrapped |
| Step 6.3 | `[x]` | nothing beyond minor |
| Step 6.4 | `[x]` | bounds diff: round 0's infra only, unchanged |
| Step 4.8 (added) | `[x]` | Two extra pass tests: the deadline cut with no wake, and a failed relay named by class (see Deviation 5) |
| Rework 2: F-M1 (added) | `[x]` | `app/moment/service.py` guarded re-read; test |
| Rework 2: F-M2 (added) | `[x]` | `settings.py` catch-up 90; relation test; `FakeScaler` start delay; DECISIONS item 2 |
| Rework 2: F-m1 to F-m5 (added) | `[x]` | see `## Rework 2` |
| Rework 2: validation (added) | `[x]` | see Validation, Round 2 |

## Additional or Deviating Changes

1. The relay reads `due_moments` and rings only when a due moment is **not in the pass's `taken` set**, where the plan said `any_due`.
   - Reason: the real read keeps returning a moment of an ended session, because its status stays `scheduled` (DECISIONS item 4). With `any_due`, every pass that skipped such a moment would ring at its end, and executions would chain for up to the catch-up plus horizon (about 7 minutes). Every untaken moment still rings, so the handoff the plan wanted holds.
   - Trace: Step 3.3.
2. The loop stops reading once `now > admit_until` and then gathers its tasks, where the plan said to loop until the deadline. The tasks end by the deadline anyway, because the moments cut there.
   - Reason: no read after the admission limit could admit anything, so the result is the same with fewer reads.
   - Trace: Step 3.2.
3. `composition._queue_wake` holds the `AzureQueueWake` construction, and both `build_moment_wake` and `build_moment_pass` call it. The plan said to build it in `build_moment_pass` "exactly as `build_moment_wake` does". `build_moment_wake` now creates its engine after the wake guard, not before, and still returns `None` under the same conditions.
   - Reason: this avoids a second copy of the guard and the constructor arguments.
   - Trace: Step 3.6.
4. `MomentPass.wake` is a read-only property, so the composition test can check the wiring. The plan allowed "a read-only attribute".
   - Trace: Step 4.6.
5. Added tests beyond the plan:
   - `test_a_row_at_its_expiry_is_given_up` (the boundary `now == expiry`);
   - `test_a_pass_with_no_wake_relays_nothing_and_ends_by_its_deadline` (the pass ends exactly at its deadline, `CUT` writes no `moment_missed`);
   - `test_a_failed_relay_is_named_by_class_only`.
   - Reason: they pin the deadline and relay behaviour of Steps 3.1 to 3.3 directly.
   - Trace: Steps 1.4, 3.1 to 3.3.
6. The two existing pass tests (`test_a_pass_fires_two_close_moments_each_at_its_own_instant`, `test_a_pass_names_a_failed_moment_by_class_only`) now pass `sleep=rig.time.sleep`.
   - Reason: the pass now sleeps between reads, and with the default `asyncio.sleep` it would sleep for real.
   - Trace: Step 4.3.
7. In the overlap test, the per-moment trigger assertion comes first, so a lost moment names itself (negative control a), and `FakeScaler` asserts that at most one execution runs at any poll (Falsifiable Verification 2). The cut moment B's row is checked by its `expires_at` and by a drain after its window that sends nothing more. The plan said "not sendable after the deadline", but the row had already been sent inside its window, which is correct.
   - Trace: Steps 4.1 and 4.2.
8. `_read_payload` also catches `TypeError`, which `fromisoformat` raises for a non-string value.
   - Reason: a malformed row must fail closed, never crash the drain.
   - Trace: Step 1.2.
9. `services/api/AGENTS.md` was updated (the outbox payload keys and the Moment job bullet), because it described the pass as one read. Step 4.4 allowed this update.
10. Round 2, F-M2: of the review's two fixes, the settings-only one was taken (catch-up 90). Ringing the relay earlier, at the admission limit, does not close the gap alone: a moment due just after the limit is still about `ack` late at the deadline plus poll plus start (70 s > 60 s).
    - The relation test drops `moment_pass_margin_seconds` from the sum, because the relay rings by the deadline and the margin lies after it; it adds `moment_start_budget_seconds`, as the review asked.
    - Trace: review r1 F-M2.
11. Round 2, F-m1: the relay's exclusion set is now the moments whose task returned an outcome (`handled`), not every taken moment. A task that raised after its trigger committed is still not relayed in practice, because the real read no longer returns a fired moment.
    - Trace: review r1 F-m1.

## Blockers

None. Every plan step is marked `[x]` in `## Plan step status`, and nothing stopped progress in round 1 or round 2.

## Release Summary

Files changed in round 1: 13 source, test and doc files (`app/outbox.py`, `app/moment/service.py`, `app/moment/wake.py`, `jobs/moment.py`, `settings.py`, `composition.py`, five test modules, `services/api/AGENTS.md`, `docs/DECISIONS.md`, `docs/spikes/S-2.md`) plus this log. There is no migration, no dependency, no infra change and no `apps/` change. Deployment notes:

- The moment job's env already carries the queue variables (`tickEnv`), so the relay works without a Bicep change.
- A pass now re-reads the due window about every 5 s, up to 570 s: about 114 small indexed `ct_jobs` reads per execution.
- An idle execution lingers 30 s.
- A snap-now row has `expires_at` in its payload. Every other trigger's payload is byte-for-byte unchanged.
- Open for David:
  - the relay handoff on the hosted scaler is UNVERIFIED until S-2 step 5b;
  - a moment admitted in a pass's last 185 s gets no `moment_missed` (DECISIONS item 10);
  - the new settings' values are proposals;
  - the TECH-SPEC ADR-01 and THREAT-MODEL T22 record changes stay his.
- Round 2: 6 source, test and doc files plus this log (`app/moment/service.py`, `settings.py`, `tests/app/test_moment_service.py`, `tests/test_settings.py`, `services/api/AGENTS.md`, `docs/DECISIONS.md`). No infra, migration, dependency or `apps/` change.
  - `moment_late_catchup_seconds` is 90. The tick now rings for a moment up to 90 s overdue, and a relayed moment can fire up to about 75 s after `fire_at` (an expected AC-4.7 outlier, logged as `lateness_ms`). The value is a proposal for David with the others.
  - A failed outbox call after a trigger logs `moment: outbox call failed <Class>` and the run goes on.
