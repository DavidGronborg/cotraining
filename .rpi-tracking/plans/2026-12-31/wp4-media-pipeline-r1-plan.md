<!-- markdownlint-disable-file -->
<!-- skill: rpi-plan 1.1.0 | 9902e1db174e | workflow: wf-wave run wf-wave-wp4-media-pipeline-r1 | agent: plan:wp4-media-pipeline-r1 -->
# Implementation Plan: wp4-media-pipeline-r1 (rework round 1 of the media pipeline)

**Research:** `.rpi-tracking/research/2026-12-31/wp4-media-pipeline-r1-research.md`
**Date:** 2026-12-31
**Task kind:** change - STAGE-INPUT `taskKind`; this round hardens and fixes the media pipeline, which is staged but has not landed
Recurrence verdict: DOWN - two classes go down. (1) A row the cap does not count becomes countable again: the SQL `_MARK_UPLOADED` guard and the matching fake guard make an expired snap impossible to complete at the store level, not only in the command. (2) A job picks up another job's secret references: a separate `mediaSecretNames`/`mediaEnv`, plus a `infra/verify.mjs` TICK-JOB rule that refuses the Expo token and push env in the media job block, with planted-flip self-tests.

Start gates (from research `### Start Gates`): already shipped NO, task kind change, premise CONFIRMED. Nothing blocks. Ran unattended: no Agent tool, nobody to ask. Every assumption is logged under Open Decisions.

## Overview

Close the carried review's open findings for the media pipeline: Major F-M3 (complete after expiry bypasses the per-side cap), Minors F-m7 (stranded retry snaps), F-m8 (second erase untested) and F-m9 (retention delete-failure untested). Also give the media job its own secret list so it no longer inherits push's Expo token, and record round 1 in `docs/DECISIONS.md`.

## Objectives

### User Requirements

- "F-M3 (RT20): complete accepts a snap after upload_expires_at while count_open stops counting it at expiry, so the per-side snap cap (SPEC:347) can be bypassed; fix and test." (Source: task)
- "F-m7 (RT21, RT33): the job drains wake-ups before claiming, so snaps released for retry when the budget ends are stranded until an unrelated wake-up (re-wake once at run end)." (Source: task)
- "F-m8 (RT26): the F-C1 second erase is only counted, its post-commit order and a raising second erase untested." (Source: task)
- "F-m9 (RT27): SqlAssetRetention.expire_due's delete-failure branch untested." (Source: task)
- "infra/main.bicep's tickSecretNames keeps push's Expo token term (check that the media job ... does not now receive the Expo token reference; give it its own list if it would)." (Source: task) It would: research §Evidence, merge resolutions (`infra/main.bicep:477,884,889`).
- "Check these resolutions first", and "confirm the earlier round's fixes still hold". (Source: task) Research found every resolution intact and every earlier fix still in place.
- "Record round 1 in one line in the slice's DECISIONS section." (Source: task)
- "Verification: node scripts/check.mjs exits 0 with the slice staged." (Source: task)
- Bounds: synthetic data only; no secrets; no deploy, az, gh or eas call; no git remote; no edit to `apps/` or `scripts/spikes/`; no SKU, replica, retention or size raised; `apiMinReplicas` stays 0. (Source: task)

### Derived Objectives

- A snap that expires between `complete`'s check and its mark still cannot become `uploaded`, and the caller gets 409 `upload_expired`, not a 200 with a pending status. (Derived from: research §Selected Approach 1)
- The re-wake is delayed by the backoff when the leftover work is a released snap. Without the delay the new execution claims nothing inside the 30 s backoff and strands the snap again. (Derived from: research §Selected Approach 2, Alternative C)
- `infra/verify.mjs` enforces the media job's new wiring, so the separation cannot drift back silently. (Derived from: research §Selected Approach 5)

## Root Cause and Fix

N/A - task kind is change. Each finding's cause and fix is pinned in research §Evidence and §Selected Approach, and each step below cites it.

## Context

### Files this plan touches

All paths are relative to the worktree `C:/dev/af-wt/wp4-media-pipeline-r1`.

- `services/api/cotraining/app/snaps/model.py` (modify): new `SnapCode.UPLOAD_EXPIRED`
- `services/api/cotraining/app/snaps/commands.py` (modify): the expiry check in `complete`; refuse after a failed mark
- `services/api/cotraining/adapters/db/snaps.py` (modify): `_MARK_UPLOADED` expiry guard
- `services/api/cotraining/http/snaps.py` (modify): the 409 description on `/complete`
- `packages/contracts/openapi.json`, `packages/contracts/src/schema.d.ts` (regenerated): only by `npm run generate -w @cotraining/contracts`
- `services/api/cotraining/app/ports.py` (modify): `MediaWakeup.wake(delay_seconds: int = 0)`
- `services/api/cotraining/adapters/azure/queue.py` (modify): `visibilitytimeout` on Put Message when the delay is above 0
- `services/api/cotraining/jobs/media.py` (modify): one re-wake at the end of a run that leaves work
- `services/api/cotraining/app/erasure/commands.py` (modify): the second erase is best-effort and logged by class name
- `services/api/tests/fakes.py` (modify): `InMemorySnapStore.mark_uploaded` guard, `RecordingMediaWakeup` delays, `RecordingBlobEraser` commit order and failure
- `services/api/tests/app/test_snap_commands.py` (modify): the F-M3 tests
- `services/api/tests/http/test_media_routes.py` (modify): 409 `upload_expired` on the route
- `services/api/tests/db/test_snaps_store.py` (modify): the SQL guard test (F-M3) and the raising rendition delete (F-m9)
- `services/api/tests/test_media_job.py` (modify): the re-wake tests (F-m7)
- `services/api/tests/test_azure_queue.py` (modify): the delayed Put Message URL
- `services/api/tests/app/test_erasure_commands.py` (modify): order and failure of the second erase (F-m8)
- `infra/main.bicep` (modify): `mediaSecretNames`, `mediaSecretRefs`, `mediaEnv`; `mediaJob` points at them; the comment at `:473-476`
- `infra/verify.mjs` (modify): `tickJobProblems` media rules, its doc comment (`:295-300`), the header comment (`:37`) and the self-test fixture and cases (`:450-470`, `:596-604`)
- `infra/AGENTS.md` (modify, only if it says the media job uses the tick's refs; research found no such line, so most likely read-only)
- `services/api/AGENTS.md` (modify): media job line `:25`, re-wake
- `docs/DECISIONS.md` (modify): W14a item 5 reworded; new item 20, one line for round 1
- `.rpi-tracking/reviews/2026-12-31/wp4-media-pipeline-review-carried.md` (read-only reference)
- `services/api/cotraining/domain/snaps.py` (read-only reference): `counts_toward_cap` boundary (`:93-98`)
- `services/api/cotraining/settings.py` (read-only reference): `media_retry_backoff_seconds` 30, `media_max_attempts` 3

### Standards to follow

- `CLAUDE.md`, `AGENTS.md`, `services/api/AGENTS.md`, `infra/AGENTS.md` in the worktree: the commands, D6 as amended by D12, and the rule that every fake mirrors its SQL twin.
- Logs carry exception class names only, never a message (`commands.py:204-208`, `jobs/media.py:55-57`).
- mypy strict, ruff check and ruff format; `tools.scan` (no wall clock or random outside the jobs and adapters, no literal secrets).
- Source-text parsing folds `\r\n` (verify.mjs already does `replace(/\r\n/g, '\n')`).

### External dependencies

- Azure Queue Storage REST "Put Message" with the `visibilitytimeout` query parameter, `x-ms-version` 2023-11-03. Not checked against the live service. Research §External gives it from memory only, so the adapter test checks the request URL only, and the hosted behaviour joins DECISIONS item 18's VERIFY list.
- No new package. `uv.lock` and `pyproject.toml` stay unchanged.

## Adjacent Code

- `services/api/cotraining/adapters/db/snaps.py:68-72` `_COUNT_OPEN`: reads the same expiry boundary (`upload_expires_at <= :now` means not counted). No change. The new guard `upload_expires_at > :at` is its exact complement, so a row is either counted or completable, never neither.
- `services/api/cotraining/domain/snaps.py:93-98` `counts_toward_cap`: the Python twin of `_COUNT_OPEN`. No change. The fake's new guard uses the same comparison.
- `services/api/cotraining/adapters/db/snaps.py:76-79` `_MARK_REJECTED`: the refused-upload path in `complete` still rejects a too-large or wrong-type blob before expiry. No change. When the snap has expired, the expiry check runs before `stat`, so an expired blob is never rejected with a size code.
- `services/api/cotraining/app/snaps/commands.py:204-208`: the post-complete `wake()` keeps calling with no argument. The new parameter defaults to 0, so this call stays unchanged.
- `services/api/cotraining/adapters/azure/queue.py:84-90` `drain`: it receives only visible messages, so a delayed message survives the current run's drain. No change.
- `services/api/cotraining/adapters/db/snaps.py:81-92` `_CLAIM`: retries only once `claimed_at <= :retry_at`. This is the reason the delay equals the backoff. No change.
- `infra/main.bicep` `tickSecretNames`/`tickEnv` (`:477-513`): keep serving the tick job, Expo token included. No change.
- `infra/main.bicep` mediaJob scale (`pollingInterval: 10`, `queueLength: '1'`), CPU 0.5, memory 1Gi, `replicaTimeout`: not touched.

## Simplest Version Considered

The smallest version is an expiry `if` in `complete`, an immediate `wake()` before `run_media` returns, two tests for F-m8 and F-m9, and the media job on `union([kvDbUrlJobs], keyVaultSecretNames)`. This plan adds three things to it, each for a reason:

1. The SQL guard (with its fake twin). The application check alone still lets a snap that expires between the check and the mark through.
2. The delay on the re-wake. An immediate message starts an execution about 10 s later, inside the 30 s backoff, so it claims nothing and exits, and the snap stays stranded (research Alternative C).
3. The verify.mjs rule. Otherwise the next merge can point the media job back at the tick's lists without anyone noticing, which is exactly what this merge did.

Nothing else is added: no new status, no change to the 0016 migration, no new port.

## Implementation Checklist

### [ ] Phase 1: F-M3, complete refuses an expired upload

<!-- parallelizable: true -->

- [ ] Step 1.1: Add `UPLOAD_EXPIRED = "upload_expired"  # complete after the upload URL expired; ask for a new one` to `SnapCode` in `services/api/cotraining/app/snaps/model.py:18`.
  - Why: research §Selected Approach 1 (a 409 code in the `not_uploaded` family; Conventions: closed code lists as `StrEnum`)
  - Success: `SnapCode.UPLOAD_EXPIRED.value == "upload_expired"`
  - Validation: `uv run --directory services/api mypy`
- [ ] Step 1.2: Guard the SQL. Change `_MARK_UPLOADED` in `services/api/cotraining/adapters/db/snaps.py:72-76` to `... WHERE id = :id AND status = 'pending_upload' AND upload_expires_at > :at RETURNING id`. `at` is already bound with `_TS`.
  - Why: research §Selected Approach 1, which mirrors `_MARK_REJECTED`'s conditional form (`snaps.py:76-79`)
  - Success: `mark_uploaded(id, size, at)` returns False and leaves the row `pending_upload` when `at >= upload_expires_at`
  - Validation: Step 1.6's Postgres test
- [ ] Step 1.3: Mirror the guard in `InMemorySnapStore.mark_uploaded` (`services/api/tests/fakes.py:~2079`): return False when `snap.upload_expires_at is None or at >= snap.upload_expires_at`. If the record's `upload_expires_at` can be None on a `pending_upload` row, check `SnapRecord` and 0016 first. A `pending_upload` row always has one (0016 CHECK), so keep the None branch only if mypy needs it.
  - Why: research §Selected Approach 1; Conventions: every fake mirrors its SQL twin
  - Success: the fake and SQL agree on the boundary (`>=` is refused)
  - Validation: Step 1.5's tests pass on the fake
- [ ] Step 1.4: In `SnapCommands.complete` (`services/api/cotraining/app/snaps/commands.py:175-200`):
  - After the `PENDING_UPLOAD` early return and before `stat`, read `now = self._clock.now()`. If `snap.upload_expires_at is not None and now >= snap.upload_expires_at`, delete the raw blob in a `try/except Exception` that logs `"snap: expired upload delete failed: %s"` with the class name only (the uploads lifecycle rule takes it otherwise), then `raise SnapConflict(SnapCode.UPLOAD_EXPIRED.value)`.
  - On the uploaded path, where `state = await self._mark(snap, None, byte_size=info.size)` returns `None`: re-read with `current = await self._current(user_id, snap_id)`. If `current.status == SnapStatus.PENDING_UPLOAD.value`, raise `SnapConflict(SnapCode.UPLOAD_EXPIRED.value)` (the SQL guard refused because the snap expired in between). Otherwise return `current` (another call moved it on, as today).
  - No state change, no event, no migration change.
  - Why: research §Selected Approach 1; Open Decision "no grace window"
  - Success: an expired snap is never marked `uploaded`, and the caller sees 409 `upload_expired`
  - Validation: Step 1.5
- [ ] Step 1.5: Add these tests to `services/api/tests/app/test_snap_commands.py`, beside `test_the_cap_is_per_side_and_frees_rejected_and_expired_unused_urls` (`:110`):
  - `test_complete_after_the_upload_url_expired_is_refused`: issue, upload, advance the clock to exactly `upload_expires_at`, complete. Assert `SnapConflict` code `upload_expired`, the row is still `pending_upload`, the raw blob is deleted, no `snap_uploaded` event, no wake-up.
  - `test_an_expired_url_cannot_bypass_the_side_cap` (the F-M3 regression): fill the side to `snaps_per_session_max`, let one URL expire, issue a replacement (allowed), then complete the expired one. Assert 409 `upload_expired`, and that `count_open` never exceeds the cap.
  - `test_complete_refuses_when_the_snap_expires_between_check_and_mark`: make the fake store's `mark_uploaded` refuse while the row stays pending (a `SettableClock` advanced between the two reads, or a monkeypatched `mark_uploaded` returning False). Assert 409 `upload_expired`.
  - `test_a_failing_delete_of_an_expired_upload_still_refuses`: blob delete raises. Assert 409 `upload_expired` and a class-name-only log.
  - Use the existing `SettableClock` (`tests/fakes.py:85`) and synthetic ids.
  - Why: user requirement "fix and test" F-M3
  - Success: the four tests pass, and the cap test fails if Step 1.4's first branch is removed (negative control, see Testing)
  - Validation: `uv run --directory services/api pytest tests/app/test_snap_commands.py -q`
- [ ] Step 1.6: In `services/api/tests/db/test_snaps_store.py` next to the cap twin (`:123`), add `test_mark_uploaded_refuses_at_and_after_upload_expiry`: at `upload_expires_at - 1µs` it returns True and the row is `uploaded`; for a second snap, at `upload_expires_at` it returns False and the row is `pending_upload` with `byte_size` and `uploaded_at` unset.
  - Why: research §Selected Approach 1 (the SQL twin is pinned in Postgres)
  - Success: the test passes against the live test database
  - Validation: `uv run --directory services/api pytest tests/db/test_snaps_store.py -q`
- [ ] Step 1.7: In `services/api/tests/http/test_media_routes.py`, add one route case: `POST .../complete` after expiry answers 409 with `detail == "upload_expired"`. Change the `/complete` 409 description in `services/api/cotraining/http/snaps.py:155` to `"nothing uploaded yet, or the upload URL expired; the code"`, then regenerate the contract with `npm run generate -w @cotraining/contracts`.
  - Why: research §Selected Approach 1 (route code and contract); AC-X6 (one generator)
  - Success: the route test passes; `npm run check -w @cotraining/contracts` reports no stale client
  - Validation: `uv run --directory services/api pytest tests/http/test_media_routes.py -q` and `npm run check -w @cotraining/contracts`

### [ ] Phase 2: F-m7, re-wake once at the end of a run that leaves work

<!-- parallelizable: true -->

- [ ] Step 2.1: Change `MediaWakeup.wake` in `services/api/cotraining/app/ports.py:1479` to `def wake(self, delay_seconds: int = 0) -> None:`, with a docstring: "a message invisible for `delay_seconds` (0: at once); the job's re-wake delays it by the retry backoff".
  - Why: research §Selected Approach 2
  - Success: mypy strict passes with every implementation updated (Steps 2.2, 2.3)
  - Validation: `uv run --directory services/api mypy`
- [ ] Step 2.2: In `AzureQueueWakeup.wake` (`services/api/cotraining/adapters/azure/queue.py:81-82`), use the plain `self._messages()` URL when `delay_seconds <= 0` (unchanged), and `f"{self._messages()}?{urlencode({'visibilitytimeout': delay_seconds})}"` otherwise. The body is the same `_WAKE_BODY`.
  - Why: research §Selected Approach 2; §External (URL only, behaviour unverified)
  - Success: `wake()` sends the URL the current test expects; `wake(30)` sends `...messages?visibilitytimeout=30`
  - Validation: Step 2.5
- [ ] Step 2.3: `RecordingMediaWakeup.wake` (`services/api/tests/fakes.py:2276`) takes `delay_seconds: int = 0` and appends it to a new `self.delays: list[int]`. It still counts `woken`/`waiting` and honours `fail_next`.
  - Why: research §Selected Approach 2 (fake mirrors the port)
  - Success: existing tests unchanged; delays recorded
  - Validation: `uv run --directory services/api pytest tests/test_media_job.py -q`
- [ ] Step 2.4: In `run_media` (`services/api/cotraining/jobs/media.py:46-80`), add `rewake: int | None = None` before the loop.
  - On `report.claimed == 0 and waiting == 0`: `break` with nothing to wake (a clean end).
  - On `report.claimed == 0 and waiting > 0 and monotonic() + backoff >= deadline`: set `rewake = backoff` and break.
  - On a claim exception: break, `rewake` stays None. Not re-waking here avoids a 10 s loop of executions while the database is down. The row remains the work list, and the tick re-wake follow-up covers it (Open Decision 2).
  - After the `while`, when it ended by its own condition (claims hit `media_batch_max`, or the deadline passed after a non-empty claim), set `rewake = backoff if waiting else 0`. Use a flag set by `break`, or `while ... else:`.
  - When `rewake is not None`, call `await asyncio.to_thread(job.wakeup.wake, rewake)` once, in `try/except Exception` logging `f"media: re-wake failed: {type(exc).__name__}"`. Add `rewoken=<0|1>` to the run line (a failed re-wake counts 0).
  - Update the docstring.
  - Why: research §Selected Approach 2; review F-m7 (RT21, RT33)
  - Success: a run that ends on the budget with a released snap posts one wake-up delayed by `media_retry_backoff_seconds`; a clean run posts none; a batch-capped run posts one at once
  - Validation: Step 2.6
- [ ] Step 2.5: In `services/api/tests/test_azure_queue.py` beside `test_wake_puts_one_empty_message_with_a_bearer_token` (`:52`), add `test_a_delayed_wake_sets_the_visibility_timeout`: `wake(30)` posts to `.../media-jobs/messages?visibilitytimeout=30` over HTTPS with the same bearer header and body.
  - Why: research §External (assert the URL only)
  - Success: test passes; the existing wake test still passes unchanged
  - Validation: `uv run --directory services/api pytest tests/test_azure_queue.py -q`
- [ ] Step 2.6: In `services/api/tests/test_media_job.py`, using the existing `_Time` driver (`:~90-110`):
  - Extend `test_no_claim_starts_after_the_run_budget` (`:151`): assert `wakeup.delays == [settings.media_retry_backoff_seconds]` when a snap is still released.
  - Add `test_a_run_capped_by_the_batch_rewakes_at_once` (`delays == [0]`).
  - Add `test_a_clean_run_posts_no_wake_up`: assert `delays == []` in `test_one_execution_drains_the_wake_ups_and_processes_every_snap` (`:55`).
  - Add `test_a_failed_claim_posts_no_wake_up`: assert in `test_a_failed_claim_ends_the_run_cleanly` (`:83`).
  - Add `test_a_failing_rewake_is_logged_by_class_and_the_run_exits_0` (`fail_next`).
  - Adjust `test_a_lasting_outage_spends_one_attempt_per_backoff_then_fails_visibly` (`:130`) only as far as the new behaviour changes its wake count, and say so in the changes log.
  - Why: review F-m7; user requirement "re-wake once at run end"
  - Success: all job tests pass
  - Validation: `uv run --directory services/api pytest tests/test_media_job.py -q`

### [ ] Phase 3: F-m8 and F-m9, erasure order and retention failure

<!-- parallelizable: true -->

- [ ] Step 3.1: In `ErasureService.request_erasure` (`services/api/cotraining/app/erasure/commands.py:129`), wrap the second `await self._blobs.erase_user_blobs(user_id)` in `try/except Exception as exc:` logging `_log.warning("erasure: second blob erase failed: %s", type(exc).__name__)`, and return `answered` in both cases. Add `import logging` and `_log = logging.getLogger(__name__)` if absent (it is absent today). Update the method docstring: "the second erase is best-effort; the completion step erases again".
  - Why: research Open Decision 1, option 2 (the request is committed; a 500 for committed work would make the caller's retry hit `_AlreadyRequested`). Taken unattended; David may override.
  - Success: a raising second erase still returns the request id, and the request stays open
  - Validation: Step 3.3
- [ ] Step 3.2: Extend `RecordingBlobEraser` (`services/api/tests/fakes.py:1858-1866`) with two optional constructor arguments, keeping the defaults so existing callers stay unchanged:
  - `journal: list[str] | None = None`: each call appends `"erase"` to it.
  - `fail_on_call: int | None = None`: the nth call (1-based) raises `RuntimeError("synthetic")` after recording.
  - In the world fixture `tests/app/test_erasure_commands.py` uses, make the fake unit of work's `commit` append `"commit"` to the same journal. Find the fake whose `commit` the erasure world runs (`tests/fakes.py:1267`, `:1496` or `:1998`). If wrapping is simpler than changing the shared fake, wrap the world's `uow_factory` in the test module, so the other suites stay untouched.
  - Why: research §Selected Approach 3
  - Success: the journal records the true order of erase and commit
  - Validation: Step 3.3
- [ ] Step 3.3: Add two tests to `services/api/tests/app/test_erasure_commands.py`, beside the existing call-count tests (`:77,95,176`):
  - `test_the_second_erase_runs_after_the_request_commits`: the journal ends `["erase", ..., "commit", "erase"]`, with the last `commit` before the last `erase`, and the first `erase` before the request's commit.
  - `test_a_raising_second_erase_still_answers_the_request`: `fail_on_call=2`. The returned id equals the stored open request's id, the user is marked requested, and the log holds `RuntimeError` and no message text.
  - Why: review F-m8 (RT26)
  - Success: both pass; the first fails if the second erase is moved before `run_command` (negative control)
  - Validation: `uv run --directory services/api pytest tests/app/test_erasure_commands.py -q`
- [ ] Step 3.4: In `services/api/tests/db/test_snaps_store.py` after `test_retention_expires_day_91_and_keeps_day_90_and_a_held_owner` (`:278-320`), add `test_retention_keeps_a_snap_whose_rendition_delete_raises`. Use a `FakeBlobStore` subclass defined in the test module whose `delete` raises `OSError` for one snap's display name while `failing` is True. Two `ready` snaps on day 91, one call:
  - `expire_due` returns 1;
  - the healthy snap is `expired` and its renditions are gone;
  - the failing snap stays `ready` with its blob names intact;
  - `retention.errors == ["OSError"]`.
  Then set `failing = False` and call again: it returns 1, that snap is `expired`, and `errors == []`.
  - Why: review F-m9 (RT27); research §Selected Approach 4
  - Success: test passes against Postgres; it pins delete-before-update
  - Validation: `uv run --directory services/api pytest tests/db/test_snaps_store.py -q`

### [ ] Phase 4: The media job's own secret list and env

<!-- parallelizable: true -->

- [ ] Step 4.1: In `infra/main.bicep`:
  - After `tickEnv` (`:~513`), add `var mediaSecretNames = union([kvDbUrlJobs], keyVaultSecretNames)`, then `mediaSecretRefs`, the same `for secretName in mediaSecretNames: {...}` loop as `tickSecretRefs` (`:478-484`).
  - Add `var mediaEnv = concat(sharedEnv, [ { name: 'COTRAINING_DATABASE_URL'  secretRef: kvDbUrlJobs } ])`.
  - Point `mediaJob` at them: `secrets: mediaSecretRefs` (`:884`) and `env: mediaEnv` (`:889`). Update the comment above `secrets:` to "the media job claims snaps as ct_jobs, with its own database wiring and no push token".
  - Reword the comment at `:473-476` so it no longer says the media job connects with the tick's references.
  - Nothing else changes: trigger, scale, CPU, memory, replicas, timeout, role, SKU.
  - Why: research §Selected Approach 5 and Alternative E; task "give it its own list if it would"
  - Success: `mediaJob` holds no reference to `expoAccessTokenSecretName`, `COTRAINING_EXPO_ACCESS_TOKEN` or `COTRAINING_PUSH_SENDER`
  - Validation: `node infra/verify.mjs`
- [ ] Step 4.2: In `infra/verify.mjs` `tickJobProblems` (`:301-331`), for the media block:
  - Require a line `var mediaSecretNames ` containing `kvDbUrlJobs` and not containing `expoAccessTokenSecretName`.
  - Require `topLevelBlock(tpl, 'var mediaEnv ')` to hold `name: 'COTRAINING_DATABASE_URL'` followed by `secretRef: kvDbUrlJobs`, and none of `COTRAINING_EXPO_ACCESS_TOKEN`, `COTRAINING_PUSH_SENDER`, `expoAccessTokenSecretName`.
  - Require the media block to have `secrets: mediaSecretRefs` and `env: mediaEnv`, and refuse `tickSecretRefs`/`tickEnv` there.
  - Keep the `DB_ACCESS` check on the rest of the block, with the filter regex changed to the new names.
  - Update the doc comment (`:295-300`) and the header comment (`:37`).
  - Why: research §Selected Approach 5; Recurrence verdict (mechanical guard)
  - Success: the real `main.bicep` passes; each planted flip below fails
  - Validation: `node infra/verify.mjs` (and check.mjs's "infra verify self-test")
- [ ] Step 4.3: Update the self-test fixture `tickTpl` (`infra/verify.mjs:450-470`) to carry `mediaSecretNames`, `mediaEnv` and the media block on `mediaSecretRefs`/`mediaEnv`. Retarget the existing media cases at `:596-604` from `tickEnv`/`tickSecretRefs` to the new names. Add these planted flips:
  - media job back on `tickSecretRefs` (1 problem)
  - media job back on `tickEnv` (1)
  - `mediaSecretNames` gains `expoAccessTokenSecretName` (1)
  - `mediaEnv` gains a `COTRAINING_EXPO_ACCESS_TOKEN` secretRef entry (1)
  - `mediaEnv` gains `COTRAINING_PUSH_SENDER` (1)
  Expected counts follow how the rules are written; set each to the count the rule actually yields and state it in the changes log.
  - Why: Conventions (a planted-flip self-test per rule, DECISIONS W14a item 19(d))
  - Success: the self-test passes; each flip yields its count
  - Validation: `node scripts/check.mjs` step "infra verify self-test" (or the self-test entry `infra/verify.mjs` exposes)

### [ ] Phase 5: Docs

<!-- parallelizable: false -->

- [ ] Step 5.1: Update the docs:
  - `docs/DECISIONS.md` W14a item 5 (`:1163`): replace "the tick's `tickSecretRefs` and `tickEnv`" with "its own `mediaSecretRefs` and `mediaEnv` (the jobs database URL only; no push token, which the tick's lists carry since W14c)", and say that `infra/verify.mjs` (TICK-JOB) refuses the Expo token and push env there.
  - Append item 20 after item 19 (`:1178`), one line: "**Rework round 1 on the W14c base** (slice wp4-media-pipeline-r1, 2026-12-31): `complete` refuses an expired upload URL with 409 `upload_expired`, also in SQL (F-M3); a run that leaves work re-wakes once, delayed by the retry backoff for a released snap (F-m7; VERIFY with item 18: the delayed Put Message); the second erase is best-effort and logged by class (F-m8); the retention delete-failure branch is tested (F-m9); the media job has its own secret list without the Expo token."
  - `services/api/AGENTS.md:25`, the media job line: add "and, when it leaves work (budget, batch cap), posts one wake-up, delayed by `media_retry_backoff_seconds` for a released snap".
  - `infra/AGENTS.md`: change only if a line there names the media job's references (grep `media`). Research found none.
  - Why: task "Record round 1 in one line"; CLAUDE.md rule 7 (docs ship with the code)
  - Success: item 20 exists as one line; item 5 matches the Bicep
  - Validation: `grep -n "Rework round 1 on the W14c base" docs/DECISIONS.md`

### [ ] Phase 6: Validation

<!-- parallelizable: false -->

- [ ] Step 6.1: Install and run the project validation in the worktree:
  - Commands: `uv sync --project services/api`, `npm ci`, then `node scripts/check.mjs`.
  - If `check.mjs` fails only in `tests/db` with XX000 on `ct_owner` or a deadlock, or with a jest timeout under load, wait and rerun, up to 12 times, and record each retry in the changes log (task).
- [ ] Step 6.2: Confirm the merge resolutions still hold:
  - `tests/test_settings.py` still counts 118, because no setting is added.
  - `alembic heads` shows one head, 0016.
  - `scan_allowlist.py` is unchanged.
  - `git -C C:/dev/af-wt/wp4-media-pipeline-r1 diff --cached --stat -- apps scripts/spikes` is empty.
- [ ] Step 6.3: Fix minor issues inline: ruff format, lint, mypy.
- [ ] Step 6.4: Anything beyond minor, such as a red outside the named flakes or a plan step that does not fit the code: stop, record it in the changes log, and hand it to Review.

## Success Criteria

### Automated (scriptable, Implement runs the command)

- The whole check is green with the slice staged. Command: `node scripts/check.mjs` exits 0. Traces to: task Verification.
- An expired URL cannot be completed or bypass the cap. Command: `uv run --directory services/api pytest tests/app/test_snap_commands.py tests/http/test_media_routes.py tests/db/test_snaps_store.py -q`. Traces to: F-M3.
- A leftover run re-wakes once with the right delay. Command: `uv run --directory services/api pytest tests/test_media_job.py tests/test_azure_queue.py -q`. Traces to: F-m7.
- The second erase's order and failure are pinned. Command: `uv run --directory services/api pytest tests/app/test_erasure_commands.py -q`. Traces to: F-m8.
- The retention delete-failure is pinned. Command: `uv run --directory services/api pytest tests/db/test_snaps_store.py -k rendition_delete_raises -q`. Traces to: F-m9.
- The media job holds no Expo token and verify enforces it. Command: `node infra/verify.mjs`, plus `grep -n "secrets: mediaSecretRefs\|env: mediaEnv" infra/main.bicep` (2 lines). Traces to: task merge check.
- The contract is not stale. Command: `npm run check -w @cotraining/contracts`. Traces to: Step 1.7.
- The DECISIONS round line exists. Command: `grep -c "Rework round 1 on the W14c base" docs/DECISIONS.md` gives 1. Traces to: task.

### Manual (requires human verification; Review surfaces it, Implement does not fake a pass)

- A delayed Put Message (`visibilitytimeout`) wakes the hosted media job after the delay, and KEDA does not count it before then. How to verify: on the first hosted run (`docs/DEPLOY.md` "First hosted media check"), David forces a storage failure on one snap and watches a second execution start about 30 s after the first ends. Traces to: research §External, DECISIONS item 18.
- Product choice on F-m8 option 2 (best-effort second erase). How to verify: David reads DECISIONS item 20. Traces to: research Open Decision 1.

## Testing

Characterisation first. Before any code change, run `uv run --directory services/api pytest tests/app/test_snap_commands.py tests/test_media_job.py tests/app/test_erasure_commands.py tests/test_azure_queue.py -q` and record the pass count in the changes log. Then write each new test and confirm it fails on the current code where it states behaviour that changes:

- the expiry tests (today `complete` answers `uploaded`);
- the delayed-wake tests (today `delays` does not exist or stays empty);
- the raising-second-erase test (today it propagates).

The order test (F-m8) and the retention-failure test (F-m9) pin existing behaviour, so they pass before and after.

Suites: `tests/app`, `tests/http`, `tests/db` (Postgres, shared cluster, retried per the task), `tests/test_media_job.py`, `tests/test_azure_queue.py`, the infra verify self-test, then the whole `node scripts/check.mjs`.

Negative controls, run once each and restored with `git -C <worktree> checkout -- <file>`, never a temp copy (memory: verify the verification step):

- Remove Step 1.4's first branch: `test_an_expired_url_cannot_bypass_the_side_cap` must fail.
- Drop `AND upload_expires_at > :at`: the Postgres guard test must fail.
- Change the re-wake to `wake(0)` for a released snap: the budget test must fail.
- Move the second erase above `run_command`: the order test must fail.
- Point `mediaJob` back at `tickSecretRefs`: `node infra/verify.mjs` must fail.

Because a `git checkout --` restore would also discard the slice's own staged edits in that file, take each control on a copy of the file's staged content: `git show :<path>`. The safer alternative is to run the control as a monkeypatch inside a throwaway pytest invocation. Record which method was used.

Why it was not caught: N/A - task kind is change; the carried review is what found these.

## Falsifiable Verification

- Completing a snap at or after `upload_expires_at` is refused with 409 `upload_expired`, and the row stays `pending_upload`. Fails when: `test_complete_after_the_upload_url_expired_is_refused` or the route test reports status `uploaded` or HTTP 200.
- The SQL refuses the mark even when the application check is bypassed. Fails when: `test_mark_uploaded_refuses_at_and_after_upload_expiry` sees `mark_uploaded` return True at `upload_expires_at`.
- A side's open snaps never exceed `snaps_per_session_max`. Fails when: `test_an_expired_url_cannot_bypass_the_side_cap` sees `count_open` above the cap after the expired snap's complete.
- A run that ends on the budget with a released snap posts exactly one wake-up, delayed by the backoff. Fails when: `wakeup.delays` is not `[media_retry_backoff_seconds]` in the budget test.
- A clean run and a failed-claim run post no wake-up. Fails when: `wakeup.delays` is non-empty in those tests.
- The delayed Put Message carries `visibilitytimeout`. Fails when: the queue test's recorded URL lacks `?visibilitytimeout=30`.
- The second erase runs after the commit, and a raising second erase still answers the request id. Fails when: the journal's last `"erase"` precedes its last `"commit"`, or the raising case raises out of `request_erasure`.
- A raising rendition delete keeps its snap `ready` and still expires the healthy one. Fails when: `expire_due` returns 0 or 2, or the failing snap's status is `expired` in the first call.
- The media job holds neither the Expo token reference nor the push env. Fails when: `node infra/verify.mjs` reports "all checks ok" with `mediaJob` on `tickSecretRefs`/`tickEnv` (the planted self-test cases), or `grep expoAccessTokenSecretName` matches inside the `resource mediaJob` block.
- No setting, migration or SKU changed. Fails when: `tests/test_settings.py` needs a count other than 118, `alembic heads` lists more than 0016, or `git diff --cached infra/main.bicep` shows a changed `cpu`, `memory`, `replica*` or `sku` line.

## Bug Class and Guard

N/A - task kind is change. The two recurring classes and their guards are named in the Recurrence verdict: the SQL guard twin and the verify.mjs TICK-JOB media rule with planted flips.

## Risks

- `visibilitytimeout` on Put Message may behave differently than research recalls (unverified). Mitigation: a lost or early message loses no snap, because rows are the work list. The adapter test checks only the URL. The hosted check joins VERIFY item 18.
- The re-wake loops. Mitigation: a re-wake only follows a run that claimed. Each released snap spends an attempt, and `media_max_attempts` is 3. A claim failure does not re-wake, and a clean run does not either.
- A reworded 409 description makes the contract stale. Mitigation: regenerate in Step 1.7; `check.mjs` runs the contract check.
- Changing a shared fake (`RecordingBlobEraser`, the fake unit of work) disturbs other suites. Mitigation: only optional arguments with defaults, or a wrapper inside the erasure test module.
- Negative controls clobber staged edits. Mitigation: run them as monkeypatches or on a copy of the staged blob, never with a bare `git checkout --` (Testing).
- DB flake under the parallel wave. Mitigation: wait and retry up to 12 times, as the task says, with each retry logged.
- The verify.mjs rule is too strict for the real Bicep's formatting (line shapes). Mitigation: Step 4.2 runs against the real file before the self-test counts are set.

## Open Decisions (resolve before implementing)

All of these were taken unattended on the research's recommendations; David may override any at the plan gate.

1. Behaviour when the second erase raises (F-m8). Recommended: option 2, catch, log the class and answer the request id (Step 3.1). The request is committed and the completion step erases again. Impact if deferred: the test pins whichever behaviour ships; switching later is a two-line change.
2. Re-wake after a claim exception. Recommended: no re-wake. A database outage would otherwise start an execution every polling interval, and the tick re-wake follow-up (DECISIONS item 17) is the general cure. Impact if deferred: a snap can still be stranded after a failed claim until the next upload or that follow-up.
3. A grace window for a PUT that finished just before expiry. Recommended: none. A grace window reopens the cap bypass by its width; the 409 `upload_expired` tells the client to ask for a new URL. Impact if deferred: none.
4. An expired-at-complete snap stays `pending_upload` (no `rejected` status, no 0016 change). Recommended: yes (research Alternative A rejected). Impact if deferred: none; a later slice could add a terminal state.

## Out of Scope

- The tick re-wake of `uploaded` and stale `processing` rows (DECISIONS W14a item 17). Reason: a named follow-up; this round covers only the run's own exit.
- RT22 (malformed EXIF `ValueError`), RT23 (SDK timeouts), RT24, RT25 and RT28 to RT39. Reason: below the report threshold; carried as notes.
- Any change to `apps/` or `scripts/spikes/`. Reason: task bounds; the client's handling of `upload_expired` belongs to a mobile slice.
- Migration 0016 and its CHECK constraints. Reason: the chosen fix needs no schema change.
- SKU, replicas, CPU, memory, retention, sizes, `apiMinReplicas`, and the scale rule. Reason: task cost bounds.
- Any deploy, az, gh or eas call, and any hosted verification. Reason: task bounds; the VERIFY items are David's.
- Re-checking RT1 to RT19. Reason: research confirmed they hold; Review re-confirms them.
