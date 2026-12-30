<!-- markdownlint-disable-file -->
<!-- skill: rpi-implement 1.0.4 | fc18a1a671ed | workflow: wf-wave run wf-wave-wp6-projections-replay-ledger | agent: implement:wp7-triggers-nudges -->
<!-- skill: fabrik-data 1.0.1 | 960379dedae6 | workflow: wf-wave run wf-wave-wp6-projections-replay-ledger | agent: implement:wp7-triggers-nudges -->
# Changes: wp7-triggers-nudges (full trigger table, quiet-hours wiring, nudges and call-outs, outbox only)

**Related plan:** `.rpi-tracking/plans/2026-12-30/wp7-triggers-nudges-plan.md`
**Implementation date:** 2026-12-30
**Cadence:** run-to-handoff (unattended `/wf-wave` stage; STAGE-INPUT `autonomy: pause` names the gates around the stage, not a pause between plan phases)

Worktree `C:/dev/af-wt/wp7-triggers-nudges` of `C:/dev/cotraining`, branch `run/wp7-triggers-nudges`, base `ea24027`. Paths are relative to the worktree. Verification is this repository's own (`node scripts/check.mjs`, worktree `CLAUDE.md`), never the platform's chain. Nothing was committed, pushed or deployed; no `az`, `gh` or `eas` call; no git remote.

## Summary

The slice adds the full 20-trigger table (`cotraining.domain.notify.POLICY`: recipient, timing kind, quiet policy, opt-out class, with a completeness test), a third quiet policy `silent` (a partner's live snap is never held; inside the window the drain sends it with `PushMessage.silent`), the tick's reminder step `NotifyTick` (plan not set, slot starting, partner due, slot overdue, day ending, verification pending, rescue expiring, week closed: each judged when due under the week's lock, one `reminder_queued` event per reminder, with catch-up bounds), the `session_started` producer in `CheckInService.start`, and server-side nudges and call-outs (`POST /v1/pacts/{pact_id}/nudges`, `POST /v1/sessions/{session_id}/call-out`) over a new `partner_nudges` table (revision 0013, `down_revision` 0010, `HEAD_REVISION` 0013). Everything ends in the existing `notification_outbox`; the push sender stays the stub port (no adapter, no provider call, no new dependency, D6/D10). `snap_now`, `partner_live_snap`, `chat_message` and `reaction` are defined and wired to nothing, with the AC-7.6 guard `may_send_snap_now` tested and their producers named as follow-ups. Copy comes from `wp7-trigger-copy`'s catalogue, rotated by the recipient's earlier rows of the trigger. The slice's own section is `docs/DECISIONS.md` "W12a decisions (slice wp7-triggers-nudges, 2026-12-30)".

Rework round 2 (review of 2026-12-30). A `hold` reminder that quiet hours would release at or after its catch-up bound is no longer enqueued (`Window.sendable_at`, F-M1). `day_ending` waits for a slot later than 20:00 (F-m1). A concurrent-nudge database test proves the daily limit (F-m4). The unused `call_out_allowed` is removed (F-m6). F-m2, F-m3 and F-m5 are decided in DECISIONS item 16. `node scripts/check.mjs` exited 0 with the slice staged (F-M2).

## Changes

### Added

- `services/api/alembic/versions/0013_partner_nudges.py` — revision 0013 on 0010: `partner_nudges` (kind CHECK, session only on a call-out, not to oneself), one call-out per session (partial unique index), the daily-count index; `ct_api` SELECT, INSERT, `ct_readonly` SELECT, literals only; downgrade refuses while a row exists (recovery path in the docstring)
- `services/api/cotraining/domain/notify.py` — `Recipient`, `Timing`, `TriggerRule`, `POLICY` (read-only, one row per trigger), `Window` and the due-instant functions, `nudge_allowed`, `call_out_refusal`/`call_out_allowed` (`CallOutRefusal` codes), `may_send_snap_now`
- `services/api/cotraining/app/notify/__init__.py` — package docstring
- `services/api/cotraining/app/notify/model.py` — event types (`reminder_queued`, `nudge_sent`, `call_out_sent`), kind codes, `NotifyCode` refusal codes
- `services/api/cotraining/app/notify/tick.py` — `NotifyTick`: eight reminder steps, each listing open windows then one `run_command` per reminder and recipient under the week's lock; `steps()` for the beat
- `services/api/cotraining/app/notify/service.py` — `NudgeService.nudge` (limit counted under the pact's row lock) and `.call_out` (under the week's lock), `NudgeView`
- `services/api/cotraining/adapters/db/nudges.py` — `SqlNudgeStore` (`ON CONFLICT DO NOTHING` on the call-out index, `count_sent`, `called_out`)
- `services/api/cotraining/http/nudges.py` — the two routes (201 `NudgeResponse`, 409 stable codes, 404 shared body via `require_member`/`require_session_member`, no request body)
- `services/api/tests/app/notify_support.py` — `NotifyWorld` (CheckInWorld plus the nudge store, the tick and the service)
- `services/api/tests/domain/test_notify.py` — due instants in two zones and across a DST change, catch-up bounds, nudge and call-out limits, the snap-now guard
- `services/api/tests/app/test_notify_policy_table.py` — completeness against `Trigger` and `CATALOGUE`, a producer test named per wired trigger, the unwired set, AC-7.3 policies and opt-outs, recipients
- `services/api/tests/app/test_notify_tick.py` — per scheduled trigger: recipient, due instant, not before, not after the bound, once (second beat and stale replay add nothing), skipped when the condition no longer holds; rotation; paused pact
- `services/api/tests/app/test_nudges.py` — three nudges then `nudge_limit_reached`, per sender, reset on the partner's next local day; call-out at 59/60 min, once, not once started, not one's own, non-member 404; refusals write nothing
- `services/api/tests/http/test_nudge_routes.py` — 201 bodies without text, 409 codes, shared 404, a sent custom text stored nowhere, 401 without a token
- `services/api/tests/db/test_nudge_migration.py` — owner, CHECKs, the call-out index, grants per role, downgrade refusal and 0010 round trip, head via `HEAD_REVISION`
- `services/api/tests/db/test_nudge_store.py` — `SqlNudgeStore` as `ct_api`
- `services/api/tests/db/test_notify_events.py` — database twins: each reminder step as `ct_jobs` (one event and one row, a second run none), `session_started`, nudge and call-out as `ct_api` (one event, one row, one push; refusals none), payloads ids only

### Modified

- `services/api/cotraining/domain/quiet_hours.py` — `QuietPolicy.silent`; pure `in_quiet_window`; `release_at` returns the due instant for every non-`hold` policy; docstring points at `domain.notify`
- `services/api/cotraining/app/outbox.py` — `dedupe_key(..., occasion=None)` (unchanged key without one); `enqueue_push(..., occasion=None)`; the drain sends a `silent` row inside the window with `PushMessage.silent=True`; module docstring names the W12a producers
- `services/api/cotraining/app/ports.py` — `UnitOfWork.nudges`, `OutboxStore.count_kind`, `PushMessage.silent` (repr unchanged), `NudgeRecord`, `NudgeStore`
- `services/api/cotraining/app/events.py` — `_HandlerView.nudges`
- `services/api/cotraining/adapters/db/outbox.py` — `SqlOutboxStore.count_kind`
- `services/api/cotraining/adapters/db/uow.py` — `nudges` property
- `services/api/cotraining/adapters/db/grants.py` — `partner_nudges` rows of the matrix
- `services/api/cotraining/app/erasure/model.py` — `PERSONAL_DATA_MAP["partner_nudges"]` (`sender_id`, `recipient_id` pseudonym; `kind` not personal)
- `services/api/cotraining/settings.py` — `NotifySchedule` and the one key `notify_schedule`
- `services/api/cotraining/composition.py` — `Container.nudges`, `build_notify_tick`
- `services/api/cotraining/jobs/tick.py` — the `notify` step (after check-in, before retention and the drain) and its log line in `beat_loop`, `run_tick`, `main`; docstring
- `services/api/cotraining/http/__init__.py` — `include_router(nudges.router)`; docstring
- `services/api/cotraining/app/checkin/commands.py` — `push` takes its quiet policy from `notify.POLICY` and gains `rotate` (default off, so the W7 producers keep variant 0); `start` enqueues `session_started` to the partner with `rotate=True`; docstring
- `services/api/tests/fakes.py` — `InMemoryNudgeStore`/`NudgeTables`, `FakeUnitOfWork(nudges=...)` with snapshot and rollback, `InMemoryOutboxStore.count_kind` (`RecordingPushSender` keeps `PushMessage`, so `silent` is recorded with no change)
- `services/api/tests/db/support.py` — `HEAD_REVISION = "0013"`
- `services/api/tests/app/test_outbox.py` — characterisation (Step 0.3), occasion keys, a silent enqueue, `count_kind`
- `services/api/tests/app/test_outbox_drain.py` — silent inside the window sent silently, not held; outside with sound; hold still held; repr
- `services/api/tests/domain/test_quiet_hours.py` — `silent`; `in_quiet_window` across midnight, same-day, empty, zones, naive instant
- `services/api/tests/db/test_outbox_store.py` — `count_kind` as `ct_api` and `ct_jobs`; a silent row sent silently as `ct_jobs`
- `services/api/tests/db/test_checkin_events.py` — the outbox count after two Starts gains the two `session_started` rows (2 + 4 + 2)
- `services/api/tests/app/test_checkin_commands.py` — the Start test now expects exactly one `session_started` row for the partner; new tests: once, and a re-proof adds nothing; the second Start's copy rotates
- `services/api/tests/test_settings.py` — names count 100 to 101; `notify_schedule` defaults; the schedule's numbers in the scan set
- `services/api/tests/test_tick.py` — `main`'s fake takes `notify`; the reminder step's order, failure logging, `run_tick`, and `build_notify_tick` with and without a database
- `services/api/tests/http/conftest.py` — `container_for` passes `nudges`
- `services/api/tests/http/test_pact_membership.py` — `MEMBER_ROUTES` gains the nudge route
- `services/api/tests/http/test_session_membership.py` — `SESSION_ROUTES` gains the call-out route
- `packages/contracts/openapi.json`, `packages/contracts/src/schema.d.ts` — regenerated (`npm run generate -w @cotraining/contracts`)
- `docs/DECISIONS.md` — "W12a decisions (slice wp7-triggers-nudges, 2026-12-30)", 15 items, before "David's decisions"
- `services/api/AGENTS.md` — overview, boundaries, the tick's beat, the adapters, the Outbox convention and a new "Triggers, nudges and call-outs" convention

### Removed

- None.

## Validation

### Phase 0: Install and characterise

- `uv sync --project services/api` — pass; `npm ci` — pass; `git status --short` afterwards showed no lockfile change (only the untracked research and plan)
- Baseline `node scripts/check.mjs` before any edit — exit 1. Every step ok (secret scan, scripts tests, infra verify self-test, infra verify, uv sync, ruff check, ruff format, mypy, pytest 2135 passed, scan, contracts, mobile lint, mobile typecheck) except `mobile test`: one jest timeout, `components/PactBand.test.tsx` "StreakChip ... draws {"state":"building","weeks":3}" ("Exceeded timeout of 5000 ms"). The slice touches no `apps/` file; recorded as pre-existing, a load-dependent flake while parallel slices run
- `uv run --directory services/api pytest tests/app/test_outbox.py` with the two characterisation tests on the unedited code — pass (10 passed)

### Phase 1: Policy, quiet hours and settings (pure)

- `pytest tests/domain/test_quiet_hours.py` — pass (26)
- `pytest tests/test_settings.py` — pass; `python -m tools.scan` — clean (the new 720, 1080, 1200 join the reference set; no literal elsewhere matched)
- `tests/domain/test_notify.py` written first and run red: `ImportError: cannot import name 'notify' from 'cotraining.domain'` (collection error), then `domain/notify.py`; `pytest tests/domain/test_notify.py tests/domain/test_quiet_hours.py` — pass (49)

### Phase 2: Ports, outbox and fakes

- `uv run mypy` — pass (strict)
- `pytest tests/app/test_outbox.py tests/app/test_outbox_drain.py` — pass (48), the Step 0.3 characterisation included
- `pytest tests/app` — pass after the one Start assertion changed (Step 4.4)

### Phase 3: Migration, store, grants, erasure

- `pytest tests/test_alembic_revisions.py tests/db/test_grants.py tests/db/test_erasure_coverage.py tests/db/test_migration.py tests/db/test_migration_admin.py tests/db/test_uow.py` — pass (71)
- `git grep -n '"0010"' -- services/api/tests` — only `tests/db/support.py` held it, now `"0013"`; the new migration test names 0010 only as the downgrade target

### Phase 4 and 5: Producers, service, tick, routes, wiring, tests

- `pytest tests --ignore=tests/db` — pass after the two membership tables gained the new routes
- `pytest tests/app/test_notify_tick.py tests/app/test_nudges.py tests/app/test_notify_policy_table.py tests/app/test_checkin_commands.py` — pass
- `pytest tests/test_tick.py tests/http` — pass
- DB twins: see Phase 7

### Phase 6: Contracts and docs

- `npm run generate -w @cotraining/contracts` — wrote both files; `npm run check -w @cotraining/contracts` — "committed client is current and type-checks"
- `git grep -n "W12a decisions (slice wp7-triggers-nudges" -- docs/DECISIONS.md` — line 899
- `git grep -n "partner_nudges" -- services/api/AGENTS.md` — present
- `docs/STORE-METADATA.md` read: row "User content: other user content (messages) | Chat messages, reactions, nudges | No | Yes" already plans nudges; this build has no nudge screen (no `apps/` change), so no answer changes now. Not edited; recorded in DECISIONS item 13 for David

### Negative controls (run once, restored from a byte copy and compared with `filecmp`; sha1 of both files equal before and after)

- One `POLICY` row removed (`week_closed`) — `tests/app/test_notify_policy_table.py` fails (AssertionError); restored byte-identical
- Nudge limit off by one (`<` to `<=`) — `tests/domain/test_notify.py` and `tests/app/test_nudges.py` fail; restored byte-identical
- `silent` held (`release_at` treats only `exempt` as never held) — `tests/domain/test_quiet_hours.py` and `tests/app/test_outbox_drain.py` fail; restored byte-identical
- Call-out unlocked a minute early — `tests/domain/test_notify.py` and `tests/app/test_nudges.py` fail; restored byte-identical

### Phase 7: Project-wide validation

The slice is staged (`git add -A -- services packages docs`, 47 paths; nothing committed). `node scripts/check.mjs` was run four times with the slice staged, while parallel W12a slices and other sessions ran the API's database tests against the same compose Postgres:

| Run | Steps before pytest | pytest | Classification of every failure and error |
|---|---|---|---|
| 1 | all ok | 27 failed, 2214 passed, 42 errors | 69 of 69 carry the concurrent-run signature (SQLSTATE XX000 setting the password of `ct_owner`, a `pg_authid_rolname_index` race, or "role ct_owner cannot be dropped because some objects depend on it") |
| 2 | all ok | 16 failed, 2218 passed, 48 errors | 64 of 64 concurrent-run |
| 3 | all ok | 26 failed, 2204 passed, 55 errors | 81 of 81 concurrent-run |
| 4 | all ok | 25 failed, 2171 passed, 89 errors | 114 of 114 concurrent-run |

`check.mjs` stops at the first failed step, so in those runs it did not reach scan, contracts and the mobile steps. As the task note says, each concurrent failure was rerun after a minute's wait (a scratchpad script that reruns only failures carrying the signature, and stops on any other): every module that failed in runs 1 to 3 then passed in full (`tests/db`: 23 modules, then 16, then 5 plus `test_migration_admin.py`, `test_nudge_migration.py`, `test_notify_events.py`, "ALL PASSED" each; `test_migration_admin`'s one non-signature failure in a retry, an empty role set, was a sibling dropping the shared roles mid-test, and the module passed in full twice). No failure in any run was outside that signature. The steps after pytest, run by themselves on the staged tree:

- `uv run --directory services/api python -m tools.scan` — clean
- `npm run check -w @cotraining/contracts` — "committed client is current and type-checks"
- `npm run lint -w @cotraining/mobile` — pass (zero warnings)
- `npm run typecheck -w @cotraining/mobile` — pass
- `npm test -w @cotraining/mobile` — 92 suites, 1433 tests passed (the baseline's PactBand timeout did not recur)
- `node scripts/secret-scan.mjs` — 1181 files, 0 findings
- `uv run --directory services/api pytest tests --ignore=tests/db` — pass

Step 7.2: `git diff --cached --stat -- apps scripts/spikes infra services/api/pyproject.toml services/api/uv.lock package.json package-lock.json` prints nothing; `grep -rn -i "expo\|apns\|fcm\|httpx"` over `cotraining/app/notify`, `cotraining/domain/notify.py`, `cotraining/http/nudges.py` and `cotraining/adapters/db/nudges.py` finds nothing; `git diff --check` clean; no CRLF in a new file.

### Rework round 2

- `uv run ruff format cotraining tests`, `uv run ruff check cotraining tests`, `uv run mypy cotraining tests`: pass (264 files)
- `uv run pytest -q tests/domain tests/app tests/test_tick.py tests/http`: pass
- Negative controls. Each was patched in place and restored by string replacement, never with `git checkout` (the index holds round 1's bytes); the sha256 prefix was equal before and after each one:
  - `NotifyTick._enqueue`'s stale refusal replaced by `pass`: `test_a_reminder_held_past_its_bound_is_never_enqueued` fails; restored (`a69039d1598f8558` both)
  - `day_ending_window` due back at 20:00 regardless of the slot: `test_day_ending_waits_for_a_slot_later_than_20_local` and `test_day_ending_waits_for_a_later_slot` fail; restored (`3b896b55dcc7aa58` both)
- `uv run pytest -q tests/db/test_notify_events.py tests/db/test_nudge_store.py tests/db/test_nudge_migration.py`: 22 passed in two consecutive clean runs. Three earlier runs failed only on the concurrent-run signature (SQLSTATE XX000 on `ct_owner`), with another session's landing loop running DB tests against the same compose Postgres
- `node scripts/check.mjs` with the slice staged (`git add -A -- services packages docs`, 47 paths). It ran in a retry loop with 90 s between runs:

| Run | Exit | pytest | Every failure |
|---|---|---|---|
| 1 | 1 | 4 failed, 2276 passed, 9 errors | concurrent-run signature (XX000 on `ct_owner`) |
| 2 | 1 | 7 failed, 2274 passed, 9 errors | 15 XX000 on `ct_owner` plus 1 deadlock in a fixture teardown (`test_erasure_coverage.py`), a lock error |
| 3 | 1 | 21 failed, 2239 passed, 30 errors | XX000 on `ct_owner`, a `pg_authid_rolname_index` race, "ct_owner cannot be dropped" |
| 4 | **0** | **2289 passed** | none: `check: all 18 steps ok (--fast)`. Secret scan, scripts test, infra verify self-test and verify, uv sync, ruff check, ruff format, mypy, pytest, scan, contracts, mobile lint, typecheck and test (1433), web lint, typecheck, test and build |

- `git diff --cached --stat -- apps scripts/spikes infra services/api/pyproject.toml services/api/uv.lock package.json package-lock.json` prints nothing; `git diff --cached --check` is clean

### Manual verification (pending human)

- The proposed numbers (12:00/18:00 on the lock day, 30 min, 20:00, 4 h/20 h, 4 h, Monday 07:00, the 24 h week-closed bound) and the policy rows match David's reading of the BRIEF table — How to verify: read `docs/DECISIONS.md` "W12a decisions" items 1 to 5 against `delivery/cotraining/BRIEF.md:337-352` and `SPEC.md:327-341` — Status: **pending human verification**
- The follow-up owners (moment and media jobs for `snap_now`/`partner_live_snap`, `wp4b-pair-chat-api` for chat, reaction and the timeline row of a nudge, an opt-out slice, `wp7-push-client`, `wp7-device-delivery`) are right — How to verify: compare DECISIONS items 3, 13, 14 and 15 with `delivery/cotraining/build/WAVE-PLAN.md` — Status: **pending human verification**
- VERIFY items raised for David in DECISIONS: 4 (numbers), 11 (owner's own `session_missed` push), 13 (a nudge record is the planned "nudges" data row; store answers unchanged for this build) — Status: **pending human verification**

## Rework 2

Round 2 of the stage, against `.rpi-tracking/reviews/2026-12-30/wp7-triggers-nudges-review.md` (Needs Rework: 2 major, 6 minor). Every open finding is one row. NOTE rows RT9 to RT18 are notes, not findings, and are left as they are. No path that was dirty at the start and that this round did not write was restored, reverted or deleted.

| Finding or defect | Files changed | Note |
|---|---|---|
| F-M1 (RT1) | `services/api/cotraining/domain/notify.py`, `services/api/cotraining/app/notify/tick.py`, `services/api/tests/app/test_notify_tick.py`, `services/api/tests/domain/test_notify.py`, `services/api/tests/db/test_notify_events.py`, `docs/DECISIONS.md`, `services/api/AGENTS.md` | New `Window.sendable_at(now, tz, *, policy, settings)`: `release_at(now, …)` must lie before `late_after`. `NotifyTick._enqueue` takes the reminder's `window` and refuses the command (`not_due`, no row, no event) when it fails, so a held reminder that would go out past its bound is never enqueued. This is the review's first option (skip at enqueue). Fake test `test_a_reminder_held_past_its_bound_is_never_enqueued` (06:00 slot: no `slot_starting` at 05:30, no `partner_due` at 06:00, `slot_overdue` at 07:00 with `send_after` 07:00), with `test_a_reminder_held_to_before_its_bound_is_enqueued_held` as the in-bound counterpart. Database twin `test_a_reminder_held_past_its_bound_is_never_enqueued_as_ct_jobs`, plus three domain tests. Negative control below. DECISIONS item 5 and the AGENTS.md triggers paragraph say so |
| F-M2 (RT2) | none (validation only) | `node scripts/check.mjs` rerun with the slice staged, see Validation "Rework round 2" |
| F-m1 (RT3) | `services/api/cotraining/domain/notify.py`, `services/api/cotraining/app/notify/tick.py`, `services/api/tests/domain/test_notify.py`, `services/api/tests/app/test_notify_tick.py`, `docs/DECISIONS.md` | `day_ending_window(slot_start, scheduled_day, tz, settings)` falls due at the later of 20:00 local and the slot start. The record has no slot end, so the review's "slot's end" became the slot start: a session not started at its own slot is still without proof. Tests: `test_day_ending_waits_for_a_later_slot` (domain) and `test_day_ending_waits_for_a_slot_later_than_20_local` (fake, a 21:00 slot) with a negative control. DECISIONS item 4 amended |
| F-m2 (RT4) | `docs/DECISIONS.md` (item 16) | Not built: a named follow-up. A retention rule for `partner_nudges` needs a retention period from David and touches the retention job that the wp9 slices own. **VERIFY (David)** |
| F-m3 (RT5) | `docs/DECISIONS.md` (item 16) | Not built: a named follow-up, as for `reports` and `blocks` (the W11 precedent); `adapters/db/export.py` belongs to wp9. **VERIFY (David)** |
| F-m4 (RT6) | `services/api/tests/db/test_notify_events.py` | `test_concurrent_nudges_never_pass_the_daily_limit_as_ct_api`: `nudges_per_day + 1` nudges through `asyncio.gather`; exactly the limit is written (events, outbox and nudge rows each +3) and one is refused `nudge_limit_reached` |
| F-m5 (RT7) | `docs/DECISIONS.md` (item 16) | Kept on purpose: `opt_out_allowed` is the record that DECISIONS item 3 hands to the opt-out follow-up, and the completeness test reads it |
| F-m6 (RT8) | `services/api/cotraining/domain/notify.py`, `services/api/tests/domain/test_notify.py`, `docs/DECISIONS.md` (item 16) | `call_out_allowed` removed (no production caller); its one test assertion is gone, and `call_out_refusal` stays covered by `test_a_call_out_unlocks_at_60_minutes_overdue` and `test_a_call_out_is_refused_once_sent_or_once_the_session_started`. This deviates from plan Step 1.4, which named the boolean: see Additional or Deviating Changes |

## Plan step status

The plan is read-only after its gate: every step's mark lives here, never in the plan file.

| Step | Status | Note |
|---|---|---|
| Step 0.1 | `[x]` | `uv sync`, `npm ci`; no lockfile change |
| Step 0.2 | `[x]` | baseline exit 1 on a mobile jest timeout only (see Validation) |
| Step 0.3 | `[x]` | `tests/app/test_outbox.py` characterisation, green on unedited code |
| Step 1.1 | `[x]` | `domain/quiet_hours.py` |
| Step 1.2 | `[x]` | `settings.py` `NotifySchedule`; plan reminder times as minutes of day `(720, 1080)` |
| Step 1.3 | `[x]` | `tests/test_settings.py` |
| Step 1.4 | `[x]` | `domain/notify.py` (see Deviating: `call_out_refusal`, `may_send_snap_now` signature) |
| Step 1.5 | `[x]` | `tests/domain/test_notify.py`, red then green |
| Step 2.1 | `[x]` | `app/ports.py`, and `app/events.py` (added, see Deviating) |
| Step 2.2 | `[x]` | `app/outbox.py` |
| Step 2.3 | `[x]` | `adapters/db/outbox.py` |
| Step 2.4 | `[x]` | `tests/fakes.py` |
| Step 2.5 | `[x]` | `tests/app/test_outbox.py`, `test_outbox_drain.py` |
| Step 3.1 | `[x]` | `alembic/versions/0013_partner_nudges.py` |
| Step 3.2 | `[x]` | `tests/db/support.py` |
| Step 3.3 | `[x]` | `adapters/db/grants.py` |
| Step 3.4 | `[x]` | `adapters/db/nudges.py`, `adapters/db/uow.py` |
| Step 3.5 | `[x]` | `app/erasure/model.py` (see Deviating: `pact_id`, `session_id`) |
| Step 4.1 | `[x]` | `app/notify/__init__.py`, `app/notify/model.py` |
| Step 4.2 | `[x]` | `app/notify/tick.py` |
| Step 4.3 | `[x]` | `app/notify/service.py` |
| Step 4.4 | `[x]` | `app/checkin/commands.py`; one assertion of `test_checkin_commands.py` and one of `tests/db/test_checkin_events.py` updated |
| Step 4.5 | `[x]` | `http/nudges.py`, `http/__init__.py` |
| Step 4.6 | `[x]` | `composition.py`, `jobs/tick.py` |
| Step 5.1 | `[x]` | `notify_support.py`, `test_notify_policy_table.py`, `test_notify_tick.py`, `test_nudges.py` |
| Step 5.2 | `[x]` | `tests/db/test_nudge_migration.py`, `tests/db/test_nudge_store.py` |
| Step 5.3 | `[x]` | `tests/db/test_outbox_store.py`, `tests/db/test_notify_events.py` |
| Step 5.4 | `[x]` | `tests/http/test_nudge_routes.py`; membership tables and `conftest.py` |
| Step 6.1 | `[x]` | contracts regenerated |
| Step 6.2 | `[x]` | `docs/DECISIONS.md` |
| Step 6.3 | `[x]` | `services/api/AGENTS.md`; `docs/STORE-METADATA.md` read, unchanged |
| Step 7.1 | `[x]` | round 1: four runs failed only on the concurrent-run signature; rework round 2: run 4 exited 0 with the slice staged (Validation "Rework round 2") |
| Step 7.2 | `[x]` | no forbidden path or dependency in the diff; no push-provider or HTTP-client name in the new modules |
| Step 7.3 | `[x]` | ruff format applied to new files; no other fix needed |
| Step 7.4 | `[x]` | nothing beyond minor: no dependency, no spec contradiction, no sibling-owned file edited |
| Rework 2: F-M1 (added) | `[x]` | `Window.sendable_at`, checked in `NotifyTick._enqueue`; fake, domain and database tests |
| Rework 2: F-M2 (added) | `[x]` | see Validation "Rework round 2" |
| Rework 2: F-m1 (added) | `[x]` | `day_ending_window` due at the later of 20:00 and the slot start |
| Rework 2: F-m2, F-m3 (added) | `[x]` | named follow-ups in DECISIONS item 16, VERIFY for David; no code |
| Rework 2: F-m4 (added) | `[x]` | concurrent-nudge database test |
| Rework 2: F-m5 (added) | `[x]` | kept, reason in DECISIONS item 16 |
| Rework 2: F-m6 (added) | `[x]` | `call_out_allowed` removed |

## Additional or Deviating Changes

- `cotraining/app/events.py` gains `_HandlerView.nudges`
  - Reason: a handler sees the unit of work through this view; without the forward `uow.nudges` is unreachable inside `run_command`
  - Trace: Step 2.1 (missing from the plan's file list)
- `tests/db/test_checkin_events.py` edited (outbox count 6 to 8)
  - Reason: the Start now enqueues `session_started`; the plan named this kind of assertion change for Step 4.4 but listed only the fake-level file
  - Trace: Step 4.4
- `build_notify_tick` tests live in `tests/test_tick.py`, not `tests/test_composition.py`
  - Reason: their siblings (`build_planning_tick`, `build_checkin_tick`, `build_retention_tick`) are tested there; `tests/test_composition.py` is not edited
  - Trace: Step 4.6
- `PERSONAL_DATA_MAP["partner_nudges"]` names `sender_id`, `recipient_id` (pseudonym) and `kind` (not personal), not `pact_id` and `session_id`
  - Reason: the coverage guard asks only for user foreign keys, unkeyed uuids and text columns; `pact_id` and `session_id` are foreign keys to non-user tables, and `NOT_A_USER_ID` must hold only unkeyed uuids (`test_the_uuid_rule_finds_the_unkeyed_user_ids`); `kind` is text and must be named
  - Trace: Step 3.5
- `domain/notify.py`: `call_out_refusal` (returns the stable code or `None`) beside the planned boolean `call_out_allowed`, taking `started` instead of a status; `may_send_snap_now(session_ended_at, already_sent_for_moment)` without the unused `moment_id`
  - Reason: the service needs the code for its 409; the moment id is the dedupe key's job, not the guard's
  - Trace: Step 1.4
- `NudgeService.nudge` takes the pact's row lock (`uow.pacts.lock_pact`) before counting
  - Reason: AC-7.4's limit must hold for two nudges sent at once; the plan did not name the serialisation
  - Trace: Step 4.3
- `CheckInService.start`'s `session_started` rotates its copy through a new `rotate` flag on the shared `push` helper
  - Reason: DECISIONS item 9 rotates every new producer; the flag keeps the W7 producers' rows and tests unchanged
  - Trace: Step 4.4
- `call_out` also refuses a rescue row (`call_out_not_unlocked`), and the owner calling out their own session is `not_a_partner`; `verification_pending`'s occasion carries the re-proof count (`<reproof>:<hours>`)
  - Reason: a rescue row has no slot to be overdue on; a re-proof's new end needs its own reminder pair rather than being deduplicated by the first
  - Trace: Steps 4.2, 4.3
- `tests/test_openapi.py` and `tests/test_composition.py` unchanged
  - Reason: neither enumerates paths or the container; they passed unchanged
  - Trace: Steps 5.4, 4.6
- Domain code for `quiet_hours.py` was edited before its new tests were written (the tests were then run green); `notify.py` was written test first with the red run recorded above
  - Reason: recorded for honesty against AGENTS.md "Domain logic is written test first"
  - Trace: Step 1.1

- Rework 2: `notify.call_out_allowed` removed (review F-m6), though plan Step 1.4 named it
  - Reason: nothing in production called it; `call_out_refusal` is the one rule, and the review offered the removal as a necessity fix
  - Trace: Step 1.4, Rework 2 F-m6
- Rework 2: `day_ending_window` gains a `slot_start` parameter and is due at the later of 20:00 and the slot start, not at the slot's end as the review suggested
  - Reason: `PlannedSessionRecord` has no slot end; the slot start is the first moment a session can be overdue on its own day
  - Trace: Step 1.4, Rework 2 F-m1
- Rework 2: `NotifyTick._enqueue` takes a `window` keyword
  - Reason: the quiet-hours check against the bound needs the window that the caller already holds
  - Trace: Step 4.2, Rework 2 F-M1

## Blockers

None. Round 1's blocker (no `check.mjs` exit 0) is closed by rework round 2's run 4.

## Release Summary

47 staged paths plus this changes log: 17 added (one migration, seven source modules, nine test modules), 30 modified (13 source, 13 test, 2 generated contract files, `docs/DECISIONS.md`, `services/api/AGENTS.md`); nothing removed.

- **Migration 0013** (`partner_nudges`, expand only) revises 0010: the landing order of W12a re-points its `down_revision` behind 0011 and 0012, and `tests/db/support.py` `HEAD_REVISION` follows the last landed revision. It is reversible while the table is empty; with rows the downgrade refuses and the recovery path is in the revision. No backfill, no data change to existing tables, no maintenance window. Never auto-applied: hosted, the migrate job is David's.
- **Behaviour on deploy:** with a database the tick gains the reminder step (logs `tick: reminders ...` counts only); the API gains two routes; the Start enqueues `session_started`. All of it writes `notification_outbox` and `domain_events` only. Nothing is sent: production still wires no `PushSender`, so the drain stays off.
- **Settings:** one new key `notify_schedule`; the settings count is 101 here and moves with every sibling that adds a key.
- **Collision points for the landing:** `settings.py` and `tests/test_settings.py` (count), `tests/fakes.py`, `app/ports.py`, `app/events.py`, `adapters/db/uow.py`, `composition.py`, `jobs/tick.py`, `PERSONAL_DATA_MAP`, the grants matrix and the two membership route tables are additive edits that siblings also make; `app/checkin/commands.py` has one call in `start` and one parameter in `push`, beside `wp5-miss-rescue-weekclose`'s edits.
- **Rework round 2:** 5 of the 47 staged paths changed again (`domain/notify.py`, `app/notify/tick.py`, `tests/app/test_notify_tick.py`, `tests/db/test_notify_events.py`, `tests/domain/test_notify.py`), plus `docs/DECISIONS.md` and `services/api/AGENTS.md`. No new path, no migration change, no settings key, no contract change. Behaviour change: a held reminder that would go out past its bound is dropped, and `day_ending` waits for a late slot. `node scripts/check.mjs` exited 0 with the slice staged.
