<!-- markdownlint-disable-file -->
<!-- skill: rpi-research 1.1.0 | e8878b30dd5a | workflow: wf-wave run wf-wave-wp9-report-block-admin-r3 | agent: research:wp9-erasure-export-retention-r3 -->
# Research: wp9-erasure-export-retention-r3 (rework round 3: pact renewal, concurrent deletion, failed export deletes, bookkeeping guard, coverage probes)

**Commit:** 94c463362d05d55a3d019372e365e1318696575c (rounds 1 and 2 staged on top, uncommitted)
**Branch:** run/wp9-erasure-export-retention-r3
**Repo:** cotraining (worktree `C:/dev/af-wt/wp9-erasure-export-retention-r3`)
**Date:** 2026-12-29

Round 2's review (`.rpi-tracking/reviews/2026-12-28/wp9-erasure-export-retention-r2-review.md`) ended Needs Rework with one major (F-M3: a pact renewal copies an erasure-requested user into a new pending pact that blocks the completion for good) and four minors (F-m8 to F-m11). This research verifies each against the code at the commit above and selects the fix for each, with the exact file list the round writes. Run notes (unattended): rpi-research v1.1.0 e8878b30dd5a read from the platform (the lock's version and 12-char hash equal the header); rpi-conventions v1.1.13 67c025802547 (equal to the lock). No Agent tool: the lenses ran in this context. Platform record `delivery/cotraining/` (SPEC WP9, E9-2, E9-3, AC-9.2, AC-9.3) was not re-read: the round changes no requirement, and the review and DECISIONS items 14 and 15 carry the AC text the slice already cites.

## Scope and Success Criteria

- Scope in: the review's F-M3, F-m8, F-m9, F-m10, F-m11, every earlier fix kept; `PactService.renew`; the open-pacts rule; the request's concurrent insert; the retention export step; the erasure tick's failure handler; the coverage probe; DECISIONS item 14's A2 premise and a new item 16; `services/api/AGENTS.md`.
- Scope out: `apps/`, `scripts/spikes/`, `infra/`, any mobile UI; the real `LegalHold` adapter (named follow-up, below); RT26 (named-push subject id), RT19, RT28 and the other notes the review confirmed as stated limits. Migration number stays 0010 (edited in place; it is unmerged, DECISIONS item 14).
- Assumptions (nobody to ask, unattended): (1) "refuse or skip, as the design reads" is decided as refuse (below); (2) a retry marker column is acceptable in the unmerged 0010; (3) the compose Postgres may be shared with the sibling slice, so a SQLSTATE XX000 on `ct_owner` is a concurrent run: wait, rerun, note it; (4) the `citext` extension may not be creatable by the test role, so the citext probe skips itself where it cannot be created (see F-m11).
- Success criteria for this research:
  - the planner can begin without re-investigating the pact, retention or tick code;
  - every file the round writes, tests and `tests/db` included, is listed;
  - each finding has one selected fix and a negative control.

### Start Gates

- Already shipped: NO - `scripts/already-shipped.mjs --repo <worktree>` could not run: the platform's worktree list still names `C:/dev/af-wt/wp9-erasure-export-retention-r2`, which is gone, so the script's `git grep` there exited 128 (a tooling fault, not a result). Searched by hand instead: `git log --all -i -F --grep=wp9-erasure-export-retention-r3` and `git log --all -S"delete_attempted_at"` in `C:/dev/cotraining` return nothing; `git branch -a --list "*wp9-erasure*"` shows `run/wp9-erasure-export-retention`, `-r2` and this `-r3` (cut from 94c4633, no commit of its own); `git grep --untracked` for `erasure_requested_at` and `delivery_attempted`-style markers in the sibling worktree `wp9-report-block-admin-r3` over `app/pact` and `alembic` finds no renewal filter and no retry column. The rounds 1 and 2 of this slice are the staged base, not a shipped r3.
- Task kind: change - STAGE-INPUT `taskKind`; the task hardens an existing feature (rework round 3).
- Premise: CONFIRMED - each claim the task rests on, with its citation at the recorded commit:
  - `PactService.renew` copies every current member of a completed pact into a new `pending` pact: `services/api/cotraining/app/pact/commands.py:422-425` (`for member in _current(members)`: `insert_member`), and refuses only an `ended` pact (`:407-408`, `PARTNER_LEFT`); it never reads a user row.
  - `_leave_pacts` skips terminal pacts, so the requester stays a current member of a completed pact: `services/api/cotraining/app/erasure/commands.py:116-119` (`if pact.status in _TERMINAL: continue`; `_TERMINAL` from `domain.pact.TERMINAL`, `commands.py:41`).
  - `open_pacts` counts that new pending pact: `services/api/cotraining/adapters/db/erasure.py:80-84` (`left_at IS NULL AND p.status NOT IN ('completed','ended')`); the tick raises `_Blocked` on it every beat: `app/erasure/tick.py:167-168`.
  - The requester cannot sign or leave it: `current_user` answers 401 once `erasure_requested_at` is set (AGENTS.md, W10 rework round 2 F-M1; `http/deps.py`), so only the partner's leave releases it.
  - DECISIONS A2 says "Only a pact joined in flight can block" (`docs/DECISIONS.md:802`), and the tick docstring says the same (`app/erasure/tick.py:13-15`): both refuted by the three lines above. No test mentions renew in an erasure test (`grep -rn "renew" tests`: only pact, state-machine and route tests).
  - F-m8: `request_erasure` reads `open_request` then inserts (`app/erasure/commands.py:85-88`, `insert_request` at `adapters/db/erasure.py:179-190`) with no integrity mapping, against `ux_erasure_requests_open` (`alembic/versions/0010_erasure_export_retention.py:80-81`); the only caught exception is `_AlreadyRequested` (`commands.py:101-104`).
  - F-m9: the export step marks nothing on a failed delete (`app/retention/tick.py:111-130`); `_DUE[DATA_EXPORT]` orders `expires_at, id` (`adapters/db/retention.py:54-58`), so a failing row stays first; the paging loop steps past held rows only (`tick.py:137-149`).
  - F-m10: `_mark_waiting` is called bare inside `except Exception` (`app/erasure/tick.py:116-119`), while the docstring says the requests behind still run (`:33-36`).
  - F-m11: probe (c) creates `varchar`, `char`, `json` and `varchar[]` columns only (`tests/db/test_erasure_coverage.py:106-121`); the query's `udt_name = 'citext'` and `_text`, `_bpchar`, `_citext` branches (`:53-55`) have none. `citext` appears nowhere else in `alembic`, `cotraining` or `tests`.

## Research Questions

1. Refuse or skip in `renew`, and how is "erasure requested" read in the command's transaction?
2. What must `open_pacts` stop counting, so a pact the user cannot sign or leave never blocks?
3. How does a concurrent second deletion answer the open request's id?
4. How do permanently failing export deletes stop filling the retention batch?
5. How is the failure handler's bookkeeping write guarded?
6. How do the citext and text-array branches of the free-text guard each get a probe?
7. Which files does the round write, and what does the DECISIONS record say?

## Selected Approach

Seven small changes, no new module: (a) `PactService.renew` refuses with the existing `PARTNER_LEFT` conflict when any current member's erasure is requested or done; (b) `open_pacts` stops counting a `pending` pact; (c) the request maps the unique violation to the open request's id; (d) a retry marker `data_exports.delete_attempted_at` orders failing export rows behind fresh ones; (e) the erasure tick's failure handler guards its bookkeeping write; (f) the coverage probe gains the citext and text-array branches; (g) DECISIONS item 16 and the corrected A2.

**Rationale:**

- (a) Refuse, not skip. A skip leaves a one-member pending pact the partner did not ask for and silently changes "same members and terms" (`commands.py:393-394` docstring, W4 decision 3). A refusal reuses `PartnerLeft`'s meaning: the code already refuses an `ended` pact because a member left (`:407-408`; `model.py:16`), and an erasure request is a member leaving. It adds no error code, so no OpenAPI, contract or mobile change; the route already maps `PactConflict` to its 409 (`tests/http/test_pact_routes.py` covers the mapping for `partner_left`). It also covers the after-completion order: `erasure_requested_at` is never cleared, and the erased pseudonym row keeps it, so the check holds for both orders without reading `erased_at` (which `UserRecord` does not carry, `app/ports.py:121`). The user is read in the same transaction through `uow.identity.get_user` (the `ErasureService` uses the same call, `commands.py:79`); a requester could learn nothing new, since the partner is told by the ended pact anyway. Negative control: drop the check, and the two order tests fail.
- (b) Exclude `pending`. After a request no one can sign for the user (401), so a pending pact the user sits in can never activate and the user can never leave it; the request's own leave already removed every pending pact the user was in before it recorded anything (`_leave_pacts`, `commands.py:113-123`, non-terminal includes pending). So a pending membership at completion time is only the race residue of a renewal that read the user before the request committed (read-committed, no lock). Letting it block repeats F-M3; letting the completion proceed leaves the erased pseudonym in a pending pact, exactly as it already stays in completed ones (`left_at` unset, `pact_members.user_id` kept as pseudonym, DECISIONS item 1), and the partner can leave that pact. `active` and `paused` still block: only a refused leave can leave one there, and the completion should wait on that. This closes the race without a lock, a post-commit sweep or a `ct_erasure` grant on `signed_at`/`joined_at`: the SQL change is one more status in the `NOT IN` list at `adapters/db/erasure.py:83`, the fake's tuple at `tests/fakes.py:1327-1334` changes alike, and `ct_erasure` already reads `pacts.status` (item 14). Negative control: restore the old list, and the DB test's pending expectation fails.
- (c) Mirror `PactMemberTaken`: the store maps a unique violation to a port exception, the service re-reads. `SqlPactStore.insert_member` does this at `adapters/db/pacts.py:229-234` with `_is_unique_violation` (`adapters/db/identity.py:177`), which the erasure store can reuse or copy (it must not import across adapters if the repo forbids it: `pacts.py` and `identity.py` are siblings, so a shared helper is the planner's call). The failed insert aborts the unit's transaction, so `request_erasure` catches the port exception around `run_command`, then re-reads `open_request` in a fresh unit and answers its id (as the `_AlreadyRequested` branch does, `commands.py:103-104`). A second, serial call already answers the id; the new two-call test makes the fake raise on the second insert.
- (d) Retry marker, ordered like the erasure tick's `checked_at` (`adapters/db/erasure.py:71-75`, `NULLS FIRST`). `delete_attempted_at timestamptz NULL` on `data_exports`; `_DUE[DATA_EXPORT]` orders `delete_attempted_at NULLS FIRST, expires_at, id`; a new `RetentionStore.mark_delete_failed(ids, at)` writes it for the keys whose delete raised, in the same step transaction before `commit`. A failing row then sorts behind every never-tried row and rotates among failed rows by oldest attempt, so it cannot hold the front of a 500-row batch for good and no later export is starved (the starvation F-M5 closed for held requests). Needs: the column in 0010's `CREATE TABLE` (`alembic/versions/0010_...py:83-92`) and `GRANT UPDATE (status, delete_attempted_at) ON data_exports TO ct_jobs` (`:155`) with the matching `grants.py` matrix entry (`adapters/db/grants.py:487`). The column is a timestamp: not a uuid, not free text, so the coverage map needs no entry. The downgrade drops the table, so it needs no change.
- (e) `_mark_waiting` in the failure handler goes through a guarded call: `try: await self._mark_waiting(...) except Exception as exc: failures.append(type(exc).__name__)` and `continue`, class name only (the tick's logging rule). The held and blocked branches' own bookkeeping already sits inside the outer `try`, so a raise there reaches the same guarded handler. Test: a store whose `mark_checked` raises on one request; the request behind still completes; negative control: unguard, and the test fails.
- (f) Probe the two branches. Add `char(1)[]` (the `_bpchar` array name) and `text[]` to the table of probe (c); add a `citext` and `citext[]` column in a separate probe that first tries `CREATE EXTENSION IF NOT EXISTS citext` inside a transaction it rolls back, and skips with the reason when the extension is unavailable or the role may not create it (assumption 4). Run the catalog query on that same connection, because the uncommitted table is invisible to `_schema_columns`'s own engine (`test_erasure_coverage.py:63-69`), so `_schema_columns` takes an optional connection. Negative control, in the changes log: drop `OR udt_name = 'citext'` and the array names from `_TEXT_COLUMNS`, and show each new probe fail.
- (g) DECISIONS: replace A2's last sentence ("Only a pact joined in flight can block") with the corrected premise (a pending pact joined after the request, by a renewal, can; refused at the renewal, ignored at completion), and record item 16, "Rework round 3", with the decisions above and the named follow-up below.

**Pattern reference:** `app/pact/commands.py:407-408` (the refusal code), `adapters/db/pacts.py:229-234` (unique violation to port exception), `adapters/db/erasure.py:71-75` and `app/erasure/tick.py:101-119` (a rotating marker and a guarded failure handler).

**Implementation impact (preview, not a plan). Every file the round writes:**

- `services/api/cotraining/app/pact/commands.py` (renew refuses)
- `services/api/cotraining/app/erasure/commands.py` (catch the port exception, re-read; docstring)
- `services/api/cotraining/app/erasure/tick.py` (docstring lines 13-15 and the guarded bookkeeping write)
- `services/api/cotraining/app/ports.py` (a request-open exception; `RetentionStore.mark_delete_failed`; `ErasureStore.open_pacts` docstring)
- `services/api/cotraining/adapters/db/erasure.py` (`_OPEN_PACTS` list; map the unique violation in `insert_request`)
- `services/api/cotraining/adapters/db/retention.py` (the order and `mark_delete_failed`)
- `services/api/cotraining/app/retention/tick.py` (call `mark_delete_failed` for the failed rows; docstring)
- `services/api/alembic/versions/0010_erasure_export_retention.py` (column and grant; the file's own docstring)
- `services/api/cotraining/adapters/db/grants.py` (the `data_exports` entry for `ct_jobs`, and the docstring line 40-41 if it lists columns)
- `services/api/tests/fakes.py` (fake `open_pacts`; fake `insert_request` raising the port exception on a second open request; `InMemoryRetentionUnit` ordering and `mark_delete_failed`; the fake `RetentionRow`)
- `services/api/tests/app/test_pact_commands.py` (renew refused after a request and after a completion, both with a user whose erasure is requested; negative control)
- `services/api/tests/app/test_erasure_commands.py` (two concurrent deletions)
- `services/api/tests/app/test_erasure_tick.py` (guarded bookkeeping; pending pact no longer blocks; the line-384 filter comment)
- `services/api/tests/app/test_retention_tick.py` (failed rows rotate, a fresh export behind a full batch of failing ones still expires)
- `services/api/tests/db/test_erasure_store.py` (pending no longer blocks; active still does; the unique violation answered through the SQL store)
- `services/api/tests/db/test_retention_store.py` (the order and `mark_delete_failed` in SQL; the column exists)
- `services/api/tests/db/test_erasure_coverage.py` (probe branches; optional connection)
- `services/api/tests/db/test_erasure_migration.py` and `services/api/tests/db/test_grants.py` (only if they list `data_exports` columns or the `ct_jobs` update set; the grants test is driven by the matrix in `grants.py`, so likely unchanged: the planner confirms)
- `docs/DECISIONS.md` (A2's sentence, item 16)
- `services/api/AGENTS.md` ("Erasure, export and retention" section: the renewal rule and the open-pact rule, if it states the old premise; the Overview paragraph is confirmed below)
- `.rpi-tracking/` plan, changes, review and findings files of this round

No `apps/`, `scripts/spikes/`, `infra/` or `packages/contracts` file: `PARTNER_LEFT` is an existing code, so the OpenAPI schema does not change.

## Evidence

### Codebase

All paths under `services/api/` unless stated, at 94c4633 plus the staged rounds.

- `cotraining/app/pact/commands.py:393-428` - `renew`: ended refused `:407-408`, `_decide(... Renew ...)` `:409`, new pending pact `:410-421`, every current member copied `:422-425`; no user read.
- `cotraining/app/pact/model.py:16` - `PARTNER_LEFT = "partner_left"`, "an ended pact has one member left: it cannot renew".
- `cotraining/app/erasure/commands.py:76-98,113-123` - request order (leave, erase blobs, then the handler); `_leave_pacts` skips terminal pacts and swallows `PactConflict`/`PactNotFound`.
- `cotraining/app/erasure/commands.py:101-104` - `_AlreadyRequested` is the only mapped duplicate.
- `cotraining/adapters/db/erasure.py:80-84` - `_OPEN_PACTS`; `:71-75` - `_PENDING` ordering; `:179-190` - `insert_request` unmapped.
- `cotraining/adapters/db/pacts.py:229-234` and `adapters/db/identity.py:177` - the unique-violation mapping to copy.
- `cotraining/app/erasure/tick.py:97-119,167-168` - the isolation `try`, the bare `_mark_waiting`, the blocked check; docstring `:13-15,33-36`.
- `cotraining/app/retention/tick.py:111-130,137-149` and `adapters/db/retention.py:54-58` - the export step and its order.
- `alembic/versions/0010_erasure_export_retention.py:80-81,83-92,120,143,154-155` - the open-request index, `data_exports`, and the grants.
- `tests/db/test_erasure_coverage.py:50-57,106-121` - the query and probe (c).
- `tests/db/test_erasure_store.py:405-428` - the `open_pacts` DB test (pending blocks today: `:411-417`).
- `tests/fakes.py:1327-1334` (fake `open_pacts`), `:1485-1500` (fake retention `due`/`remove`).
- `services/api/AGENTS.md:5` - the Overview paragraph is main's 87bda29 text whole (it ends "proven by `tests/http/test_spike_s2_uvicorn.py`.") with one sentence appended: "Since W10 (`wp9-erasure-export-retention`) it serves account deletion ... (see "Erasure, export and retention" below)." No conflict marker remains in `AGENTS.md` or `docs/DECISIONS.md` (`grep '<<<<<<<'` empty). Confirmed.
- `docs/DECISIONS.md:802` (A2 premise), `:809-818` (item 15; round 3 is item 16), `:794` (item 8 names the 0009 wiring).

### External

None: no SDK or URL claim. The `citext` extension and `FOR UPDATE`-free design rest on PostgreSQL behaviour already used in the slice; the one runtime question (can the test role create `citext`) is settled by running it in the implement phase, not by documentation.

### Conventions Observed

- One command, one event; bookkeeping writes no event - `app/erasure/tick.py:60-63`, DECISIONS item 6.
- Port exceptions for constraint outcomes - `PactMemberTaken` (`app/ports.py:299`), `IdentityTaken` (`:186`).
- A rotating `checked_at`-style marker with `NULLS FIRST` - `adapters/db/erasure.py:71-75`.
- Exceptions logged by class name only - `app/erasure/tick.py` `failures`, `app/retention/tick.py` `export_errors`.
- Every negative control is a test that fails with the change reverted, recorded in the changes log - rounds 1 and 2.
- Migration 0010 is edited in place while unmerged - DECISIONS item 14.

## Alternatives Evaluated

### Alternative A: renew skips the erasing member

- Summary: copy only members whose erasure is not requested; the new pact holds the partner alone.
- Pros: the renewal succeeds; no new conflict path.
- Cons: a solo pending pact the partner never intended, a silent change of "same members" (`commands.py:393`), and no signal to the partner; the pact can still be re-added to by nothing, but it is a pact with no counterpart.
- Rejected because: the review offers either, and refusing matches how the code already treats a member who left (`:407-408`).

### Alternative B: a lock plus a second leave sweep after the request commits

- Summary: `FOR SHARE` on the members' user rows in `renew` and a post-commit `_leave_pacts` pass, so no pending pact can ever hold the requester.
- Pros: the race residue never exists.
- Cons: a new locking read in `PactStore`, a second set of commands after the commit (each its own event), and a failed sweep leaves the request recorded and the pact open.
- Rejected because: (b) makes the residue harmless without either, with a one-word SQL change; the lock would still leave the partner's pending pact to the partner.

### Alternative C: the tick applies the leave for a blocked user (RT25)

- Summary: `ErasureTick` ends the blocking pact itself.
- Pros: a blocked request has an exit of its own.
- Cons: `ct_erasure` is deliberately unable to change a pact (item 14); granting it would widen the least-privilege login for a case (b) removes.
- Rejected because: it needs new privileges and an event path through `PactService` the tick does not hold.

### Alternative D: page past failed export rows within the beat

- Summary: count a failed delete as the paging loop counts a held row, bounded by `retention_max_pages`.
- Pros: no schema change, no migration edit.
- Cons: the failing rows are retried at the front every beat, and 2500 stuck rows still starve every later export; it also has to move the file deletes into the paging loop.
- Rejected because: the retry marker bounds it for good, mirrors the erasure tick's `checked_at`, and costs one in-place column in an unmerged migration.

### Alternative E: a settings key capping the attempts per export

- Summary: stop trying after N failures and mark the row `expired` with its file left.
- Pros: rows leave the queue.
- Cons: a file would stay with no row naming it, which round 2's F-m1 and item 14 work to avoid; an invented number.
- Rejected because: it trades starvation for an orphan file.

## Open Decisions for the User

- Renew with an erasing member: refuse with `partner_left` (selected, no contract change) or skip the member - David may overturn; recorded in item 16.
- A pending pact the user sits in no longer blocks completion (selected). The alternative keeps it blocking and adds a lock and a sweep (Alternative B). The partner stays in a pending pact with a nameless member and can leave it; David may want a notifier for that case (follow-up).
- Retry marker column in 0010 (selected; schema change in an unmerged migration) versus paging only (Alternative D, no schema change).
- The sibling slice `wp9-report-block-admin-r3` adds `legal_hold` (migration 0009). Until it lands, `NoLegalHoldYet` stays wired and `tests/test_legal_hold_seam.py` guards the seam; the follow-up, named in item 16, is: wire the real `LegalHold` adapter over 0009's holds, classify `reports.target_id` and `holds.subject_id` in `PERSONAL_DATA_MAP`, re-point 0010's `down_revision` to 0009 and set `HEAD_REVISION` in `tests/db/support.py`. Whichever slice lands second does it.

## Potential Next Research

- A deadline alarm for a request past `due_at` and a partner notice for a pending pact with an erased member - Reason: `overdue=` is the only signal today. Reference: review follow-ups, `app/erasure/tick.py:113-114`.
- Subject-id matching of partner pushes (RT26) - Reason: needs an outbox payload change. Reference: review RT26.
- Whether `current_user`'s extra read per request needs measuring (RT30, RT42) - Reason: unmeasured cost. Reference: `http/deps.py:66`.
