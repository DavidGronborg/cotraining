<!-- markdownlint-disable-file -->
<!-- skill: rpi-research 1.1.0 | e8878b30dd5a | workflow: wf-wave run wf-wave-wp4-media-pipeline-r1 | agent: research:wp4-media-pipeline-r1 -->
# Research: wp4-media-pipeline-r1 (rework round 1 of the media pipeline)

**Commit:** e316212a355a1cd0230157395972a2a2e240cd0d (round 0's work staged on top, uncommitted)
**Branch:** run/wp4-media-pipeline-r1
**Repo:** cotraining (worktree C:/dev/af-wt/wp4-media-pipeline-r1)
**Date:** 2026-12-31

Rework round 1 of `wp4-media-pipeline` (WP4, E4-1 to E4-3, AC-4.1 to AC-4.4, cotraining-D12). Round 0's whole diff is staged on a base that gained `wp7-expo-push-sender` and `wp7-push-client`. This research (1) checks the by-hand merge resolutions, (2) pins the four open findings of the carried review (F-M3/RT20, F-m7/RT21+RT33, F-m8/RT26, F-m9/RT27) to code and picks a fix for each, and (3) confirms the earlier rounds' fixes still stand. Round 0's own research (`wp4-media-pipeline-research.md`) is not repeated. Tools: the Agent tool is not available to this role, so the lenses ran in this context. Platform skills read: rpi-research 1.1.0 e8878b30dd5a and rpi-conventions 1.1.13 67c025802547, both equal to `SKILLS.lock.json`. The worktree has a CLAUDE.md; its commands are used (`node scripts/check.mjs`).

## Scope and Success Criteria

- Scope in: the merge-resolution checks; F-M3, F-m7, F-m8, F-m9; the media job's Expo-token exposure found in the merge check; the round-1 line in `docs/DECISIONS.md`. Out: `apps/`, `scripts/spikes/`, the tick re-wake of stranded rows (named follow-up, DECISIONS W14a item 17), RT22 to RT25, RT28 to RT39 notes, any SKU, replica, retention or size change (`apiMinReplicas` stays 0).
- Assumptions: no real users, synthetic data only; nothing is deployed and no remote exists; the carried review's rows RT1 to RT19 keep their status (all `fixed` or `confirmed`); the DB tests share a cluster, so a red `tests/db` run with XX000 on `ct_owner`, a deadlock or a jest timeout is retried up to 12 times and each retry noted.
- Success criteria for this research:
  - The planner can write each fix and its tests without re-reading round 0.
  - Every selected fix cites the line it changes and the pattern it mirrors.

### Start Gates

- Already shipped: NO - `node scripts/already-shipped.mjs --slug wp4-media-pipeline-r1 --term count_open --term MediaJob --term 0016_snaps --repo <worktree>` exited 1 with 43 hits: 3 head-file and 40 worktree-file, all for `MediaJob` in `wp0-hosted-jobs-db-{changes,plan,review}.md` (2026-12-27), which names the class in a different slice (the wp0 jobs-database wiring), and the same files seen through 12 other worktrees. Related, not the same change. No commit, pickaxe or branch hit for the slug; the only same-named worktree is this run's own union worktree `w15-wp4-media-pipeline-r1-union`.
- Task kind: change - STAGE-INPUT `taskKind`: hardening and fixing an existing feature.
- Premise: CONFIRMED - each claim the task rests on is confirmed below: F-M3 (`commands.py:176-200`, `adapters/db/snaps.py:70-74`, `domain/snaps.py:93-98`), F-m7 (`jobs/media.py:50-75`), F-m8 (`erasure/commands.py:86,129`, `tests/app/test_erasure_commands.py:77,95,176`), F-m9 (`adapters/db/snaps.py:279-297`, no test raises a rendition delete in `tests/db/test_snaps_store.py`), and the main.bicep token term (`infra/main.bicep:477`, `:884`, `:889`).

## Research Questions

1. Are the five by-hand merge resolutions intact, and does the media job now receive the Expo token?
2. F-M3: where exactly can `complete` accept an expired snap, and what is the smallest fix that closes the cap bypass for good, race included?
3. F-m7: how should the job re-wake so a snap released for retry is not stranded, given the backoff?
4. F-m8: how can a test pin the order and failure of the post-commit second erase?
5. F-m9: how can a test pin the delete-failure branch of `SqlAssetRetention.expire_due`?
6. Do the earlier rounds' fixes still hold on the new base?

## Selected Approach

Five small changes inside the diff, one new test file at most, and no migration change.

1. **F-M3: `complete` refuses a snap whose upload URL has expired, in the application and again in SQL.** In `SnapCommands.complete` (after the `PENDING_UPLOAD` check, before `stat`) raise `SnapConflict(SnapCode.UPLOAD_EXPIRED)` (new code `upload_expired`, 409, the same family as `not_uploaded`) when `now >= snap.upload_expires_at`, and delete the raw blob best-effort (a failing delete is logged by class only; the lifecycle rule still takes it). Add `AND upload_expires_at > :at` to `_MARK_UPLOADED` so a snap that expires between the check and the mark cannot become `uploaded`; when `_mark` finds nothing, `complete` re-reads the row and raises `upload_expired` if it is still `pending_upload`, instead of answering a 200 with a pending status. The state is not changed (no new status, no new failure code, so `0016`'s CHECK stays as is); an expired row is already outside the cap (`domain/snaps.py:98`) and is simply dead. The in-memory `InMemorySnapStore.mark_uploaded` (`tests/fakes.py:2079`) gets the same condition so the fake and the SQL stay twins. `expires_at <= now` on both sides uses the same boundary as `counts_toward_cap` (`<=` is "not counted"), so a snap is never both uncounted and completable. Update the 409 description on `/complete` in `http/snaps.py:~108` only if the contract regeneration (`check.mjs` contracts step) is run with it.
2. **F-m7: re-wake once at the end of a run that leaves work, delayed by the backoff when the work is a released snap.** `MediaWakeup.wake` gains `delay_seconds: int = 0` (`app/ports.py:1479`); `AzureQueueWakeup.wake` adds `visibilitytimeout` to the Put Message query when it is above 0 (a delayed message is invisible to KEDA's queue length until then, and the job's own `drain` takes only visible messages, `queue.py:84-90`). In `run_media`, track how the loop ended: a break on `claimed == 0 and waiting == 0` is clean and wakes nothing; any other end (the budget or backoff would pass the deadline with `waiting > 0`; `media_batch_max` claims or the deadline reached with the last claim non-empty) calls `job.wakeup.wake(backoff if waiting else 0)` once, in a try/except that logs the class name only, as `complete` does (`commands.py:204-208`). Why delayed: an immediate message starts an execution within KEDA's `pollingInterval` of 10 s (`infra/main.bicep:~870`), inside the 30 s `media_retry_backoff_seconds` (`settings.py:126`), so it would claim nothing, see `waiting == 0` and exit, stranding the snap again; the delay equals the backoff, so the new run's first claim finds it. Termination is bounded: each re-wake follows a claim that spent an attempt, and `media_max_attempts` is 3 (`settings.py:119`).
3. **F-m8: order and failure tests for the second erase, no code change.** The fake unit of work records `committed` (`tests/fakes.py:1267-1270`); make `RecordingBlobEraser` (`tests/fakes.py:1858`) record whether the commit had happened at each call (give it an optional reference to the world's unit-of-work log, or a shared `events: list[str]` that the fake unit of work appends `"commit"` to). Assert the call sequence is `erase, commit, erase`. Add a case where the second `erase_user_blobs` raises: pin the actual behaviour (today the exception leaves `request_erasure` after the commit, so the request exists and the completion step erases again, `commands.py:129`) and assert the open request is still answered or the error class propagates, whichever the code does; the plan decides which of the two the product wants (see Open Decisions 2).
4. **F-m9: a Postgres test and a unit twin for a raising rendition delete.** In `tests/db/test_snaps_store.py` next to `test_retention_expires_day_91_and_keeps_day_90_and_a_held_owner` (`:278-308`), use a blob store whose `delete` raises for one snap's rendition: `expire_due` returns 0 for it, the row stays `ready`, `errors` holds the exception class name, the other (healthy) snap is expired in the same call, and the next call (delete working again) expires the first. This pins the order (delete before the `_EXPIRE` update, `snaps.py:285-297`).
5. **The media job gets its own secret list and env (merge finding).** In `infra/main.bicep` add `mediaSecretNames = union([kvDbUrlJobs], keyVaultSecretNames)`, `mediaSecretRefs` and `mediaEnv = concat(sharedEnv, [COTRAINING_DATABASE_URL secretRef kvDbUrlJobs])` and point `mediaJob` (`:884`, `:889`) at them. Update `infra/verify.mjs` `tickJobProblems` (`:301-331`: it now requires `secrets: tickSecretRefs` and `env: tickEnv` for the media job) to require the new names and to refuse the Expo token name or `COTRAINING_EXPO_ACCESS_TOKEN` or `COTRAINING_PUSH_SENDER` in the media block; update its self-test fixtures (`:454-470`) and the comment at `main.bicep:473-476`, DECISIONS W14a item 5 and `infra/AGENTS.md` where they say the media job takes the tick's refs. Role and trigger, scale, CPU, memory, replicas and timeout are not touched.

**Rationale:** Each fix sits at the line the review named and mirrors code beside it: the SQL guard copies `_MARK_REJECTED`'s conditional form (`snaps.py:76-79`); the wake-up try/except copies `complete` (`commands.py:204-208`); the retention test copies the day-91 test. F-m7 needs the delay because the review's "re-wake once" alone fails against the 30 s backoff (shown above). The Bicep split is needed because round 0 pointed the media job at the tick's references (`main.bicep:884,889`) and the push slice added the Expo token to those lists (`main.bicep:477,505-512`): the media job would hold a push token it never uses, against least privilege and against item 5's own wording ("and nothing else changes").

**Pattern reference:** `services/api/cotraining/adapters/db/snaps.py:76-79` (conditional update); `services/api/cotraining/app/snaps/commands.py:204-208` (best-effort wake); `infra/main.bicep:437-460` (a job's own reference list, the moment job's `vaultSecretRefs`).

**Implementation impact (preview, not a plan):**

- `services/api/cotraining/domain/snaps.py`, `app/snaps/model.py` (`SnapCode.UPLOAD_EXPIRED`), `app/snaps/commands.py`, `adapters/db/snaps.py` (`_MARK_UPLOADED`), `tests/fakes.py`, `tests/app/test_snap_commands.py`, `tests/db/test_snaps_store.py`, `tests/http/test_media_routes.py` (the 409 code on the route).
- `services/api/cotraining/app/ports.py`, `adapters/azure/queue.py`, `jobs/media.py`, `tests/fakes.py` (`RecordingMediaWakeup`), `tests/test_media_job.py`, `tests/test_azure_queue.py`.
- `tests/fakes.py` (`RecordingBlobEraser`), `tests/app/test_erasure_commands.py`; `tests/db/test_snaps_store.py`.
- `infra/main.bicep`, `infra/verify.mjs` (+ its self-test), `infra/AGENTS.md`, `docs/DECISIONS.md` (the round-1 line, and item 5 reworded), `services/api/AGENTS.md` (media job line: re-wake), optionally `packages/contracts/openapi.json` and `schema.d.ts` if the 409 description is reworded.

## Evidence

### Codebase

Merge resolutions (all checked at the worktree, uncommitted):

- No conflict marker remains in `docs`, `services/api/AGENTS.md`, `services/api/tests/test_settings.py`, `infra` or `services/api/cotraining` (grep for `<<<<<<<`, `>>>>>>>`, `=======` found only a comment line `settings` unrelated at `test_settings.py:17`).
- `docs/DECISIONS.md` has both sections: "W14c decisions" (`:1121`), "W14b decisions" (`:1136`) and "W14a decisions (slice wp4-media-pipeline)" (`:1155`). `docs/DEPLOY.md` has "Push delivery (D12)" (`:59`) and "First hosted media check (W14a ...)" (`:79`).
- `services/api/AGENTS.md:24-25` carries the push adapter line and the media job line; `:34-35` both D6 lines (the D12-amended one and the original).
- `tests/test_settings.py:175` asserts `len(names) == 118`; the settings tests passed (see below), so the count is right.
- `services/api/tools/scan_allowlist.py:23-32` keeps the 1000 entry's comment from push and the Azure queue entry (32) from the media slice.
- `alembic/versions/0016_snaps.py:48` has `down_revision = "0015"` and 0016 is the last file in `alembic/versions` (0015_snap_moments is main's own); one head.
- `infra/main.bicep:477`: `tickSecretNames = union([kvDbUrlJobs], pushSender == 'expo' && !empty(expoAccessTokenSecretName) ? [expoAccessTokenSecretName] : [], keyVaultSecretNames)`. `:884` `secrets: tickSecretRefs` and `:889`... `env: tickEnv` on `mediaJob`; `tickEnv` (`:489-513`) carries `COTRAINING_PUSH_SENDER` and `COTRAINING_EXPO_ACCESS_TOKEN` (secretRef) when `pushSender == 'expo'`. **Verdict: the media job would receive the Expo token reference and env. Needs its own list.** The comment at `:473-476` says the media job "connects with it", and `infra/verify.mjs:301-331` enforces exactly `tickSecretRefs`/`tickEnv` for the media job, so the verify check has to change with the Bicep.
- `node infra/verify.mjs` in the worktree: "all checks ok" (spike, migrate job, tick job wiring, storage access).

F-M3 (RT20):

- `services/api/cotraining/app/snaps/commands.py:176-200`: `complete` reads the snap, returns early unless `status == PENDING_UPLOAD`, then `stat`, `check_upload`, `_mark(snap, None, byte_size=...)`; no look at `upload_expires_at`.
- `adapters/db/snaps.py:68-72`: `_COUNT_OPEN` leaves out `pending_upload` rows with `upload_expires_at <= :now`; `:72-76` `_MARK_UPLOADED` is `... WHERE id = :id AND status = 'pending_upload'`, no expiry. `domain/snaps.py:93-98` `counts_toward_cap` is the Python twin.
- `request_upload` holds the week's row lock while it counts (round 0's documented deviation), so the cap is exact at issue time; the bypass is in `complete`.
- Existing cap test: `tests/app/test_snap_commands.py:110` `test_the_cap_is_per_side_and_frees_rejected_and_expired_unused_urls`; no test completes after expiry (`grep` of `test_snap_commands.py` test names `:49-258`). Store twin: `tests/db/test_snaps_store.py:123`.

F-m7 (RT21, RT33):

- `jobs/media.py:50-51` drains before it claims; `:59-74`: the loop exits on `report.claimed == 0` when `waiting == 0` or `monotonic() + backoff >= deadline`, and ends by its `while` condition when `claims == media_batch_max` or the deadline passed. A snap released for retry is `uploaded` with `claimed_at` set; `_CLAIM` (`snaps.py:81-92`) takes it only once `claimed_at <= :retry_at`.
- `settings.py:119,126`: `media_max_attempts = 3`, `media_retry_backoff_seconds = 30`. `infra/main.bicep` mediaJob scale: `pollingInterval: 10`, `queueLength: '1'`.
- `queue.py:81-82` `wake()` posts the fixed body with no query; `:84-90` `drain` receives with `visibilitytimeout = media_claim_lease_seconds` and deletes what it got, so a message made invisible by `visibilitytimeout` on put is not seen by it.
- Existing job tests drive the loop with `_Time` (`tests/test_media_job.py:~90-110`): `test_no_claim_starts_after_the_run_budget` (`:~140`) already reaches the budget-stop case and asserts `("uploaded", 1)`; a wake assertion fits there.

F-m8 (RT26):

- `erasure/commands.py:86` first `erase_user_blobs` before the request; `:129` the second, after `run_command` returns (the commit) and after the `ErasureRequestTaken` handler. An exception in the second propagates out of `request_erasure`.
- `tests/app/test_erasure_commands.py:77,95,176` assert `world.blobs.calls == [a, a]` and variants; `RecordingBlobEraser` (`tests/fakes.py:1858-1866`) records only the user id; `FakeUnitOfWork` sets `committed` on commit (`:1267-1270`).

F-m9 (RT27):

- `adapters/db/snaps.py:279-297`: `expire_due` deletes renditions per row in `asyncio.to_thread`, on an exception appends the class name to `self.errors` and `continue`s, then runs `_EXPIRE` only for the ids in `gone`. Tests at `tests/db/test_snaps_store.py:278-308` cover day 91, day 90, a held owner and an empty second pass; none raises from the blob store.

Earlier fixes (re-checked, still hold):

- Erasure racing the media job (F-C1): `erasure/commands.py:129`; the `SELECT (erasure_requested_at)` grant and `_ERASURE_REQUESTED` (`adapters/db/snaps.py:~97-99`); the tests at `tests/db/test_snaps_store.py:253`.
- Retry re-claim within one execution (F-M1): the backoff loop at `jobs/media.py:59-74`; tests `tests/test_media_job.py:~100-135`, `tests/db/test_snaps_store.py:233`.
- Storage hardening checks (F-M2): `infra/verify.mjs:333-356` `storageAccessProblems`; run above, "storage access ok".
- Processor branch tests (RT9, RT10): `tests/app/test_media_processor.py` present and in the staged diff.
- Run today in the worktree: `uv run pytest tests/test_settings.py tests/test_media_job.py tests/test_azure_blobs.py -q` gave 149 passed (100%). `tests/app tests/http tests/domain tests/test_composition.py tests/test_azure_queue.py` was started in the background and had not finished when this was written; the full `node scripts/check.mjs` is the implementer's run.

### External

- None. The Queue REST "Put Message" `visibilitytimeout` parameter is read from Microsoft's documentation by memory only and is not verified today; the planner must treat it as unverified and keep the adapter test on the request URL only (DECISIONS item 3 already marks the hosted queue behaviour a VERIFY item for David).

### Conventions Observed

- A conditional single-row update with `RETURNING id`, false when the row moved on: `adapters/db/snaps.py:72-79`.
- Best-effort side effects after a commit are caught and logged by class name only: `commands.py:204-208`, `jobs/media.py:55-57`.
- Closed code lists as `StrEnum` in `app/snaps/model.py:10-18`; an HTTP 409 with the code as detail: `http/snaps.py:134-135,168-169`.
- Every fake mirrors its SQL twin and a Postgres test pins the SQL: `tests/fakes.py:2045-2090` and `tests/db/test_snaps_store.py`.
- Round entries in DECISIONS: "Rework round 2" is item 19 of the W14a section (`docs/DECISIONS.md:~1175`); round 1 of this slice goes there as the next item, one line.

## Alternatives Evaluated

### Alternative A: F-M3 by rejecting the expired snap (status `rejected`, new failure code)

- Summary: `complete` marks the expired row `rejected` with `upload_expired`, deleting the blob.
- Pros: the row ends in a visible terminal state; the review's first suggestion.
- Cons: needs the new code in `SnapRefusal`/`MediaFailure` and in `0016`'s `ck_snaps_failure_code` CHECK, plus a `snap_rejected` event for a case that changes no meaningful state; more surface than the bug.
- Rejected because: the row is already outside the cap and dead (`domain/snaps.py:98`); a 409 with no state change closes the bypass with no schema touch. The migration is this slice's own and unreleased, so it could be edited, but nothing needs it.

### Alternative B: F-M3 by re-counting at `complete`

- Summary: `complete` counts the side's open snaps under the week lock and refuses over the cap.
- Pros: also covers a changed cap setting.
- Cons: a second lock and count on every complete; a snap issued legitimately before its neighbour expired could be refused for the wrong reason.
- Rejected because: the expiry check is the actual invariant (an uncounted row must not become countable); re-counting repairs the symptom.

### Alternative C: F-m7 with an immediate re-wake, as the review wrote it

- Summary: `wake()` once before exit.
- Pros: no port change.
- Cons: the new execution starts after about 10 s and claims nothing for another 20 s, so it exits clean with the snap still waiting.
- Rejected because: it does not close the finding (Selected Approach, 2).

### Alternative D: F-m7 by making the run wait or count waiting rows

- Summary: a `MediaClaims.waiting()` count; a run with nothing claimable but rows in backoff sleeps until the budget.
- Pros: no queue change.
- Cons: a new SQL port and grant for ct_jobs; the run budget (150 s) is the cap anyway, so the stranded case remains after the budget.
- Rejected because: it moves the problem; the delayed message is the one mechanism that outlives the run.

### Alternative E: Media job keeps the tick's lists and verify allows the Expo token there

- Summary: leave Bicep, change nothing.
- Pros: no diff.
- Cons: the token reaches a job that never sends a push.
- Rejected because: least privilege, and the task names it ("give it its own list if it would").

## Open Decisions for the User

- Behaviour when the second erase raises (F-m8) - option 1: let it propagate after the commit (today; the request exists, the caller sees an error and the completion step erases again) and pin that with a test; option 2: catch, log the class and answer the request id. Recommendation: option 2, because the request is committed and the caller's retry would hit `_AlreadyRequested`; a 500 for work that succeeded confuses the client. No block either way; the planner may take option 2 unless David says otherwise.
- Grace for a PUT that finished just before expiry - recommendation: none; the client asks for a new URL (a 409 `upload_expired` tells it so). A grace window would reopen the cap bypass by its width.
- VERIFY (David, hosted): the delayed wake-up message (`visibilitytimeout` on Put Message) wakes the job after the delay; this joins DECISIONS item 18.

## Potential Next Research

- The tick re-wake of `uploaded` and stale `processing` rows (DECISIONS item 17) - Reason: it is the general cure for a lost or killed run; this slice's re-wake covers only the run's own exit. Reference: `docs/DECISIONS.md` W14a item 17, RT21.
- RT22 (`ValueError` from malformed EXIF in `exif_transpose`) and RT23 (SDK call timeouts) - Reason: cheap hardening below the report threshold. Reference: carried review, lower-confidence notes.
