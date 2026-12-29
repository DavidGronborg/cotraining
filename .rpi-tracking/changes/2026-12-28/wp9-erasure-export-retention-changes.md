<!-- markdownlint-disable-file -->
<!-- skill: rpi-implement 1.0.4 | fc18a1a671ed | workflow: wf-wave run wf-wave-wp9-report-block-admin | agent: implement:wp9-erasure-export-retention -->
<!-- skill: fabrik-data 1.0.1 | 960379dedae6 | workflow: wf-wave run wf-wave-wp9-report-block-admin | agent: implement:wp9-erasure-export-retention -->
# Changes: wp9-erasure-export-retention (erasure path, data export, retention in the tick)

**Related plan:** `.rpi-tracking/plans/2026-12-28/wp9-erasure-export-retention-plan.md`
**Implementation date:** 2026-12-28
**Cadence:** run-to-handoff (unattended, wf-wave)
**Worktree:** `C:/dev/af-wt/wp9-erasure-export-retention` (external repository `C:/dev/cotraining`, branch `run/wp9-erasure-export-retention`, base `313dd99`). Build, test and lint commands taken from the repository's `CLAUDE.md` and `services/api/AGENTS.md`.

## Summary

Account deletion, the data export and retention in the tick, for the data that exists before the WP4 gate (SPEC WP9, E9-2, E9-3, AC-9.2, AC-9.3), in migration 0010 (expand only, reversible, never auto-applied). `DELETE /v1/me` (as `ct_api`) records the request, cuts access at once (refresh tokens revoked, devices deleted, sign-in and refresh refused), leaves every open pact and erases blobs through a port; the tick's erasure step (as the `ct_erasure` login only) then anonymises the account in one transaction with one `user_erased` event: a per-erasure tombstone as actor, every payload key holding the user's id removed, personal rows deleted and free text cleared per a declared `PERSONAL_DATA_MAP`, the user row kept as a nameless pseudonym, `game_facts.verifier_id` cleared and the affected XP and badges rebuilt so the replay still equals the stored projections (AC-6.6, proven on the database). The export (`POST /v1/me/export`, `GET /v1/me/exports/{id}` and `/file`) builds a deterministic zip of the user's rows and own events (through a one-actor `SECURITY DEFINER` function, so `ct_api` still reads no event content), with partner ids replaced, behind an `ExportSink` port (local-file and in-memory adapters; the blob adapter is the WP4 follow-up). Retention (as `ct_jobs`) prunes expired refresh families, magic links, stale invites, delivered outbox rows and expired export files, and runs media expiry through an `AssetRetention` port with the pure day-91 rule. Erasure and retention read legal hold through a `LegalHold` port; **the hold does not exist on this base**, so the wired adapter is the clearly named seam `NoLegalHoldYet`, tests use a stubbed hold, and `tests/test_legal_hold_seam.py` fails as soon as a migration mentions `legal_hold` while the seam is still wired. A catalog-driven test fails on any user-referencing or free-text column missing from the erasure map (the recurrence guard). `node scripts/check.mjs` exits 0 with the slice staged (18 steps; pytest 1936 passed with `COTRAINING_REQUIRE_DB=1` semantics on the compose Postgres), and seven negative controls fail as intended.

## Changes

### Added

- `services/api/alembic/versions/0010_erasure_export_retention.py` — revision 0010 (revises 0008): `users.erasure_requested_at`, `users.erased_at`; tables `erasure_requests` (one open per user) and `data_exports`; function `ct_export_events(uuid)` (`SECURITY DEFINER`, owner `ct_owner`, EXECUTE to `ct_api` only); the `ct_erasure`, `ct_api`, `ct_jobs` and `ct_readonly` grants; a downgrade that revokes and drops everything and refuses while a user is erased or a request is open
- `services/api/cotraining/app/erasure/__init__.py`, `model.py` — `Handling`, `ErasureStatus`, `PERSONAL_KEYS`, `PERSONAL_DATA_MAP`, `ErasureCounts`
- `services/api/cotraining/app/erasure/commands.py` — `ErasureService.request_erasure` (request phase, one event `user_erasure_requested`, then the pact leaves and the blob eraser)
- `services/api/cotraining/app/erasure/tick.py` — `ErasureTick.complete_due` (completion phase; legal hold first; one `user_erased` event; projection rebuild; export files deleted after the commit)
- `services/api/cotraining/app/export/__init__.py`, `builder.py`, `service.py` — the deterministic zip and `ExportService` (request, status, file; `ExportUnavailable` without a sink)
- `services/api/cotraining/app/retention/__init__.py`, `tick.py` — `RetentionTick` (five steps, legal hold, media through `AssetRetention`), `asset_expired` over the pure media machine
- `services/api/cotraining/adapters/db/erasure.py` — `SqlErasureStore` (request methods as `ct_api`, completion SQL as `ct_erasure`)
- `services/api/cotraining/adapters/db/export.py` — `SqlExportStore` (the user's rows, events through `ct_export_events`)
- `services/api/cotraining/adapters/db/retention.py` — `SqlRetentionUnit` (one transaction per step, as `ct_jobs`)
- `services/api/cotraining/adapters/export_files.py` — `LocalFileExportSink` (key must be a canonical UUID; traversal refused)
- `services/api/cotraining/adapters/legal_hold.py` — `NoLegalHoldYet`: THE LEGAL-HOLD SEAM
- `services/api/cotraining/adapters/blobs.py` — `NoBlobsYet`, the production `BlobEraser` before WP4
- `services/api/tests/app/erasure_support.py`, `test_erasure_commands.py`, `test_erasure_tick.py`, `test_export_builder.py`, `test_export_service.py`, `test_retention_tick.py`
- `services/api/tests/test_export_files.py`, `services/api/tests/test_legal_hold_seam.py`
- `services/api/tests/http/test_erasure_routes.py`, `test_export_routes.py`
- `services/api/tests/db/test_erasure_migration.py`, `test_erasure_store.py`, `test_erasure_coverage.py`, `test_export_store.py`, `test_retention_store.py`
- `.rpi-tracking/changes/2026-12-28/wp9-erasure-export-retention-changes.md` — this log

### Modified

- `services/api/cotraining/app/ports.py` — `UserRecord.erasure_requested_at`; `UnitOfWork.erasure` and `.exports`; records `ErasureRequestRecord`, `ErasureResult`, `ExportRecord`, `ExportData`, `RetentionCandidate`; protocols `ErasureStore`, `ExportStore`, `RetentionStore`, `LegalHold`, `BlobEraser`, `ExportSink`, `AssetRetention`
- `services/api/cotraining/app/events.py` — the handler view forwards `erasure` and `exports`
- `services/api/cotraining/app/identity/commands.py` — sign-in (every provider, magic link, dev) and refresh refuse a user whose deletion is requested
- `services/api/cotraining/adapters/db/identity.py` — reads `erasure_requested_at`
- `services/api/cotraining/adapters/db/uow.py` — `erasure` and `exports` properties
- `services/api/cotraining/adapters/db/grants.py` — the 0010 matrix
- `services/api/cotraining/adapters/db/config.py` — `COTRAINING_DATABASE_URL_ERASURE`, `COTRAINING_EXPORT_DIR` readers
- `services/api/cotraining/settings.py` — seven W10 keys (proposals)
- `services/api/cotraining/composition.py` — `Container.erasure`, `.exports` (default `None`: 503), `legal_hold()` (the seam), `export_sink()`, `build_erasure_tick`, `build_retention_tick`
- `services/api/cotraining/jobs/tick.py` — retention and erasure steps (after check-in, before the drain), `RETENTION_OFF`, `ERASURE_OFF`, counts-only logging
- `services/api/cotraining/http/me.py` — `DELETE /v1/me`, `POST /v1/me/export`, `GET /v1/me/exports/{export_id}`, `GET /v1/me/exports/{export_id}/file`
- `packages/contracts/openapi.json`, `packages/contracts/src/schema.d.ts` — regenerated with `npm run generate -w @cotraining/contracts` (not hand-edited)
- `services/api/tests/fakes.py` — `FakeUnitOfWork` gains `exports` and `erasure`; `InMemoryExportStore`, `InMemoryErasureStore`, `InMemoryExportSink`, `RecordingBlobEraser`, `StubLegalHold`, `FakeAssetRetention`, `RetentionRow`, `InMemoryRetentionUnit`
- `services/api/tests/http/conftest.py` — the container carries a world's `erasure` and `exports` when it has them
- `services/api/tests/db/support.py` — `HEAD_REVISION` (now `"0010"`)
- `services/api/tests/db/test_checkin_migration.py`, `test_identity_migration.py`, `test_migration.py`, `test_outbox_migration.py`, `test_pact_migration.py`, `test_planning_migration.py`, `test_rescue_migration.py`, `test_stats_migration.py`, `test_migration_admin.py` — head asserts read `HEAD_REVISION`; `test_rescue_migration.py`'s `test_head_is_0008_and_...` renamed `test_head_and_...`; `test_migration_admin.py` gains the `0010-without-schema-create` case and its docstring names 0010
- `services/api/tests/db/test_grants.py` — `ct_erasure` now inserts events (it writes `user_erased`); the refusal case keeps `ct_readonly`
- `services/api/tests/db/test_outbox_migration.py` — `ct_jobs` may delete outbox rows since 0010 (retention); the old refusal moves to a new `test_at_0008_ct_jobs_cannot_delete_the_outbox`, and `ct_api` still cannot delete
- `services/api/tests/test_settings.py` — seven keys, count 88 → 95
- `services/api/tests/test_tick.py` — the new off-lines in the existing expectations; seven new tests (order, failure logging, run_tick, both builders)
- `services/api/AGENTS.md` — overview, jobs and adapters bullets, the two variables, and an "Erasure, export and retention" convention (the `PERSONAL_DATA_MAP` rule for every new table, the seam)
- `docs/DECISIONS.md` — "W10 decisions (slice wp9-erasure-export-retention, 2026-12-28)", items 1 to 13, above "David's decisions"

### Removed

- None.

## Validation

### Phase 1: Baseline and test head constant

- `uv sync --project services/api`, `npm ci` — pass.
- `node scripts/check.mjs` at `313dd99`, nothing changed — 17 of 18 steps ok; **pre-existing failure: mobile test** `components/PactBand.test.tsx:46` "Exceeded timeout of 5000 ms" (1 of 1360, under load from concurrent slices; `apps/` is outside this slice). The same step passed in the final run (85 of 85 suites). pytest at the baseline: 1863 passed.
- `uv run --directory services/api pytest tests/db -k "migration or grants or trigger"` after the `HEAD_REVISION` change — pass.

### Phase 2: Migration 0010 and the grant matrix

- `COTRAINING_REQUIRE_DB=1 uv run --directory services/api pytest tests/test_alembic_revisions.py tests/db -k "migration or grants or trigger"` — first run: two expected characterisation failures, both deliberate 0010 changes, updated and recorded under Additional or Deviating Changes (`ct_erasure` may now insert; `ct_jobs` may now delete outbox rows); then pass.
- `COTRAINING_REQUIRE_DB=1 uv run --directory services/api pytest tests/db/test_erasure_migration.py` — pass (6).

### Phase 3: Ports, model, settings and the request phase

- `uv run --directory services/api pytest tests/test_settings.py` and `python -m tools.scan` — pass; scan clean (every new default was already a settings value).
- `uv run --directory services/api mypy` — pass.
- `uv run --directory services/api pytest tests/app/test_erasure_commands.py` — pass (4).

### Phase 4: Completion phase, legal-hold seam and the `ct_erasure` store

- `uv run --directory services/api pytest tests/test_legal_hold_seam.py` — pass (3).
- `uv run --directory services/api pytest tests/app/test_erasure_tick.py` — pass (4).
- `COTRAINING_REQUIRE_DB=1 uv run --directory services/api pytest tests/db/test_erasure_store.py` — first run failed (a) on an over-narrow expectation about B's outbox rows (the commands themselves enqueue pushes to B naming A, which erasure correctly deletes; the assertion now counts them) and (b) on replay equality: clearing `game_facts.verifier_id` left the stored XP and badges stale. Fixed by rebuilding the affected projections in the completion (see Additional or Deviating Changes); then pass (2).
- `COTRAINING_REQUIRE_DB=1 uv run --directory services/api pytest tests/db/test_erasure_coverage.py` — pass (3).

### Phase 5: Export and retention

- `uv run --directory services/api pytest tests/app/test_export_builder.py tests/app/test_export_service.py tests/test_export_files.py` — pass.
- `COTRAINING_REQUIRE_DB=1 uv run --directory services/api pytest tests/db/test_export_store.py` — pass (2).
- `uv run --directory services/api pytest tests/app/test_retention_tick.py` and `COTRAINING_REQUIRE_DB=1 ... tests/db/test_retention_store.py` — pass.

### Phase 6: HTTP, composition and the tick wiring

- `uv run --directory services/api pytest tests/http` — pass.
- `uv run --directory services/api pytest tests/test_tick.py tests/test_composition.py` — pass.

### Phase 7: Contract and docs

- `npm run generate -w @cotraining/contracts` then `npm run check -w @cotraining/contracts` — pass ("committed client is current and type-checks").
- `uv run --directory services/api pytest tests/test_openapi.py tests/test_openapi_auth.py` — pass (every new route depends on `current_user`).
- `grep -n "W10 decisions" docs/DECISIONS.md` — line 751; every settings comment and the migration's guard cite items that exist (2 and 9).

### Phase 8: Project-wide validation (slice staged with `git add -A`; nothing committed)

- `node scripts/check.mjs` — **exit 0, "check: all 18 steps ok (--fast)"**: secret scan, scripts tests, infra verify self-test, infra verify, uv sync, ruff check, ruff format, mypy, pytest (**1936 passed**, the compose Postgres reachable, so no DB test skipped), scan, contracts, mobile lint, typecheck and test (85 of 85 suites), web lint, typecheck, test and build.
- No `setting the password of role ct_owner failed (SQLSTATE XX000)` occurred in any run; no concurrent-run wait was needed.
- `git diff --cached --stat 313dd99 -- apps scripts/spikes infra` — empty: no file under `apps/`, `scripts/spikes/` or `infra/` changed.

### Negative controls (Step 8.2)

Run by a script that patched one file, ran the named tests with `COTRAINING_REQUIRE_DB=1`, restored with `git checkout -- <file>` (from the staged index, never a temp copy), and re-ran them; `git diff --stat` was the same before and after all seven.

1. **Erasure leaving a row of the erased user** (the `devices` delete removed from `SqlErasureStore`) — `tests/db/test_erasure_store.py` fails: `assert {0, 1} == {0}` (a `devices.user_id` row of A, registered with a still-valid access token after the request, survives). Restored: pass.
2. **The payload value clear skipped** (`WHERE false AND jsonb_path_exists(...)`) — `test_erasure_store.py` fails: `assert not [(1, UUID(...), 'user_signed_up', {'user_id': '<A>'}), ...]`. Restored: pass.
3. **Retention deleting held data** (`RetentionTick` ignores the hold) — `tests/app/test_retention_tick.py` fails: `{'refresh_token': 1, ..., 'outbox': 2, ...} != {..., 'outbox': 1, ...}` (the held user's rows pruned). Restored: pass (and `tests/db/test_retention_store.py` with it).
4. **Erasure ignoring a hold** (`if False:` for `user_held`) — `tests/app/test_erasure_tick.py` fails: `assert (2, 0) == (1, 1)`. Restored: pass.
5. **One `PERSONAL_DATA_MAP` entry removed** (`devices.user_id`) — `tests/db/test_erasure_coverage.py` fails: "columns account deletion does not handle: [('devices', 'user_id')]". Restored: pass.
6. **One 0010 grant removed from `grants.py`** (`auth_identities` for `ct_erasure`) — `tests/db/test_grants.py` fails: "Extra items in the left set: ('auth_identities', 'ct_erasure', 'DELETE')". Restored: pass.
7. **A migration mentions `legal_hold` while `NoLegalHoldYet` is wired** (a `# legal_hold probe` comment in 0010) — `tests/test_legal_hold_seam.py` fails: "migrations ['0010_erasure_export_retention.py'] introduce a legal hold, but composition.legal_hold() still wires NoLegalHoldYet". Restored: pass. (The same control also lives in the suite as `test_the_seam_fails_once_a_migration_mentions_a_legal_hold` over a temporary versions directory.)

### Manual verification (pending human)

- The negative controls above are recorded with their failing output — How to verify: read this section and spot-run one (for example remove `"DELETE FROM devices WHERE user_id = :user_id",` from `cotraining/adapters/db/erasure.py` and run `COTRAINING_REQUIRE_DB=1 uv run --directory services/api pytest tests/db/test_erasure_store.py`) — Status: **pending human verification**
- No file under `apps/`, `scripts/spikes/` or `infra/` changed — How to verify: `git -C C:/dev/af-wt/wp9-erasure-export-retention diff --stat 313dd99 -- apps scripts/spikes infra` (against the base, since `main` has moved on) — Status: **pending human verification**
- The DECISIONS section names every assumption and follow-up — How to verify: read `docs/DECISIONS.md` "W10 decisions (slice wp9-erasure-export-retention, 2026-12-28)" — Status: **pending human verification**

## Plan step status

The plan is read-only after its gate: every step's mark lives here, never in the plan file.

| Step | Status | Note |
|---|---|---|
| Step 1.1 | `[x]` | baseline recorded above (one pre-existing mobile timeout) |
| Step 1.2 | `[x]` | `HEAD_REVISION` in `tests/db/support.py`; nine migration test files; `test_stats_events.py` asserts no head, unchanged |
| Step 2.1 | `[x]` | `0010_erasure_export_retention.py`; grants differ from the plan's list where noted below |
| Step 2.2 | `[x]` | `HEAD_REVISION = "0010"`; `0010-without-schema-create` case |
| Step 2.3 | `[x]` | `grants.py`, `test_grants.py`; negative control 6 |
| Step 2.4 | `[x]` | `tests/db/test_erasure_migration.py` |
| Step 3.1 | `[x]` | `settings.py`, `tests/test_settings.py` (95 keys) |
| Step 3.2 | `[x]` | `app/ports.py` |
| Step 3.3 | `[x]` | `app/erasure/model.py`; `claimed_at` is an instant and was dropped from `PERSONAL_KEYS` |
| Step 3.4 | `[x]` | `app/erasure/commands.py`, `tests/app/erasure_support.py`, `test_erasure_commands.py`, fakes |
| Step 3.5 | `[x]` | `app/identity/commands.py`, `adapters/db/identity.py` |
| Step 4.1 | `[x]` | `adapters/legal_hold.py`, `tests/test_legal_hold_seam.py`; negative control 7 |
| Step 4.2 | `[x]` | `app/erasure/tick.py`, `tests/app/test_erasure_tick.py` |
| Step 4.3 | `[x]` | `adapters/db/erasure.py`, `uow.py`, `tests/db/test_erasure_store.py` (a) to (g) |
| Step 4.4 | `[x]` | `tests/db/test_erasure_coverage.py`; negative control 5 |
| Step 5.1 | `[x]` | `app/export/builder.py`, `tests/app/test_export_builder.py` |
| Step 5.2 | `[x]` | `app/export/service.py`, `adapters/db/export.py`, `adapters/export_files.py`, tests |
| Step 5.3 | `[x]` | `app/retention/tick.py`, `adapters/db/retention.py`, tests |
| Step 6.1 | `[x]` | `http/me.py`, `tests/http/test_erasure_routes.py`, `test_export_routes.py`; `http/deps.py` not needed |
| Step 6.2 | `[x]` | `adapters/db/config.py`, `composition.py`; builder tests placed in `tests/test_tick.py` |
| Step 6.3 | `[x]` | `jobs/tick.py`, `tests/test_tick.py` |
| Step 7.1 | `[x]` | contracts regenerated |
| Step 7.2 | `[x]` | `services/api/AGENTS.md`, `docs/DECISIONS.md` |
| Step 8.1 | `[x]` | `node scripts/check.mjs` exit 0, slice staged |
| Step 8.2 | `[x]` | seven negative controls, all failing as intended, restored |
| Step 8.3 | `[x]` | lint and format fixed inline (line lengths, an S105/S106 name, an unused ignore) |
| Step 8.4 | `[x]` | nothing beyond minor left open; no XX000 concurrent run seen |
| Step 4.5 (added) | `[x]` | the completion rebuilds the XP and badges its cleared verifier changes (see below) |

## Additional or Deviating Changes

- **The completion rebuilds projections, and `ct_erasure` gained `game_facts` SELECT and SELECT, INSERT, DELETE on `xp_entries` and `badge_awards`.**
  - Reason: the plan's Open Decision 6 (null `verifier_id` so stored equals replayed) was not enough: the stored `verification_given` XP and verifier badges of the erased user stayed while the replay no longer derived them, and the plan's own success criterion (f) failed on the database. The completion now calls the projector's `rebuild_pact` and `rebuild_user` for the affected pacts and their users under the live hook's lock order, and `erase_user` returns `ErasureResult(sink_keys, pacts)` instead of a list of keys. These are the rights the projection hook already has as `ct_api` and `ct_jobs`. DECISIONS item 10.
  - Trace: Step 4.3 (f); added as Step 4.5.
- **One `SqlErasureStore` serves both phases** instead of a separate `SqlErasureRequestStore`; the login decides what succeeds (`ct_api` for the request methods, `ct_erasure` for the completion), and `UnitOfWork.erasure` is one port.
  - Reason: `run_command`'s handler view exposes one property per store; two stores would have needed two properties for one table. Trace: Steps 3.2, 4.3.
- **Grants differ from the plan's list in detail.** `ct_erasure` also reads `pact_weeks (id, pact_id)` and `planned_sessions (pact_week_id)` (to find the pact's dispute texts), reads `forfeit_entries (id, pact_id)` and updates its `forfeit_text` (the copied forfeit text is the same free text), and reads `data_exports` table-wide (RETURNING `sink_key`). `ct_api` needed no DELETE on `refresh_tokens` (the request revokes through the existing `revoked_at` UPDATE). `ct_jobs` reads only the columns its filters use and needed no `created_at` on the outbox (the age is `COALESCE(sent_at, given_up_at)`). Trace: Step 2.1.
- **Two characterisation tests changed because 0010 changes the asserted behaviour on purpose**: `test_grants.py::test_role_without_insert_cannot_write` no longer lists `ct_erasure` (it now writes `user_erased`; it joins the insert-returning-seq case), and `test_outbox_migration.py::test_ct_jobs_updates_only_the_delivery_columns` no longer asserts `ct_jobs` cannot delete; that refusal is now asserted at revision 0008 in a new test. Trace: Step 2.1.
- **The completion also deletes the outbox rows of the user's pact partners whose text names the user**, and clears every dispute text in the user's pacts (both directions) and the copied forfeit text of the user's pacts' forfeit entries. Reason: each holds the erased user's name or words; listed in the plan's Risks, built as the mitigation. Trace: Step 4.3.
- **The export replaces partner ids with `"partner"` and writes `created_by_me` and `owed_by_me` instead of the other member's id**; devices omit the push token; `sign_in` lists providers only. Reason: the plan's builder success criterion "no other user's id in the output". Trace: Step 5.1.
- **Retention skips the export step when no sink is configured** (files could not be deleted); it marks an export `expired` only after deleting its file. Trace: Step 5.3.
- **Builder tests for `build_erasure_tick` and `build_retention_tick` live in `tests/test_tick.py`**, beside the existing planning and check-in builder tests, not in `tests/test_composition.py`. Trace: Step 6.2.
- **`NoBlobsYet` lives in a new `cotraining/adapters/blobs.py`** (the plan named the class, not its file). Trace: Step 6.2.
- **`HEAD_REVISION` is a constant in `tests/db/support.py`** as planned; ruff reformatted the touched import blocks.
- **The legal-hold seam: on this base no `legal_hold` column or `legal_holds` table exists** (the sibling slice wp9-report-block-admin builds it in migration 0009). So erasure and retention read the hold through the `LegalHold` port, production wires `NoLegalHoldYet` (`cotraining/adapters/legal_hold.py`, docstring headed "THE LEGAL-HOLD SEAM"), every hold test uses `StubLegalHold`, and `tests/test_legal_hold_seam.py` fails once any migration mentions `legal_hold` while the seam is wired. **Integration note for whoever lands second:** re-point 0010's (or 0009's) `down_revision`, set `HEAD_REVISION`, wire the real `LegalHold` adapter in `composition.legal_hold()`, and classify the sibling's `reports`, `blocks` and `legal_holds` columns in `PERSONAL_DATA_MAP` (with their handling in `adapters/db/erasure.py`): `tests/db/test_erasure_coverage.py` fails until then, by design.

## Blockers

None. Items for David, none of which blocked the build: the hosted erasure login (Key Vault secret, `main.bicep`, `verify.mjs`) is an infra change this slice does not make, so the completion step is off hosted (DECISIONS item 7; no real user exists before the gate, D6); the PROPOSED retention periods (item 2) and the hold semantics (item 4, counsel confirms) await his read.

## Release Summary

61 code, test, contract and doc files staged (31 added, 30 modified, none removed), plus the three tracking files (research, plan, this log); nothing committed. Migration 0010 is expand only and reversible (downgrade tested; it refuses once an account is erased, recovery path in DECISIONS item 9) and must never be auto-applied to production; it adds grants only to existing tables and two new tables, a function and two nullable columns, so the running 0008 code is unaffected by it. Operators: the erasure step runs only where the tick has `COTRAINING_DATABASE_URL_ERASURE` (the `ct_erasure` login, a secret); the export routes answer 503 until `COTRAINING_EXPORT_DIR` (or, after WP4, the blob sink) is configured; retention runs wherever the tick has its database. No `apps/`, `infra/` or `scripts/spikes/` change; no Azure, blob, push, realtime, gh, eas or deploy call; synthetic data only.
