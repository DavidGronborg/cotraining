<!-- markdownlint-disable-file -->
<!-- skill: rpi-research 1.1.0 | e8878b30dd5a | workflow: wf-wave run wf-wave-wp9-report-block-admin-r2 | agent: research:wp9-erasure-export-retention-r2 -->
# Research: wp9-erasure-export-retention-r2 (rework round 2 of the erasure, export and retention slice)

**Commit:** 09966081dc4bbc1d09c171593acfd3a3f0854799 (main; round 1 is staged, uncommitted, on top)
**Branch:** run/wp9-erasure-export-retention-r2
**Repo:** wp9-erasure-export-retention-r2 (worktree of C:/dev/cotraining)
**Date:** 2026-12-28

CoTraining BUILD wave W10b, rework round 2 of slice wp9-erasure-export-retention. The round-1 review (`.rpi-tracking/reviews/2026-12-28/wp9-erasure-export-retention-review.md`, Needs Rework, 0 critical, 6 major, 9 minor) is the work list: F-M1 to F-M6, and the minors that are small. Round 1's design (two-phase erasure, ports, one-actor export function) is kept; this research selects the fix for each major, cites the code each fix touches, and lists every file the round writes, because round 1's wave stopped on a tooling check when `tests/db/test_retention_store.py` was written but not in the plan's files. Citations `services/api/...` are in this worktree, which holds round 1 uncommitted, so they anchor to HEAD plus the staged round-1 tree (HEAD alone has none of the erasure files). Rules read: `CLAUDE.md`, `services/api/AGENTS.md`, `docs/DECISIONS.md` ("W10 decisions", line 762). `platform:` is `C:/dev/AgentFabrikken/AgentFabrikken/delivery/cotraining/` (SPEC WP9, AC-9.2, AC-9.3; read in round 1, not re-read: this round changes no spec decision).

## Scope and Success Criteria

- Scope in: the six majors (F-M1 to F-M6) and the minors that are small: F-m6 (refuse an export or a second erasure request once erasure is requested, fixed with F-M1), F-m9 (files deleted before rows, fixed with F-M3), F-m4 (retention held-rows starvation, small once F-M5's idea is known), F-m2/F-m8/F-m1 as DECISIONS text only. Migration stays 0010 (round 1's file is edited; it is not merged anywhere). The slice's DECISIONS section gets a "Rework round 2" item.
- Scope out: `apps/`, `scripts/spikes/`, `infra/` (round 1 did not touch them); the real `LegalHold` adapter (sibling slice wp9-report-block-admin, migration 0009: it stays behind the port with `NoLegalHoldYet` wired, named as a follow-up in the changes log); blob adapters (WP4, D6); mobile UI; F-m3 (hold check inside the claiming transaction: only meaningful once a real adapter exists), F-m5 (rename a test), F-m7 (sink key sweep: blob-sink follow-up).
- Assumptions (nobody can be asked; each is also an Open Decision where David could differ):
  - A1. A user whose erasure is requested loses all API access, reads included (401, the same body as a bad token). Round 1's own docstring says the request "cuts the user's access" (`app/erasure/commands.py:3-5`), and sign-in and refresh already refuse the user (`app/identity/commands.py:184`).
  - A2. A request not completed because a pact is still open is left `open` and counted, never forced (nothing but `ct_api` may leave a pact).
  - A3. Reusing an export built within the last hour is acceptable for a data-access request; a settings key sets the window.
  - A4. No new category of personal data (AC-X12): every change narrows or guards existing behaviour. No money, camera or pact-rule change.
- Success criteria for this research:
  - The planner can write each fix, its test and its negative control without re-reading the erasure, export or retention code.
  - The plan's file list can be copied from "Files the round writes" below, tests/db included.
  - Every selected approach cites the code it changes and states what each test must show.

### Start Gates

- Already shipped: NO - `node scripts/already-shipped.mjs ... --repo C:/dev/af-wt/wp9-erasure-export-retention-r2` exited 2 (`git grep in C:/dev/af-wt/wp9-erasure-export-retention exited 128: not a git repository`): the script walks `git worktree list`, and round 1's own worktree is listed as `prunable` with a broken `.git`. A search that did not run has not passed, so I ran the manual fallback instead, and say so: `git log --all -i -F --grep=<t>` and `git log --all -S<t>` for `erasure_max_exports`, `erasure_requested_at` (no commit on any branch adds it: round 1 is uncommitted here) and `held_last`: no hit; `git branch -a --list "*wp9-erasure*"` finds `run/wp9-erasure-export-retention` (round 1, the same slice: RELATED, it is this round's base, not the r2 change) and this branch; `git -C <worktree> grep -i -F -l --untracked -e erasure_requested_at -e erasure_max -- services .rpi-tracking` in `wp9-report-block-admin-r2`, `w10b-union` and `w10-union`: no hit. None of F-M1 to F-M6 exists anywhere. Disposition: unrelated or round 1 itself; NO.
- Task kind: change - STAGE-INPUT `taskKind` is `change`: it fixes and hardens a feature that exists in the staged tree.
- Premise: CONFIRMED - each claim the task rests on is confirmed in the code, all cited below: F-M1 `adapters/db/erasure.py:65-66` (`_PENDING` takes open and held requests oldest first without `due_at`) and `cotraining/http/deps.py:50-54` (`current_user` checks only the JWT); the access token lives `access_token_minutes` = 15 (`settings.py:119`, `adapters/auth/jwt_tokens.py:45,88-90`, no leeway); `update_profile` has no erasure check (`app/identity/commands.py:433-460`); F-M2 `app/erasure/commands.py:104-105` (leave and blob erase run after the request commits, any other exception propagates after the commit) and `app/erasure/tick.py` never leaves a pact; F-M3 `adapters/db/erasure.py:116-118` and `:155-158` (`DELETE FROM data_exports ... RETURNING sink_key` always) with `app/erasure/tick.py:97-101` (files deleted only `if self._exports is not None`, after the commit, one `delete()` raise skips the rest); F-M4 `app/export/service.py:61-93` (no reuse, no count, `build_export` called inline at `:71`); F-M5 `adapters/db/erasure.py:65-66` (`LIMIT :limit` over `open` and `held`), no test with held requests beyond the batch (`grep held tests/app/test_erasure_tick.py` finds single-request cases only); F-M6 `tests/db/test_erasure_coverage.py:17-31` (FK-to-users columns plus text, text[] and jsonb only), while uuid columns without a foreign key exist: `0001_domain_events.py:217-218` (`pact_id`, `actor_id`), `0002_identity.py:65` (`family_id`), `0008_game_projections.py:61-63` (`session_id`, `owner_id`, `verifier_id`).

## Research Questions

1. F-M1: where can one check refuse every write of a user whose erasure is requested, without touching each command, and what stops a request that was in flight at the moment of the request?
2. F-M2: which role can leave a pact, and how can completion never anonymise a user who still sits in a live pact?
3. F-M3: how are export files and rows kept consistent when the tick has no sink, or one `delete()` fails?
4. F-M4: how is the number of export files per user bounded, and how does the zip leave the event loop?
5. F-M5: how does a held, blocked or not-yet-settled request stop starving the batch?
6. F-M6: which catalog rule catches a uuid user column without a foreign key, and which columns does it list today?
7. Which files does the round write (tests/db included), and which grants does 0010 gain?

## Selected Approach

**One central access check in `current_user` (F-M1), leave-first ordering plus a completion guard (F-M2), export rows deleted only for files that were deleted (F-M3), reuse-within-a-window under a per-user row lock and the zip in a thread (F-M4), a fair batch order with a `checked_at` column (F-M5), and a catalog rule for uuid columns with no foreign key (F-M6).** Migration stays 0010.

1. **F-M1 - refuse access once erasure is requested, in one place, plus a settle delay.**
   - `current_user` becomes `async` and, after the token verifies, asks `container.identity.access_open(user_id)` (new method: one `get_user`; false when `erasure_requested_at` is set; a missing user keeps today's behaviour, i.e. true, so unknown ids still fail at the command with 404 as now). A refused call raises the existing `_UNAUTHORIZED` (`http/deps.py:31-35`), the same body as a bad token. Every non-public router lists `Depends(current_user)` at router level (`http/me.py:33`, `pacts.py:25`, `planning.py:44`, `checkin.py:41`, `invites.py:84`, `stats.py:35`), so this one check covers profile, devices, pacts, planning, check-in, invites, stats, export and a second erasure request (F-m6) with no per-command edit. `/v1/me` reads are refused too (A1).
   - **Settle delay for the in-flight call.** A call that passed the check just before the request committed can still be committing when the next beat runs. `_PENDING` selects only requests with `requested_at <= :settled_before`, where `settled_before = now - erasure_settle_seconds` (new `Settings` key, default 60, comment "(proposal)"). `pending_requests(limit, settled_before)` is the new port signature. A request thus completes at least a minute after it was made; the 15-minute token no longer matters because every route refuses the user (the token is dead for the API, not for time).
   - **Tests.** `tests/http/test_erasure_routes.py` (or a new `tests/http/test_erasure_access.py`): after `DELETE /v1/me`, a `PATCH /v1/me`, `POST /v1/me/devices`, `POST /v1/pacts`, `POST /v1/me/export` and a second `DELETE /v1/me` with the still-valid token answer 401, and the erased row stays empty; a route-enumeration test (as `tests/http/test_pact_membership.py` enumerates routes) fails if a non-public route lacks `current_user`. Negative control: stub `access_open` to true (or drop the call), and the profile-patch test fails, as the review asked ("a profile patch after the request leaves the erased row empty"). A store test shows a request younger than the settle delay is not returned by `pending_requests`.
2. **F-M2 - leave first, complete only when no pact is open.**
   - The request handler runs after the pacts are left: `request_erasure` first runs `_leave_pacts` and `erase_user_blobs` (both idempotent: terminal pacts are skipped, `list_pacts_for` returns only memberships with `left_at IS NULL`, `adapters/db/pacts.py:97-101`), then commits the request. Any failure other than the two refusals already tolerated (`PactConflict`, `PactNotFound`) now propagates before a request exists: the user keeps access and repeats `DELETE /v1/me`; nothing is left half-done and unretried. `PactService.leave` refuses only a non-member or a terminal pact (`domain/pact.py:349-355`, `:403-415`), so skipping those two exceptions loses nothing.
   - **Why not leave in the tick:** the tick's logins cannot. `ct_erasure` has `pact_members` and `pacts` SELECT only (`adapters/db/grants.py:215-217`, `:197-203`); `ct_jobs` has `pact_members` SELECT only and no UPDATE on `pacts` (`grants.py:187-215`). Leaving needs `update_pact` and `update_member` (`app/pact/commands.py:379-381`) and a read of the full pact row: a wide new grant on the role that exists to anonymise. Rejected as Alternative B.
   - **Completion guard (the safety net for a race or a membership that slipped in):** the new store method `open_pacts(user_id)` returns the user's memberships with `left_at IS NULL` in a pact whose status is not `completed` or `ended`. `ErasureTick._complete` calls it in the claiming unit; a non-empty answer raises `_Blocked`: nothing is written, the request stays `open`, and `ErasureCounts` gains `blocked`. 0010 grants `ct_erasure` `SELECT (status)` on `pacts` and `SELECT (left_at)` on `pact_members` (and the matching revokes, and the matrix in `grants.py`). Every beat asks again, so a pact that ends (the partner left, the pact completed) lets the request through.
   - **Tests.** `test_erasure_commands.py`: a leave that raises a non-conflict exception leaves no request row and the user's refresh tokens unrevoked; repeating the call completes the leave and records the request (the "failed leave" the review asked for); blobs erased once. `test_erasure_tick.py`: a request whose user is in an active pact is not anonymised and counts `blocked`; after the pact ends it completes. Negative control: remove the guard call, and the blocked-pact test fails (the user is anonymised while a member). `tests/db/test_erasure_store.py`: `open_pacts` against Postgres as `ct_erasure`, and the grant check that `ct_erasure` still cannot UPDATE `pacts.status`.
3. **F-M3 - delete export files first, rows only for deleted files.**
   - The tick lists the user's export keys through a new store method `export_keys(user_id)` (`ct_erasure` already holds SELECT and DELETE on `data_exports`; `_DELETER` in `grants.py:97-98`, and the `data_exports` entry exists), deletes each file through the sink, one `try/except` per key (a failed key is counted and logged by class, never aborts the batch), and passes the keys that went to `erase_user(..., exports_deleted=keys)`. `erase_user` then runs `DELETE FROM data_exports WHERE user_id = :user_id AND sink_key = ANY(:keys)` and returns nothing to delete afterwards. A key whose delete failed, every key when `exports is None` (no sink on this tick), and any row not listed, stays: its row remains `ready`, retention (which has the sink) expires and deletes it at `expires_at` (`app/retention/tick.py:178-181` skips only when it has none), so no zip is left that nothing names, and the file is never outlived by more than `export_ttl_hours`. Files are deleted before the commit (F-m9): if the commit then fails, the row says `ready` and `read_export_file` answers 404 (`get` returns `None`, `export/service.py:123-125`), which is the safe side.
   - `ErasureResult.sink_keys` is replaced by `exports_kept: int` (count only, for the log line); `ErasureCounts` gains `exports_kept`.
   - **Tests.** `test_erasure_tick.py`: no sink -> rows kept and the request done; a sink whose `delete` raises on key 1 of 3 -> keys 2 and 3 deleted, row 1 kept, request done; ordering: the file is gone before the rows (a sink recording the row count at `delete` time). Negative control: restore the unconditional row delete, and the no-sink test fails. `tests/db/test_erasure_store.py`: `erase_user` with `exports_deleted=[]` keeps the row. After erasure the kept row's user is a pseudonym and `PERSONAL_DATA_MAP["data_exports"]` handling changes from `_D` to a documented "deleted with its file, else kept until retention" (comment, `Handling.DELETE_ROW` stays correct for the coverage test).
4. **F-M4 - reuse a ready export under a user-row lock; build the zip in a thread.**
   - `request_export`'s handler first takes the user row lock (`SELECT id FROM users WHERE id = :u FOR UPDATE`, through a new `ExportStore.lock_user(user_id)`: `ct_api` holds UPDATE on `users` columns, `grants.py:127-131`, which is the privilege `FOR UPDATE` needs), then asks `ready_export(user_id, since)` for the user's newest `ready` export with `created_at >= now - export_reuse_minutes` (new `Settings` key, default 60, "(proposal)") and `expires_at > now`. If one exists the handler returns it and writes no event and no file. Otherwise it builds the zip with `await asyncio.to_thread(build_export, data, now)` (`build_export` is pure and takes only its arguments, `app/export/builder.py:82-90`) and proceeds as today. The lock serialises two parallel requests of one user: the second sees the first's row only after the commit, so a loop of parallel requests cannot create more than one file per window; files per user are bounded by `export_ttl_hours / (export_reuse_minutes/60)` = 24 per day at worst.
   - **Why reuse and not a cap (Alternative C):** a cap needs a new 429 response and an OpenAPI and contract regeneration (`packages/contracts`), reuse keeps the 202 contract unchanged. The cost is a zip up to an hour old; A3.
   - **Tests.** `test_export_service.py`: a second request within the window returns the same `export_id` and `sink.put` is called once; after the window a new export is built; an expired export is not reused; the build runs off the event loop (a patched `build_export` that records `threading.current_thread()` differs from the loop's thread). `tests/db/test_export_store.py`: `ready_export` and the row lock against Postgres as `ct_api` (two concurrent calls yield one row). Negative control: remove the reuse lookup and the same-id test fails.
5. **F-M5 - a fair batch order.**
   - `erasure_requests` gains `checked_at timestamptz NULL` (0010 edited, `ct_erasure` gets `UPDATE (checked_at)` next to `(completed_at, status)`, `0010:134`, and the revoke and the matrix). `_PENDING` becomes `WHERE status IN ('open','held') AND requested_at <= :settled_before ORDER BY (status = 'held'), checked_at NULLS FIRST, requested_at, id LIMIT :limit`: open before held (the review's recommendation), and inside each group the request asked longest ago goes first. Every request the beat does not complete (held, blocked, hold check) gets `checked_at = now` in its own small unit (as `_mark_held` does today, `app/erasure/tick.py:73-76`), so a held or blocked request moves to the back of its group and the rest rotates through the batch. More held than the batch size can no longer starve an open request, and many blocked open requests cannot starve each other or the held ones past one rotation.
   - **Why a column and not just `ORDER BY status`:** sorting open before held fixes only held-first starvation. Ten open requests that stay open (blocked by an open pact, F-M2; each beat) would fill the batch for ever and starve every newer one the same way. A rotation key fixes the class, not the one instance.
   - **Tests.** `test_erasure_tick.py`: `erasure_batch` = 2, five held requests older than one open request: the open one completes in the first beat (negative control: sort by `requested_at` only, as round 1, and it fails); three blocked open requests ahead of a fourth: the fourth completes within two beats; `tests/db/test_erasure_store.py`: `pending_requests` order and the `settled_before` filter against Postgres.
   - **F-m4 (retention, small):** `RetentionTick._step` pages past held rows: `due(kind, before, limit, offset)` is called in a loop, `offset` growing by the rows seen (nothing is removed until the loop ends), until `retention_batch` free rows are collected, a page comes back short, or `retention_max_pages` (new key, 5) is reached. `tests/app/test_retention_tick.py`: more held rows than `retention_batch` ahead of a free one: the free one is pruned (negative control: one page only). `tests/db/test_retention_store.py` (round 1's file, the one the plan missed): `due` honours `offset`.
6. **F-M6 - the coverage guard collects uuid columns with no foreign key.**
   - `_USER_COLUMNS` gains a third catalog query: every `public` column of data type `uuid` that is not named `id` and has no foreign-key constraint of any kind (`pg_constraint` `contype = 'f'` on that attribute). It joins `keys | texts`. Each hit must be in `PERSONAL_DATA_MAP` or in a new explicit list `NOT_A_USER_ID` in `cotraining.app.erasure.model` (`(table, column) -> reason`), asserted by the same test. Today the rule finds exactly: `domain_events.pact_id` and `.actor_id`, `refresh_tokens.family_id`, `game_facts.session_id`, `.owner_id` and `.verifier_id` (grep of the migrations above; the plan confirms it against the catalog). `domain_events.actor_id`, `game_facts.owner_id` and `.verifier_id` are user ids: `actor_id` is added to the map as `Handling.EVENTS` (`owner_id` and `verifier_id` are in it already, `model.py:106`); `domain_events.pact_id`, `refresh_tokens.family_id` and `game_facts.session_id` go on `NOT_A_USER_ID` with a reason. The rule is a catalog fact, not a name pattern, so a column called `placed_by_user` is caught as well as `verifier_id`.
   - **Negative controls (two):** (a) the existing pattern, drop a map entry (`("game_facts","verifier_id")`) and the guard names exactly it (round 1's control used `devices.user_id`, which an FK query already caught); (b) a temporary table `CREATE TABLE zz_probe (who uuid)` in the test database makes the guard report `("zz_probe","who")` (the guard runs against a fresh migrated database in the test, `migrated_db`, so the table is dropped with it). A third test: `NOT_A_USER_ID` and `PERSONAL_DATA_MAP` do not overlap and name no missing column (extends `test_the_erasure_map_names_no_column_that_does_not_exist`).
   - **Integration note (not a defect):** the sibling migration 0009 adds `reports.target_id` and `holds.subject_id` (uuid, no FK; read in `C:/dev/af-wt/wp9-report-block-admin-r2/services/api/alembic/versions/0009_reports_blocks.py:56,97`), so the coverage test will fail at the merge until the integrator classifies them: they hold a user or an asset id and need `PERSONAL_DATA_MAP` entries. That is the guard working (review RT3 already names the sibling tables). State it in the changes log and in DECISIONS.

**Rationale:** F-M1 has one natural choke point: every route depends on `current_user` (the AGENTS.md rule that makes AC-X8 enforceable), and the review's other option (delay completion past 15 minutes) leaves seven write paths open for 15 minutes and writes onto the erased row if any lands after completion. F-M2's leave cannot move to the tick without widening the anonymising role, so the leave goes first, where `ct_api` has the grants, and the tick only guards. F-M3 follows the retention step's own pattern (file first, row after, no sink -> skip, `retention/tick.py:178-181`). F-M5's rotation key is the smallest change that fixes the class of starvation F-M2's guard would otherwise introduce.

**Pattern reference:** one access check at the router dependency `cotraining/http/deps.py:50-54` and `require_member` `:70-74` (a DB read in a dependency, 404 or 401 body unchanged); grants as literals in the revision and the matrix in step `cotraining/adapters/db/grants.py:55-100` with `tests/db/test_grants.py`; store method plus fake in `tests/fakes.py:1226-1318` (`InMemoryErasureStore`); one command one event `cotraining/app/events.py:1-17`; negative control as `test_a_column_left_out_of_the_map_is_reported` (`tests/db/test_erasure_coverage.py:66-72`).

### Files the round writes

(The plan must list every one; round 1's wave stopped on a file written but not listed.)

- Source: `services/api/alembic/versions/0010_erasure_export_retention.py`; `services/api/cotraining/adapters/db/grants.py`; `services/api/cotraining/adapters/db/erasure.py`; `services/api/cotraining/adapters/db/export.py`; `services/api/cotraining/adapters/db/retention.py`; `services/api/cotraining/app/ports.py`; `services/api/cotraining/app/erasure/commands.py`; `services/api/cotraining/app/erasure/tick.py`; `services/api/cotraining/app/erasure/model.py`; `services/api/cotraining/app/export/service.py`; `services/api/cotraining/app/retention/tick.py`; `services/api/cotraining/app/identity/commands.py` (`access_open`); `services/api/cotraining/http/deps.py`; `services/api/cotraining/settings.py` (`erasure_settle_seconds`, `export_reuse_minutes`, `retention_max_pages`); `services/api/cotraining/jobs/tick.py` (the log line gains `blocked` and `exports_kept`).
- Tests: `services/api/tests/fakes.py`; `services/api/tests/app/erasure_support.py`; `services/api/tests/app/test_erasure_commands.py`; `services/api/tests/app/test_erasure_tick.py`; `services/api/tests/app/test_export_service.py`; `services/api/tests/app/test_retention_tick.py`; `services/api/tests/http/test_erasure_routes.py`; `services/api/tests/http/test_export_routes.py` (401 after the request); `services/api/tests/http/conftest.py` (only if the container's `identity` fake needs it); `services/api/tests/test_settings.py`; `services/api/tests/test_tick.py` (log line); and the DB tests `services/api/tests/db/test_erasure_store.py`, `services/api/tests/db/test_export_store.py`, `services/api/tests/db/test_retention_store.py`, `services/api/tests/db/test_erasure_coverage.py`, `services/api/tests/db/test_erasure_migration.py` (new column, new grants, downgrade), `services/api/tests/db/test_grants.py` (the matrix). `tests/db/support.py` only if a helper is needed.
- Docs and tracking: `docs/DECISIONS.md` (the W10 section, item "Rework round 2"), `services/api/AGENTS.md`, `packages/contracts/openapi.json` and `schema.d.ts` only if a route description changes (none planned: no new status code); `.rpi-tracking/plans/2026-12-28/wp9-erasure-export-retention-r2-plan.md`, `.rpi-tracking/changes/2026-12-28/wp9-erasure-export-retention-r2-changes.md`, the review and findings files.
- Not touched: `apps/`, `scripts/spikes/`, `infra/`.

**Implementation impact (preview, not a plan):** the same areas as the list above; one revision edit (0010: `erasure_requests.checked_at`, `ct_erasure` SELECT on `pacts.status` and `pact_members.left_at`, UPDATE on `checked_at`, with revokes), no new revision.

## Evidence

### Codebase

- `services/api/cotraining/adapters/db/erasure.py:62-68` - `_PENDING` is `status IN ('open','held') ORDER BY requested_at, id LIMIT :limit`: no `due_at`, no settle time, held rows in the same batch (F-M1, F-M5).
- `services/api/cotraining/http/deps.py:50-62` - `current_user` is sync and verifies the JWT only; `get_container` hides `ServiceUnavailable` as 503 (`:42-47`). Every router lists it (`http/me.py:33`, `pacts.py:25`, `planning.py:44`, `checkin.py:41`, `invites.py:84`, `stats.py:35`).
- `services/api/cotraining/adapters/auth/jwt_tokens.py:45,80-90` - lifetime `access_token_minutes`; `exp` is checked against the injected clock with no leeway, so a token issued just before the request works up to 15 minutes after it.
- `services/api/cotraining/app/identity/commands.py:184,364,433-460` - sign-in and a refresh refuse a user with `erasure_requested_at` (`:184`, `:364`); `update_profile` reads `get_user` and writes with no check.
- `services/api/cotraining/app/erasure/commands.py:76-105` - the request handler commits, then `_leave_pacts` and `erase_user_blobs` run; `_AlreadyRequested` makes a repeat call skip to the follow-ups (`:95-98`).
- `services/api/cotraining/adapters/db/pacts.py:97-101,248-250` - `list_pacts_for` returns memberships with `left_at IS NULL`; terminal pacts are skipped by the caller (`commands.py:112-114`).
- `services/api/cotraining/domain/pact.py:349-355,403-415` - `Leave` refuses only a non-member and the two terminal states, and ends the pact for everyone; `PactService.leave` writes pact and member and one event (`app/pact/commands.py:379-381`).
- `services/api/cotraining/adapters/db/grants.py:187-217` - `ct_erasure` on `pacts` has SELECT (id, created_by) and UPDATE (forfeit_text) only; `pact_members` SELECT (pact_id, user_id) only; `ct_jobs` has no UPDATE on either.
- `services/api/cotraining/adapters/db/erasure.py:116-123,148-158` - `erase_user` always runs `_DELETE_EXPORTS` and returns the keys; `app/erasure/tick.py:97-101` deletes the files afterwards and only with a sink; a raising `delete` ends the loop (F-M3).
- `services/api/cotraining/app/retention/tick.py:155-162,178-181` - the export step deletes the file first, then marks the row, and is skipped without a sink: the pattern F-M3 copies.
- `services/api/cotraining/app/export/service.py:61-93` - `request_export` builds inline (`:71`), puts, inserts a row and one event; no lookup of earlier exports.
- `services/api/cotraining/adapters/db/retention.py:30-48` - `_DUE` statements are `ORDER BY expiry, id LIMIT :limit` with no offset (F-m4).
- `services/api/tests/db/test_erasure_coverage.py:17-31,44-49` - the guard collects FK-to-users columns and text-like columns only.
- `services/api/alembic/versions/0010_erasure_export_retention.py:64-76,131-139` - `erasure_requests` has no `checked_at`; `ct_erasure` holds `UPDATE (completed_at, status)`; `ct_api` holds SELECT and INSERT on `data_exports` and UPDATE on `users (erasure_requested_at)`.
- Uuid columns with no foreign key: `alembic/versions/0001_domain_events.py:217-218`, `0002_identity.py:65`, `0008_game_projections.py:61-63`; the sibling's `0009_reports_blocks.py:56,97` in `C:/dev/af-wt/wp9-report-block-admin-r2` adds `reports.target_id` and `holds.subject_id`.
- Verbatim command run today: `git -C C:/dev/af-wt/wp9-erasure-export-retention-r2 rev-parse HEAD` printed `09966081dc4bbc1d09c171593acfd3a3f0854799`; `git status --short | wc -l` printed 66 (round 1 staged).

### External

- None. No SDK or web documentation is relied on.

### Conventions Observed

- One router dependency enforces auth on every route - `cotraining/http/*.py` router declarations listed above; membership is a second dependency that reads the database - `http/deps.py:70-74`.
- Grants are literals in the revision, mirrored in `GRANTS` and compared by `tests/db/test_grants.py` - `grants.py:1-49`, `0010:120-155`.
- A store port has a Postgres adapter and an in-memory fake in `tests/fakes.py`; a DB test per adapter runs on the compose Postgres - `tests/fakes.py:1226`, `tests/db/test_erasure_store.py`.
- Every number lives in `cotraining.settings`, with a "(proposal)" comment where RETENTION.md leaves it open - `settings.py:166-170`.
- Bookkeeping updates write no domain event - `app/erasure/tick.py:73-76` and DECISIONS W10 item 6.

## Alternatives Evaluated

### Alternative A: F-M1 by delaying completion past the access-token life only

- Summary: `requested_at + access_token_minutes` before a request is eligible; no access check.
- Pros: one SQL condition; no change to `current_user`.
- Cons: for 15 minutes the user can register devices, create or join a pact, request exports and patch the profile; the pact join is not undone by completion (F-M2's guard would block it); a second request after completion stays possible.
- Rejected because: it leaves the review's write list open (`commands.py:432`, `deps.py:50`), and the review wanted a test that a profile patch after the request writes nothing. Kept in the selected approach only as the 60-second settle for the in-flight call.

### Alternative B: F-M2 by leaving pacts in the tick

- Summary: a tick step leaves each open pact for a requested user, then completes.
- Pros: retries by itself; the user cannot leave work half done.
- Cons: needs `ct_erasure` or `ct_jobs` to UPDATE `pacts` and `pact_members` and read the full pact row (`grants.py:187-217`), widening the role whose purpose is the narrowest anonymisation (ADR-05); the leave command's own uow reads many columns.
- Rejected because: the same safety comes from leaving first (the request does not exist unless the leave worked) plus a SELECT-only guard, with a grant that cannot change data.

### Alternative C: F-M4 with a per-user cap and a 429

- Summary: refuse the (n+1)th export in `export_ttl_hours`.
- Pros: always a fresh export; explicit.
- Cons: a new response code, `openapi.json` and `schema.d.ts` regeneration, the mobile client's contract; needs the same row lock to be exact.
- Rejected because: reuse bounds the files without a contract change; a settings key can still turn the window to 0 for a fresh build every time.

### Alternative D: F-M5 by sorting open before held only

- Summary: `ORDER BY (status = 'held'), requested_at`.
- Pros: no column, no migration change.
- Cons: ten open requests that cannot complete (blocked by a pact, F-M2) starve every newer request exactly as held ones do; a held request after the tenth never gets asked again.
- Rejected because: it fixes the instance the review found and creates the same defect for the guard this round adds. Kept as the first sort key.

### Alternative E: F-M6 by a name pattern (`*_id`, `*_by`)

- Summary: collect uuid columns whose name looks like a user key.
- Pros: shorter list to classify.
- Cons: a name is a convention: `target_id`, `subject_id`, `placed_by` are all different shapes, and `family_id` matches while `who` does not.
- Rejected because: the catalog rule (uuid, not `id`, no foreign key) needs no naming guess and lists only six columns today; the review allowed either.

## Open Decisions for the User

- Access after an erasure request is total, reads included (A1) - options: (a) 401 on every route, reads too (selected); (b) refuse writes only, leave `GET` open until completion. Recommend (a): it matches "cuts the user's access" and one check serves all routes; (b) needs a method check in the dependency. David may prefer (b) so the app can still show "deletion pending".
- Export reuse window (A3) - 60 minutes by default (`export_reuse_minutes`); recommend keeping it; 0 means every request builds a fresh zip (bounded only by the row lock and `export_ttl_hours`).
- A request blocked by an open pact (A2) waits for the next beat without a time limit - recommend leaving it and having the beat's `blocked` count shown in the tick log; if David wants a deadline alarm at `due_at`, it is a follow-up (needs a notifier; none exists).
- The settle delay (`erasure_settle_seconds` = 60) is a proposal; recommend keeping it.
- Wiring the real `LegalHold` adapter remains the integrator's step when wp9-report-block-admin merges (`tests/test_legal_hold_seam.py` fails until it is wired); not decided here.

## Potential Next Research

- A real `LegalHold` adapter over the sibling's `holds` table, with a mapping test between its subject kinds and the stub's (RT17) - Reason: wiring waits for 0009 to merge. Reference: review RT1, RT17, RT30.
- A sink sweep for export keys with no row (F-m7, RT23, RT26) - Reason: a failed commit after `sink.put` leaves an orphan; belongs with the blob-sink adapter (WP4). Reference: review RT26.
- Tie the partner-push deletion to a subject id in the outbox payload instead of a display-name substring (F-m2, RT9, RT21, RT27) - Reason: over- and under-deletion; needs an outbox payload change in W5's trigger code. Reference: `adapters/db/erasure.py:121-125`.
- The access-request scope of the export (RT12): events other members recorded about the user - Reason: AC-9.2 reading, a spec question. Reference: review RT12.
- Run-time note for the implementer: other slices run the API's DB tests against the same compose Postgres; SQLSTATE XX000 on `ct_owner` is a concurrent run: wait and rerun, and say so in the changes log.
