<!-- markdownlint-disable-file -->
<!-- skill: rpi-implement 1.0.4 | fc18a1a671ed | workflow: wf-wave run wf-wave-wp9-report-block-admin-r2 | agent: implement:wp9-report-block-admin-r2 -->
<!-- skill: fabrik-data 1.0.1 | 960379dedae6 | workflow: wf-wave run wf-wave-wp9-report-block-admin-r2 | agent: implement:wp9-report-block-admin-r2 -->
# Changes: wp9-report-block-admin-r2 (rework round 2: a block is pair-level, renew and Start respect it, report hardening)

**Related plan:** `.rpi-tracking/plans/2026-12-28/wp9-report-block-admin-r2-plan.md`
**Research:** `.rpi-tracking/research/2026-12-28/wp9-report-block-admin-r2-research.md`
**Work list:** `.rpi-tracking/reviews/2026-12-28/wp9-report-block-admin-review.md` (round 2: F-M3, F-M4, Minors F-m12 to F-m21)
**Implementation date:** 2026-12-28
**Cadence:** run-to-handoff (unattended wf-wave run, autonomy `pause`; no pause-per-phase was asked for)
**Worktree:** `C:/dev/af-wt/wp9-report-block-admin-r2`, branch `run/wp9-report-block-admin-r2`, base `0996608`, round 1 staged
**Verification source:** the repository's `CLAUDE.md` (`uv sync --project services/api`, `npm ci`, `node scripts/check.mjs`); both installs ran in this worktree.
**Skills:** rpi-implement and rpi-conventions read from the platform (`C:/dev/AgentFabrikken/AgentFabrikken/.claude/skills/`); fabrik-data applied because this round edits migration 0009 (one index). Header versions equal `SKILLS.lock.json` (rpi-implement 1.0.4 fc18a1a671ed, fabrik-data 1.0.1 960379dedae6, rpi-conventions 1.1.13 67c025802547).

## Summary

Rework round 2 fixes both open Majors and the Minors the task named, and keeps every round-1 fix. A block is now pair-level: `PactService.block` ends the route pact and every other pending, active or paused pact the blocker and the blocked person share (completed pacts stay as history), ends the live sessions of all of them, and writes one `user_blocked` event whose payload gains `pact_ids` (F-M4). `renew` refuses a blocked pair with `partner_left` (F-M3). The block locks the candidate pacts in id order and then each ended pact's locked weeks (`PlanningStore.lock_open_weeks`, new) before it reads live sessions, so a Start racing a block either is ended by it or is refused (F-m12), and two crossed blocks cannot deadlock. A blocker may report a checked-in session of the person they blocked from a pact they shared, including one the block ended (F-m19, task item 4). A duplicate report that loses its race to a report that then closes is filed in a second and last pass rather than answering 404 (F-m14); a second report with another reason is its own row (the open-report index of migration 0009 gains `reason`, F-m21); a hold on a closed report is allowed, documented and pinned by a test (F-m13). On mobile, `adminErrorKind(err, source)` tells a gone report (404 on a command) from signed-out (404 on the queue read). Tests were added for each, with a negative control each, and the round is recorded in `docs/DECISIONS.md` W10 as "Rework round 2" (decisions 17 to 20, amended 3, 5, 7, 13, follow-ups). Task items 3 (admin token cleared on member sign-out) and the profile half of 4 were already met by round 1 (`apps/mobile/lib/auth/session.ts:330-336`, `app/trust/commands.py` `_profile_pact`); they are kept, and the session test now clears the admin store in `afterEach`.

## Changes

### Added

- `.rpi-tracking/changes/2026-12-28/wp9-report-block-admin-r2-changes.md` — this log.

### Modified

- `services/api/cotraining/app/ports.py` — `PlanningStore.lock_open_weeks(pact_id)`; `TrustStore.find_open_report` takes `reason`; `insert_report` docstring names the reason.
- `services/api/cotraining/adapters/db/planning.py` — `_LOCK_OPEN_WEEKS` (`SELECT ... WHERE pact_id = :pact_id AND status = 'locked' ORDER BY id FOR UPDATE`) and `lock_open_weeks`; the `_LIVE_OF` comment corrected (`ct_api` may lock `pact_weeks`).
- `services/api/cotraining/adapters/db/trust.py` — `_INSERT_REPORT` `ON CONFLICT (reporter_id, target_kind, target_id, reason) WHERE status = 'open'`; `_FIND_OPEN_REPORT` and `find_open_report` filter on `reason`.
- `services/api/alembic/versions/0009_reports_blocks.py` — `ux_reports_open_target` on `(reporter_id, target_kind, target_id, reason) WHERE status = 'open'`; docstring. The migration stays 0009; downgrade unchanged.
- `services/api/cotraining/app/pact/commands.py` — `block` rewritten pair-level (candidates from `list_pacts_for`, `lock_pact` in id order, membership re-checked under the lock, `Leave` per shared running pact, one `blocks` row, `lock_open_weeks` then `live_sessions_of` per ended pact in id order, one event with `pact_ids`); `renew` refuses a blocked pair (`partner_left`); module and method docstrings.
- `services/api/cotraining/app/trust/commands.py` — `_blocked_from_pact` and the block branch of `_session_pact`; `file` passes the reason and retries once when the duplicate it met has closed; `place_hold` docstring (hold on a closed report, decision 20); module docstring.
- `services/api/tests/fakes.py` — `InMemoryPactStore.calls` (records `lock_pact`), `InMemoryPlanningStore.calls` (same list; records `lock_open_weeks` and `live_sessions_of`), fake `lock_open_weeks`, fake `find_open_report` with `reason`.
- `services/api/tests/app/test_pact_commands.py` — payload pin gains `pact_ids`; new `test_renew_refuses_a_pair_one_of_whom_blocked_the_other` (both directions), `test_a_block_ends_every_running_pact_the_pair_shares`, `test_a_block_locks_pacts_in_id_order_and_open_weeks_before_reading_live_sessions`.
- `services/api/tests/app/test_trust_commands.py` — the same-reason duplicate case now uses the same reason; new `test_block_then_report_a_session_from_the_pact_the_block_ended`, `..._from_a_second_pact_the_block_ended`, `test_a_left_member_without_a_block_still_cannot_report_a_session`, `test_a_duplicate_that_loses_to_a_closed_report_files_a_new_report`, `test_a_second_report_with_a_different_reason_is_recorded`, `test_a_hold_can_be_placed_and_released_on_a_closed_report`.
- `services/api/tests/app/test_stats_service.py` — new `test_the_recap_does_not_count_a_session_ended_in_a_second_blocked_pact_as_missed`.
- `services/api/tests/http/test_pact_routes.py` — new `test_a_block_ends_every_shared_pact_and_renew_answers_partner_left`.
- `services/api/tests/http/test_report_routes.py` — new `test_block_then_report_a_session_round_trip`.
- `services/api/tests/db/test_planning_store.py` — new `test_lock_open_weeks_returns_only_locked_weeks_in_id_order` (as `ct_api`).
- `services/api/tests/db/test_trust_store.py` — `find_open_report` calls with the reason; new `test_two_open_reports_with_different_reasons_coexist_and_the_same_reason_conflicts`.
- `services/api/tests/db/test_reports_migration.py` — a second reason on the same open target inserts; the index definition includes `reason`.
- `services/api/tests/db/test_trust_events.py` — `user_blocked` payload pin gains `pact_ids`; the duplicate case uses the same reason, and another reason writes one more report.
- `apps/mobile/lib/api/admin.ts` — `AdminErrorKind` gains `gone`; `AdminCallSource`; `adminErrorKind(err, source = 'queue')`: a 404 is `signed-out` from the queue and `gone` from a command; header comment.
- `apps/mobile/lib/api/admin.test.ts` — queue 404 vs command 404.
- `apps/mobile/features/admin/AdminReportsScreen.tsx` — the row reads command errors with `'command'`, the queue with `'queue'`; header comment. No new copy (`admin.commandError` is reused).
- `apps/mobile/features/admin/AdminReportsScreen.test.tsx` — Google mock controllable per case; new Google admin sign-in case; the disabled Close is pressed and sends nothing; the old "a 404 from a command drops the token too" case is split into "gone report keeps the token and the queue is read again", "claim lost: the queue re-read answers 404, token null, sign-in shows", and "a gone report the re-read still lists shows the command-error line and keeps the token".
- `apps/mobile/lib/auth/session.test.ts` — `afterEach` clears `useAdminSession`; the manual clear in the last F-M1 case is dropped.
- `docs/DECISIONS.md` — W10 section only: decisions 3, 5, 7 and 13 amended; "### Rework round 2" with decisions 17 to 20; follow-ups extended.
- `services/api/AGENTS.md`, `apps/mobile/AGENTS.md` — the block, renew, report and admin-404 rules as they now are.

### Removed

- None.

## Validation

### Phase 1: Store seams

- `uv run --directory services/api mypy` — pass (217 source files) after the call sites took the reason.
- `uv run --directory services/api pytest tests/db/test_planning_store.py tests/db/test_trust_store.py tests/db/test_reports_migration.py tests/db/test_migration.py` — pass.

### Phase 2 and 3: Pact service and its tests

- `uv run --directory services/api pytest tests/app/test_pact_commands.py` — pass (the existing block, leave and renew cases included).
- `uv run --directory services/api pytest tests/app/test_stats_service.py -k "blocked_pact or block_ended"` — pass.
- `uv run --directory services/api pytest tests/http/test_pact_routes.py tests/http/test_report_routes.py` — pass.

### Phase 4: Report service

- `uv run --directory services/api pytest tests/app/test_trust_commands.py` — pass.

### Phase 5: Mobile

- `npx jest features/admin lib/api/admin.test.ts` (in `apps/mobile`) — pass, 21 tests.
- `npx jest lib/auth/session.test.ts` — pass, 32 tests.
- `npm run typecheck -w @cotraining/mobile` — pass; `npm run lint -w @cotraining/mobile` — pass (zero warnings).

### Phase 7: Project-wide validation

- `uv run --directory services/api pytest` (full, first run) — the new and changed fake and HTTP tests passed; one real failure, `tests/db/test_trust_events.py::test_each_report_and_admin_command_writes_exactly_one_event`, which still expected a different reason to be a duplicate (fixed: same reason is the duplicate, another reason one more report). The other failures and errors of that run were `InternalError ... setting the password of role ct_owner failed (SQLSTATE XX000)`: a sibling slice's concurrent run on the shared compose Postgres, as the task warned. Waited and reran the affected files (`test_trust_events.py`, `test_stats_migration.py`, `test_trust_store.py`, `test_trigger.py`, `test_planning_store.py`, `test_reports_migration.py`): 55 passed.
- `node scripts/check.mjs` with the slice staged (`git add` of every changed path but the research and plan, which this stage may not touch) — pass, exit 0: `check: all 18 steps ok (--fast)`; pytest 1966 passed, mobile 91 suites / 1425 tests passed, secret scan, ruff, ruff format, mypy, scan, contracts, mobile lint and typecheck, web steps and infra verify all ok. No XX000 in this run.

### Rework 2 negative controls

Method, as round 1: save the file's bytes, apply the patch below, run the named tests, record the failing lines, write the saved bytes back, compare sha256 (all `restored=ok`), and compare `git status --porcelain` before and after the whole run (identical). Runner kept outside the repository (scratchpad), so nothing of it is in the tree.

| Control | Patch (one change unless stated) | Tests run | Result |
|---|---|---|---|
| c1 | `pact/commands.py` renew: `if await uow.trust.blocked_between(...)` -> `if False and ...` | renew_refuses, renew_answers_partner_left | 3 fail: both directions of `test_renew_refuses_a_pair_one_of_whom_blocked_the_other`, `test_a_block_ends_every_shared_pact_and_renew_answers_partner_left` |
| c2 | `pact/commands.py` block: `if other_id == pact_id or other.status not in running:` -> `if True:` (route pact only) | every_running_pact, every_shared_pact, second_blocked_pact | 3 fail: `test_a_block_ends_every_running_pact_the_pair_shares`, the second-pact recap test, the HTTP two-pact test |
| c3 | `pact/commands.py` block: `await uow.planning.lock_open_weeks(ended_id)` -> `pass` | locks_pacts | 1 fail: `test_a_block_locks_pacts_in_id_order_and_open_weeks_before_reading_live_sessions` |
| c4 | `stats/service.py`: `and s.missed_reason != SessionMissedReason.PACT_ENDED.value` -> `and True` | second_blocked_pact | 1 fail: `test_the_recap_does_not_count_a_session_ended_in_a_second_blocked_pact_as_missed` |
| c5 | `trust/commands.py` `_blocked_from_pact`: `if await uow.trust.find_block(...) is None:` -> `if True:` | block_then_report_a_session | 3 fail: both service cases and `test_block_then_report_a_session_round_trip` |
| c6 | `trust/commands.py` file: the retry's `if receipt is None:` -> `if False:` | loses_to_a_closed | 1 fail: `test_a_duplicate_that_loses_to_a_closed_report_files_a_new_report` |
| c7 | `tests/fakes.py` `find_open_report`: compare `r.reason` with itself (reason ignored) | different_reason | 1 fail: `test_a_second_report_with_a_different_reason_is_recorded` |
| c8 | `trust/commands.py` place_hold: refuse a non-open report with 409 `report_closed` (two added lines) | closed_report | 1 fail: `test_a_hold_can_be_placed_and_released_on_a_closed_report` |
| c9 | `0009_reports_blocks.py`: the index without `reason` | constraints, different_reasons (DB) | 2 fail: `test_reports_migration.py::test_the_constraints_hold`, `test_trust_store.py::test_two_open_reports_with_different_reasons_coexist_and_the_same_reason_conflicts` |
| c10 | `adapters/db/planning.py`: `_LOCK_OPEN_WEEKS` without `AND status = 'locked'` | lock_open_weeks (DB) | 1 fail: `test_lock_open_weeks_returns_only_locked_weeks_in_id_order` |
| m3 (mobile) | `lib/api/admin.ts`: a 404 is always `signed-out` | `jest lib/api/admin.test.ts features/admin` | 3 fail: the `adminErrorKind` unit case, "a 404 from a command is a gone report ...", "a 404 from a command on a report the re-read still lists ..." |
| m4 (mobile) | `AdminReportsScreen.tsx` Close: `disabled={false}` and the press handler without its outcome guard (two lines: either guard alone stops the call) | `-t "Close needs an outcome"` | 1 fail: "Close needs an outcome first ..." (the disabled press sent a close) |
| m5 (mobile) | `AdminReportsScreen.tsx`: `{google === 'ready' && (` -> `{false && (` | `-t Google` | 1 fail: "signs in with Google when it is set up, and lists the queue" |
| m6 (mobile) | `features/admin/queries.ts`: `onSettled` reads nothing again | `-t "claim is lost"` | 1 fail: "a 404 from a command when the claim is lost ..." |

No negative control for the `session.test.ts` `afterEach` (F-m18): it is test hygiene with no behaviour to break; removing it fails nothing while every case passes, which is the point of the fix (a failing case no longer leaks its admin token into the next).

### Manual verification (pending human)

- Every negative control is recorded with its failing line and a matching restore — How to verify: read the table above — Status: **pending human verification**.
- DECISIONS W10 carries "Rework round 2" with 17 to 20 and the follow-ups, and no other section changed — How to verify: `git -C C:/dev/af-wt/wp9-report-block-admin-r2 diff -U0 docs/DECISIONS.md` (hunks only at lines 768 to 792, all inside W10) — Status: **pending human verification**.
- No file under `scripts/spikes/` or `infra/` changed, and no migration 0010 exists from this slice — How to verify: `git -C <wt> status --porcelain` — Status: **pending human verification**.

## Rework 2

Rework round 2 of the slice (the review's round 2). One row per item of the task's work list.

| Finding or item | Files changed | Note |
|---|---|---|
| F-M3 renew re-forms a blocked pair (task 1) | `app/pact/commands.py`, tests | `blocked_between` over the current members before any write; 409 `partner_left`; decision 18 |
| F-M4 a block ends one pact only (task 2) | `app/pact/commands.py`, `ports.py`, `adapters/db/planning.py`, `tests/fakes.py`, tests | every shared pending, active or paused pact ends; completed stays; one event with `pact_ids`; decision 17 |
| Task 3 admin token on member sign-out | `lib/auth/session.test.ts` | already met in round 1 (`session.ts:330-336`); kept; `afterEach` added (F-m18) |
| Task 4 / F-m19 block then report a session | `app/trust/commands.py`, tests | profile path already met (decision 14); session path added; decision 19 |
| F-m12 Start racing a block | `app/pact/commands.py`, `ports.py`, `adapters/db/planning.py` | pacts in id order, then `lock_open_weeks`, then live sessions; decision 17 |
| F-m13 hold on a closed report | `app/trust/commands.py` (docstring), test | allowed and documented; decision 20 |
| F-m14 duplicate loses its race | `app/trust/commands.py`, test | second and last pass; decision 20 |
| F-m21 second reason dropped | `0009_reports_blocks.py`, `adapters/db/trust.py`, `ports.py`, `tests/fakes.py`, tests | the index and the lookup include `reason`; decision 3 |
| adminErrorKind gone vs signed-out | `lib/api/admin.ts`, `AdminReportsScreen.tsx`, tests | decision 13 |
| week_recap guards pact_ended | `tests/app/test_stats_service.py` | guard existed (`stats/service.py:277-285`); second-pact test added |
| Tests named by the task | screen and unit tests | Block on a paused pact with a partner, the partner-who-left block-open absence, the admin command-error line and 409 path existed from round 1 (kept); added: the disabled Close press, the admin store `afterEach`, the Google admin path test (F-m15), the token-null assert on a lost claim (F-m16) |
| Named follow-ups | `docs/DECISIONS.md` | admin queue paging, `getReport`'s caller, the Google admin path as behaviour, erasure reading `legal_hold` through a port (wp9-erasure-export-retention-r2) |

## Plan step status

The plan is read-only after its gate: every step's mark lives here, never in the plan file.

| Step | Status | Note |
|---|---|---|
| Step 1.1 | `[x]` | `ports.py` `lock_open_weeks` |
| Step 1.2 | `[x]` | `adapters/db/planning.py` |
| Step 1.3 | `[x]` | `tests/fakes.py`: no call log existed, so `calls` was added to the pact store and shared by the planning store |
| Step 1.4 | `[x]` | `0009_reports_blocks.py` index with `reason` |
| Step 1.5 | `[x]` | `adapters/db/trust.py`, `ports.py`, `tests/fakes.py` |
| Step 2.1 | `[x]` | `app/pact/commands.py` `block` |
| Step 2.2 | `[x]` | `app/pact/commands.py` `renew` |
| Step 2.3 | `[x]` | module docstring |
| Step 3.1 | `[x]` | renew test, both directions |
| Step 3.2 | `[x]` | see Additional or Deviating Changes (paused pact without a live session) |
| Step 3.3 | `[x]` | payload pin |
| Step 3.4 | `[x]` | lock-order test |
| Step 3.5 | `[x]` | `tests/http/test_pact_routes.py` |
| Step 3.6 | `[x]` | `tests/db/test_planning_store.py` |
| Step 3.7 | `[x]` | `test_trust_events.py`, `test_trust_store.py`, `test_reports_migration.py` |
| Step 3.8 | `[x]` | `test_stats_service.py` |
| Step 4.1 | `[x]` | `_session_pact` block branch |
| Step 4.2 | `[x]` | duplicate retry, reason |
| Step 4.3 | `[x]` | `place_hold` docstring |
| Step 4.4 | `[x]` | trust module docstring |
| Step 4.5 | `[x]` | session block-then-report tests and HTTP round trip |
| Step 4.6 | `[x]` | duplicate and reason tests |
| Step 4.7 | `[x]` | closed-report hold test |
| Step 5.1 | `[x]` | `admin.ts` |
| Step 5.2 | `[x]` | `AdminReportsScreen.tsx` |
| Step 5.3 | `[x]` | `admin.test.ts` |
| Step 5.4 | `[x]` | `AdminReportsScreen.test.tsx`; see Additional or Deviating Changes |
| Step 5.5 | `[x]` | `session.test.ts` |
| Step 6.1 | `[x]` | `docs/DECISIONS.md` W10 only |
| Step 6.2 | `[x]` | both AGENTS.md files |
| Step 7.1 | `[x]` | negative controls table above |
| Step 7.2 | `[x]` | `node scripts/check.mjs` |
| Step 7.3 | `[x]` | ruff format, one mypy annotation and one lambda typing fix in the new tests |
| Step 7.4 | `[x]` | nothing beyond minor |
| Step 3.7a (added) | `[x]` | `test_trust_events.py` duplicate case moved to the same reason; see Additional or Deviating Changes |

## Additional or Deviating Changes

- Step 3.2: the plan had live sessions in an active P1 and a paused P2. A paused pact cannot have a live session (Start requires an active pact), so the test has two active pacts with a live session each (P1, P2), a paused P3, a pending P4, a completed P0 and A's pact with C (P5).
  - Reason: the plan's setup is not reachable through the commands. Trace: Step 3.2.
- Step 3.2: P0 is set to `completed` by writing the fake's row, because completion is due weeks after the other pacts' first week; the block only reads the status. The renew test (3.1) completes its pact through `complete_due`, the real path.
  - Reason: keep one clock for the two-pact setup. Trace: Step 3.2.
- Step 5.4: the plan's "gone report ... shows the command-error line" could not be shown while the queue re-read is pending: react-query awaits the mutation's `onSettled` (the re-read) before it exposes the error. The split is therefore three cases: a gone report leaves the list and the token stays; a lost claim signs out on the re-read (token null); and a gone report the re-read still lists shows the command-error line and keeps the token.
  - Reason: how `useMutation` settles. Trace: Step 5.4.
- `tests/db/test_trust_events.py` duplicate case: it filed a second report with another reason and expected the first receipt; under decision 3 as amended that is a new report. It now files the same reason for the duplicate and checks that another reason writes one more report.
  - Reason: the full suite caught it; the plan named only the payload pin in this file. Trace: Step 3.7 (added 3.7a).
- `adapters/db/planning.py` `_LIVE_OF` comment said `ct_api` may not lock week rows; it may (`UPDATE (locked_at, status)` on `pact_weeks`, revision 0005), and `lock_open_weeks` relies on it. Comment corrected.
  - Reason: a stale statement next to the changed code. Trace: Step 1.2.
- `ReportRow` keeps its `signed-out` effect although a command error never maps to `signed-out` now: only the queue read signs out; the effect stays as the one place a row would hand a sign-out up.
  - Reason: smallest change. Trace: Step 5.2.

## Blockers

None.

## Release Summary

24 files changed in the worktree on top of the staged round 1, plus this log (no new source file). API: the block is pair-level and takes pact locks in id order and then week locks (`lock_open_weeks`, a new `PlanningStore` method with its SQL and fake); renew refuses a blocked pair; block-then-report covers sessions; report filing keys open duplicates by reason and retries once after a lost race. Migration 0009 changed in one index (`ux_reports_open_target` gains `reason`): 0009 is unreleased and unlanded, so no database holds its rows; a developer database already at 0009 needs `alembic downgrade 0008` then `upgrade head` (the downgrade refuses while trust rows exist; then delete them by hand, local synthetic data only). No contract change (`packages/contracts` untouched: no route or schema changed; the event payload is not in the contract). Mobile: `adminErrorKind` takes the call's source. No deploy, migration against anything but localhost, az, gh, eas or remote call was made; nothing under `scripts/spikes/` or `infra/` changed; no 0010. Recommendation for the review gate: review F-M3 and F-M4 against decisions 17 and 18, the lock-order argument in decision 17, and David's open choices (hold on a closed report; W5 decision 9).
