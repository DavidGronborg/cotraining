<!-- markdownlint-disable-file -->
<!-- skill: rpi-plan 1.1.0 | 9902e1db174e | workflow: wf-wave run wf-wave-wp9-report-block-admin | agent: plan:wp9-erasure-export-retention -->
# Implementation Plan: wp9-erasure-export-retention (erasure path, data export, retention in the tick)

**Research:** `.rpi-tracking/research/2026-12-28/wp9-erasure-export-retention-research.md`
**Date:** 2026-12-28
**Task kind:** new - nothing implements erasure, export or retention at 313dd99; only the `ct_erasure` role and the events trigger exist (research §Start Gates)
Recurrence verdict: DOWN - the class "personal data outliving an account deletion because a later slice added a table or a payload key" goes down through a catalog-driven erasure-coverage test that enumerates every foreign key to `users (id)` and every text column from `information_schema` and fails on any table or column missing from the declared `PERSONAL_DATA_MAP`, plus a value scan that fails on any payload value equal to an erased user's id

Start gates (research §Start Gates): Already shipped NO, Task kind new, Premise N/A. None blocks. This plan runs unattended (wf-wave); every Open Decision below carries the recommendation the implementer builds, and each is also an assumption listed in the result. All paths below are relative to the worktree `C:/dev/af-wt/wp9-erasure-export-retention` unless prefixed `platform:` (= `C:/dev/AgentFabrikken/AgentFabrikken/delivery/cotraining/`, read only).

## Overview

Build account deletion as a two-phase `ct_erasure` path (`DELETE /v1/me` request, tick completion that anonymises events and projections), a data export behind an `ExportSink` port with `POST /v1/me/export` and read routes, and retention steps in the tick for the tables that exist before the WP4 gate, all respecting legal hold through a `LegalHold` port, in migration 0010.

## Objectives

### User Requirements

- "the ct_erasure path (account deletion per AC-9.2/9.3 with the event store and projections handled as the design says)" — Source: STAGE-INPUT task; research §Selected Approach 1-2
- "the data export ... build the export behind a port (an in-process or local-file adapter for tests, the blob/media adapter named as a follow-up) and an API to request and read it; no Azure call, no Pillow pipeline" — Source: STAGE-INPUT task; research §Selected Approach 3
- "retention in the tick job, for the data that exists before the WP4 gate" — Source: STAGE-INPUT task; research §Selected Approach 4
- "legal_hold ... must stop erasure and retention for held data: read it through an interface and, if the column does not exist on your base, leave a clearly named seam and a test with the hold stubbed, and say so in the changes log" — Source: STAGE-INPUT task; research §Selected Approach 5
- "Your migration is 0010 (0009 belongs to wp9-report-block-admin); expand-contract, reversible, never auto-applied to production" — Source: STAGE-INPUT task
- "No mobile UI in this slice"; "Do not edit apps/ or scripts/spikes/"; D6 bounds (no camera, media, push or realtime I/O, no Azure/gh/eas/deploy call, synthetic data only) — Source: STAGE-INPUT task
- "node scripts/check.mjs exits 0 with the slice staged; negative controls in the changes log (erasure leaving a row of the erased user fails a test; retention deleting held data fails)" — Source: STAGE-INPUT task Verification

### Derived Objectives

- `ct_erasure` gains exactly the table rights the completion step needs, and nothing more; `grants.py` declares the same matrix — Derived from: research §Evidence (`0001:51-57`, `grants.py:101-111`, `0005:27`)
- Sign-in and refresh refuse a user whose erasure is requested — Derived from: research §Selected Approach 1
- Replay equality (AC-6.6) still holds after an erasure — Derived from: research §Evidence `stats/mapper.py:97-105`, Open Decision 6
- Every retention number is a `Settings` key with a decision-numbered "(proposal)" comment, so the literal scan passes — Derived from: research §Conventions Observed (`settings.py:139-166`, `tools/scan_allowlist.py`)
- The tests' head-revision assertion lives in one constant, so the next migration edits one line instead of ten files — Derived from: research §Evidence (`tests/db/test_*_migration.py` hold `"0008"`)
- A test fails loudly once a migration introduces legal hold while the no-hold adapter is still wired — Derived from: research §Open Decisions 5; the sibling slice's research names a `legal_holds` table (platform worktree `wp9-report-block-admin` research line 52), so the seam test matches `legal_hold` as a substring

## Root Cause and Fix

N/A - new work, no defect.

## Context

### Files this plan touches

Add:

- `services/api/alembic/versions/0010_erasure_export_retention.py` — add: revision 0010 (expand only, reversible)
- `services/api/cotraining/app/erasure/__init__.py` — add: package marker
- `services/api/cotraining/app/erasure/model.py` — add: `PERSONAL_KEYS`, `PERSONAL_DATA_MAP`, `ErasureRequestRecord`, `ErasureOutcome`, errors
- `services/api/cotraining/app/erasure/commands.py` — add: `ErasureService.request_erasure` (request phase)
- `services/api/cotraining/app/erasure/tick.py` — add: `ErasureTick.complete_due` (completion phase)
- `services/api/cotraining/app/export/__init__.py` — add: package marker
- `services/api/cotraining/app/export/builder.py` — add: zip builder (stdlib `zipfile`, deterministic order and timestamps)
- `services/api/cotraining/app/export/service.py` — add: `ExportService.request_export`, `get_export`, `read_export_file`
- `services/api/cotraining/app/retention/__init__.py` — add: package marker
- `services/api/cotraining/app/retention/tick.py` — add: `RetentionTick` (five steps) and the pure `asset_expired` rule wrapper
- `services/api/cotraining/adapters/db/erasure.py` — add: `SqlErasureStore` (runs as `ct_erasure`), `SqlErasureRequestStore` (as `ct_api`)
- `services/api/cotraining/adapters/db/export.py` — add: `SqlExportReader`, `SqlExportStore`
- `services/api/cotraining/adapters/db/retention.py` — add: `SqlRetentionStore` (as `ct_jobs`)
- `services/api/cotraining/adapters/export_files.py` — add: `LocalFileExportSink`
- `services/api/cotraining/adapters/legal_hold.py` — add: `NoLegalHoldYet` (the named seam)
- `services/api/tests/app/erasure_support.py` — add: service-test helpers
- `services/api/tests/app/test_erasure_commands.py` — add
- `services/api/tests/app/test_erasure_tick.py` — add
- `services/api/tests/app/test_export_service.py` — add
- `services/api/tests/app/test_export_builder.py` — add
- `services/api/tests/app/test_retention_tick.py` — add
- `services/api/tests/test_export_files.py` — add: local-file sink (tmp_path)
- `services/api/tests/test_legal_hold_seam.py` — add: fail-loud seam test
- `services/api/tests/http/test_erasure_routes.py` — add
- `services/api/tests/http/test_export_routes.py` — add
- `services/api/tests/db/test_erasure_migration.py` — add: upgrade, downgrade, grants of 0010
- `services/api/tests/db/test_erasure_store.py` — add: real `ct_erasure` completion, coverage and negative controls
- `services/api/tests/db/test_erasure_coverage.py` — add: catalog-driven `PERSONAL_DATA_MAP` coverage
- `services/api/tests/db/test_export_store.py` — add
- `services/api/tests/db/test_retention_store.py` — add

Modify:

- `services/api/cotraining/app/ports.py` — `UserRecord` gains `erasure_requested_at`; new Protocols `LegalHold`, `BlobEraser`, `ExportSink`, `AssetRetention`, `ErasureStore`, `ErasureRequestStore`, `ExportReader`, `ExportStore`, `RetentionStore`; `UnitOfWork` gains `erasure` and `exports` properties
- `services/api/cotraining/app/identity/commands.py` — sign-in paths and `refresh` refuse a user with `erasure_requested_at` set
- `services/api/cotraining/adapters/db/identity.py` — read `erasure_requested_at` into `UserRecord`
- `services/api/cotraining/adapters/db/uow.py` — `erasure` and `exports` properties
- `services/api/cotraining/adapters/db/grants.py` — the 0010 matrix
- `services/api/cotraining/adapters/db/config.py` — `COTRAINING_DATABASE_URL_ERASURE`, `COTRAINING_EXPORT_DIR` readers
- `services/api/cotraining/settings.py` — seven new keys (W10 block)
- `services/api/cotraining/composition.py` — `Container` fields `erasure`, `exports`; `build_erasure_tick`, `build_retention_tick`; `legal_hold()` wiring
- `services/api/cotraining/jobs/tick.py` — `erasure` and `retention` steps, `ERASURE_OFF`, `RETENTION_OFF`
- `services/api/cotraining/http/me.py` — `DELETE /v1/me`, `POST /v1/me/export`, `GET /v1/me/exports/{export_id}`, `GET /v1/me/exports/{export_id}/file`
- `services/api/cotraining/http/deps.py` — only if a new dependency accessor is needed for the export service (mirror the existing `ContainerDep`)
- `services/api/tests/fakes.py` — fake stores, `InMemoryExportSink`, `RecordingBlobEraser`, `StubLegalHold`, `FakeAssetRetention`
- `services/api/tests/db/support.py` — `HEAD_REVISION = "0010"`
- `services/api/tests/db/test_checkin_migration.py`, `test_identity_migration.py`, `test_migration.py`, `test_migration_admin.py`, `test_outbox_migration.py`, `test_pact_migration.py`, `test_planning_migration.py`, `test_rescue_migration.py`, `test_stats_migration.py` — `"0008"` head asserts become `HEAD_REVISION`; `test_migration_admin.py` gains the 0010 ownership case
- `services/api/tests/db/test_grants.py` — expectations follow the matrix
- `services/api/tests/db/test_stats_events.py` — only its head assert (it holds `"0008"`), if it asserts the head
- `services/api/tests/test_settings.py` — `EXPECTED` gains seven keys, count 88 → 95
- `services/api/tests/test_tick.py` — the two new steps and their off-lines
- `services/api/tests/test_composition.py` — the two new builders return `None` without their variables
- `packages/contracts/openapi.json`, `packages/contracts/src/schema.d.ts` — regenerated, never hand-edited
- `services/api/AGENTS.md` — erasure, export, retention and the legal-hold seam
- `docs/DECISIONS.md` — a "W10 decisions (slice wp9-erasure-export-retention, 2026-12-28)" section above `## David's decisions`

Read-only reference:

- `services/api/alembic/versions/0001_domain_events.py:51-93`, `0002_identity.py`, `0003_pacts.py`, `0004_notification_outbox.py`, `0005_planning.py`, `0008_game_projections.py:1-62`
- `services/api/cotraining/app/pact/commands.py:337-381`, `app/stats/mapper.py:97-105`, `app/stats/replay.py`, `domain/media_asset.py`, `jobs/media.py`, `app/events.py`
- `services/api/tests/db/support.py:45-66`, `tests/db/test_trigger.py`, `tests/db/conftest.py`
- `platform:SPEC.md` (AC-9.2, AC-9.3), `platform:design/ARCHITECTURE.md` §5, §7, `platform:design/TECH-SPEC.md:91`, `platform:RETENTION.md`, `platform:THREAT-MODEL.md` T9

### Standards to follow

- `CLAUDE.md` (repo) Rules: no secrets, synthetic data only (`user-synthetic-a`, `pact-demo-1`), D6 bounds, AC-X12 stop list — every step
- `AGENTS.md`, `services/api/AGENTS.md`, `infra/AGENTS.md` — read before editing `services/api/`; `infra/` is not edited
- Frozen-literal migrations, never importing `cotraining` (`tests/test_alembic_revisions.py`, W2 decision 8) — Phase 2
- One command, one event (`app/events.py:1-17`) — request phase, export request, completion step
- Tick steps optional and off without their dependency, logged by counts and exception class only (`jobs/tick.py:29-56`) — Phase 6
- Numbers only as `Settings` keys (`tools/scan.py`, `settings.py:139-166`) — every TTL, batch and grace
- OpenAPI regenerated with `npm run generate -w @cotraining/contracts`, never by hand (AC-X6)

### External dependencies

- None new. `zipfile`, `io`, `pathlib` from the Python 3.12 standard library; SQLAlchemy async and asyncpg already in `services/api/pyproject.toml` (research §External, verified 2026-12-28).
- Local compose Postgres on 127.0.0.1:4711 for `tests/db` (shared with sibling slices; see Risks).

## Adjacent Code

- `services/api/cotraining/app/pact/commands.py:337-359` (`PactService.leave`) — writes pact state, `left_at` and one event; the request phase reuses it per non-terminal pact instead of a second ending path. Not changed.
- `services/api/cotraining/app/stats/mapper.py:97-105` — reads payload `by`, tolerates its absence; after erasure it yields a null verifier. Not changed; the completion step nulls `game_facts.verifier_id` for the user so stored and replayed rows agree (Open Decision 6).
- `services/api/cotraining/app/outbox.py` and `adapters/db/outbox.py` — the drain reads `notification_outbox`; retention deletes only rows already sent or given up, so a due row is never removed under the drain. Not changed.
- `services/api/cotraining/app/identity/commands.py:121-238,349-381` — sign-in and refresh; changed to refuse an erasure-requested user (Phase 3).
- `services/api/cotraining/domain/media_asset.py:7-9` — the pure day-91 expiry rule; the retention step calls it through `AssetRetention` and does not change it.
- `services/api/cotraining/jobs/media.py` — idle heartbeat; the export does not run there before WP4 (D6). Not changed.
- `infra/main.bicep:475,489,691`, `infra/verify.mjs:60-65` — the hosted tick has only `COTRAINING_DATABASE_URL`; no erasure login is wired hosted. Not changed (named follow-up).

## Simplest Version Considered

The smallest change meeting the requirements: one migration granting `ct_erasure` its rights, a single `DELETE /v1/me` that calls one `ct_erasure` function synchronously, an export route that returns the zip bytes inline, and one retention SQL statement per table in the tick. This plan adds to it: (1) the request/completion split, because ADR-05 runs deletion "in its own transaction" under the role and keeps the privileged credential out of the internet-facing API (research Alternative A); (2) the `ExportSink` port and a `data_exports` row, because the task requires the blob adapter as a later swap and the export file must expire under retention; (3) the `LegalHold` port and the fail-loud seam test, because the column/table lands in a parallel slice and a silent ignore would delete held evidence; (4) the catalog-driven coverage test, because it is the mechanism that keeps the next table from escaping erasure (Recurrence verdict).

## Implementation Checklist

### [ ] Phase 1: Baseline and test head constant

<!-- parallelizable: false -->

- [ ] Step 1.1: Install and record the baseline: `uv sync --project services/api`, `npm ci`, then `node scripts/check.mjs` at 313dd99 with nothing changed; record the result (pass, or each pre-existing failure) in the changes log
  - Why: characterisation before any behaviour changes (platform CLAUDE.md non-negotiable 2; repo CLAUDE.md Commands)
  - Success: the baseline result is written in the changes log before Step 1.2
  - Validation: `node scripts/check.mjs`
- [ ] Step 1.2: Add `HEAD_REVISION = "0008"` to `services/api/tests/db/support.py` and replace every head assert `"0008"` (and `[("0008",)]`) in `tests/db/test_checkin_migration.py`, `test_identity_migration.py`, `test_migration.py`, `test_migration_admin.py` (asserts at lines 117 and 144 only; leave the `0008_game_projections.py` parametrize id), `test_outbox_migration.py`, `test_pact_migration.py`, `test_planning_migration.py`, `test_rescue_migration.py`, `test_stats_migration.py`, and `test_stats_events.py` if it asserts the head, with `HEAD_REVISION`; rename `test_head_is_0008_and_...` in `test_rescue_migration.py` to `test_head_and_...`
  - Why: research §Evidence (ten files hold `0008`); derived objective "one constant"
  - Success: `grep -rn '"0008"' services/api/tests/db` shows only non-head uses; the db suite still passes at 0008
  - Validation: `uv run --directory services/api pytest tests/db -q`

### [ ] Phase 2: Migration 0010 and the grant matrix

<!-- parallelizable: false -->

- [ ] Step 2.1: Write `services/api/alembic/versions/0010_erasure_export_retention.py` (revision `0010`, down_revision `0008`, see Open Decision 8), frozen literals only, docstring in the shape of `0008_game_projections.py:1-40`. Upgrade, expand only:
  - `users` ADD `erasure_requested_at timestamptz NULL`, `erased_at timestamptz NULL`
  - `erasure_requests (id uuid PK, user_id uuid NOT NULL REFERENCES users (id), requested_at timestamptz NOT NULL, due_at timestamptz NOT NULL, status text NOT NULL CHECK (status IN ('open','held','done')), completed_at timestamptz NULL)` with a unique partial index on `user_id` WHERE `status <> 'done'`; it stores no tombstone id
  - `data_exports (id uuid PK, user_id uuid NOT NULL REFERENCES users (id), status text NOT NULL CHECK (status IN ('ready','expired')), created_at timestamptz NOT NULL, expires_at timestamptz NOT NULL, size_bytes integer NOT NULL, sink_key text NOT NULL)`
  - function `ct_export_events(p_actor uuid)` RETURNS TABLE (seq bigint, pact_id uuid, type text, payload jsonb, occurred_at timestamptz), `LANGUAGE sql STABLE SECURITY DEFINER SET search_path = public`, owned by `ct_owner`, body `SELECT ... FROM domain_events WHERE actor_id = p_actor ORDER BY seq`; `REVOKE ALL ON FUNCTION ... FROM PUBLIC`; `GRANT EXECUTE ... TO ct_api` (Open Decision 3)
  - grants: `ct_erasure` — INSERT (actor_id, occurred_at, pact_id, payload, type) on `domain_events`; SELECT (id, email, display_name, erasure_requested_at, erased_at) and UPDATE (email, display_name, erased_at) on `users`; SELECT, DELETE on `auth_identities`, `refresh_tokens`, `devices`, `magic_links`, `data_exports`; SELECT (user_id, pact_id) on `pact_members`; SELECT (id, created_by) and UPDATE (forfeit_text) on `pacts`; SELECT (id, issued_by, accepted_by) and DELETE on `invites`; SELECT (id, user_id) and UPDATE (label, tags) on `planned_sessions`; the dispute-reason column of 0006 (SELECT id, UPDATE that column; read 0006 for its table and name); SELECT (id, user_id, payload) and DELETE on `notification_outbox`; SELECT (seq, verifier_id) and UPDATE (verifier_id) on `game_facts`; SELECT, UPDATE (status, completed_at) on `erasure_requests`
  - `ct_api` — SELECT (erasure_requested_at) and UPDATE (erasure_requested_at) on `users`; SELECT, INSERT on `erasure_requests`; SELECT, INSERT on `data_exports`; DELETE on `refresh_tokens` if not held (check `grants.py`; revoke-all on erasure request needs it, else use the existing revoke path)
  - `ct_jobs` — DELETE and SELECT of the expiry columns on `refresh_tokens` (family_expires_at), `magic_links` (expires_at), `invites` (expires_at, accepted_by), `notification_outbox` (sent_at or its given-up marker and created_at; read 0004 for the names); SELECT, UPDATE (status) on `data_exports`
  - `ct_readonly` — SELECT on `erasure_requests` and `data_exports`, and on the two new `users` columns
  - ownership: the non-superuser-admin CREATE grant/revoke on `public` exactly as 0008 does
  - Downgrade: revoke every grant above, drop the function, drop `data_exports` and `erasure_requests`, drop the two `users` columns; refuse (RAISE) while any `users.erased_at` is set or any `erasure_requests` row is not `done`, with the recovery path written in DECISIONS (an erased user cannot be un-erased; drop is safe once no request is open)
  - Why: research §Selected Approach, §Evidence (`0001:51-57`, `0002:108-109`, `grants.py:101-111,139,215-250`, `0005:27`); user requirement "migration 0010, expand-contract, reversible"
  - Success: `alembic upgrade head` then `downgrade 0008` then `upgrade head` succeeds on a throwaway database; the revision imports nothing from `cotraining`
  - Validation: `uv run --directory services/api pytest tests/test_alembic_revisions.py tests/db/test_erasure_migration.py -q`
- [ ] Step 2.2: Set `HEAD_REVISION = "0010"` in `tests/db/support.py`; add the 0010 file to the ownership parametrize in `tests/db/test_migration_admin.py` (mirroring `0008-without-schema-create`)
  - Why: Step 1.2; research §Evidence
  - Success: every migration test asserts head 0010 and passes
  - Validation: `uv run --directory services/api pytest tests/db -q -k migration`
- [ ] Step 2.3: Declare the same matrix in `services/api/cotraining/adapters/db/grants.py` and update `services/api/tests/db/test_grants.py` expectations
  - Why: research §Conventions Observed (`grants.py:1-20`, `test_grants.py:1-8`)
  - Success: `test_grant_matrix_matches_database` passes; removing one 0010 grant from `grants.py` makes it fail (record as a negative control)
  - Validation: `uv run --directory services/api pytest tests/db/test_grants.py -q`
- [ ] Step 2.4: Add `services/api/tests/db/test_erasure_migration.py`: head 0010; columns and tables exist; `ct_api` calling `ct_export_events` gets only the given actor's rows; `ct_api` still cannot `SELECT payload FROM domain_events`; downgrade restores 0008's schema; downgrade refuses with an erased user
  - Why: user requirement "reversible"; Open Decision 3
  - Success: all cases pass
  - Validation: `uv run --directory services/api pytest tests/db/test_erasure_migration.py -q`

### [ ] Phase 3: Ports, model, settings and the request phase

<!-- parallelizable: false -->

- [ ] Step 3.1: Add seven keys to `services/api/cotraining/settings.py` in a `# --- Erasure, export, retention (W10, wp9-erasure-export-retention): see docs/DECISIONS.md W10 (wp9-erasure); proposals ---` block: `erasure_completion_days: int = 30` (SPEC AC-9.2), `erasure_batch: int = 10`, `export_ttl_hours: int = 24`, `retention_outbox_days: int = 30`, `retention_invite_grace_days: int = 30`, `retention_magic_link_grace_hours: int = 24`, `retention_batch: int = 500`, each with a "W10 decision N ... (proposal)" comment; update `tests/test_settings.py` `EXPECTED` and the count comment and assert (88 → 95)
  - Why: research §Open Decisions 2, §Conventions Observed
  - Success: `tests/test_settings.py` passes; `python -m tools.scan` passes
  - Validation: `uv run --directory services/api pytest tests/test_settings.py -q && uv run --directory services/api python -m tools.scan`
- [ ] Step 3.2: In `services/api/cotraining/app/ports.py` add `erasure_requested_at: datetime | None` to `UserRecord` and the Protocols: `LegalHold` (`async user_held(user_id) -> bool`, `async held_subjects(kind: str, ids: Sequence[UUID]) -> frozenset[UUID]`), `BlobEraser` (`async erase_user_blobs(user_id) -> int`), `ExportSink` (`async put(key, data: bytes) -> None`, `async get(key) -> bytes | None`, `async delete(key) -> None`), `AssetRetention` (`async expire_due(now, held: LegalHold) -> int`), `ErasureRequestStore`, `ErasureStore`, `ExportReader`, `ExportStore`, `RetentionStore` (method lists as used in Phases 3-5); `UnitOfWork` gains `erasure` and `exports` properties
  - Why: research §Selected Approach 1-5; pattern `PushSender` (`app/ports.py:457`)
  - Success: `mypy` strict passes on the module
  - Validation: `uv run --directory services/api mypy`
- [ ] Step 3.3: Add `services/api/cotraining/app/erasure/model.py`: `PERSONAL_KEYS = frozenset({"user_id", "owner_id", "by", "missed_owner_id", "claimed_at"})` — check `claimed_at` at `app/checkin/commands.py:530-531`: include it only if its value is a user id, else drop it and say so in the changes log; `PERSONAL_DATA_MAP: Mapping[str, Mapping[str, Handling]]` naming, per table and per user-referencing or free-text column, one of `DELETE_ROW`, `CLEAR`, `KEEP_PSEUDONYM`, `KEEP_NOT_PERSONAL` (users.email CLEAR, users.display_name CLEAR, auth_identities DELETE_ROW, refresh_tokens DELETE_ROW, devices DELETE_ROW, magic_links DELETE_ROW by email, notification_outbox DELETE_ROW for the user, pact_members KEEP_PSEUDONYM, pacts.created_by KEEP_PSEUDONYM, pacts.forfeit_text CLEAR when created_by is the user, pacts.pause_requested_by KEEP_PSEUDONYM, invites DELETE_ROW when issued_by is the user and not accepted, planned_sessions.label/tags CLEAR, the dispute reason CLEAR, week_plans/reschedule_requests/forfeit_entries/xp_entries/badge_awards user columns KEEP_PSEUDONYM, game_facts.verifier_id CLEAR, data_exports DELETE_ROW, erasure_requests KEEP_NOT_PERSONAL); `ErasureRequestRecord`; `AlreadyRequested`
  - Why: research §Evidence (payload keys, FK list), A1, A2; Recurrence verdict mechanism
  - Success: module imports; mypy passes
  - Validation: `uv run --directory services/api mypy`
- [ ] Step 3.4: Add `services/api/cotraining/app/erasure/commands.py` `ErasureService.request_erasure(user_id) -> UUID` via `run_command`: one event `user_erasure_requested` (payload `{"user_id": ...}`), insert the `erasure_requests` row (`due_at = now + erasure_completion_days`), set `users.erasure_requested_at`, revoke every refresh family, delete the user's devices, call `PactService.leave` for each non-terminal pact (separate commands after the request commits, each its own event, so one command writes one event), then `BlobEraser.erase_user_blobs`; a second request answers the open request's id (idempotent)
  - Why: research §Selected Approach 1; `app/events.py:1-17`; `pact/commands.py:337-359`
  - Success: `tests/app/test_erasure_commands.py` (with `tests/app/erasure_support.py` and fakes in `tests/fakes.py`) shows: one request event, a request row, no refresh token or device left, every pact left with the partner's pact ended, the blob eraser called once, a repeat returns the same id
  - Validation: `uv run --directory services/api pytest tests/app/test_erasure_commands.py -q`
- [ ] Step 3.5: In `services/api/cotraining/app/identity/commands.py` refuse sign-in (`_sign_in_or_up` for an existing user) and `refresh` when `erasure_requested_at` is set, with the existing not-authenticated outcome; read the column in `services/api/cotraining/adapters/db/identity.py`
  - Why: research §Selected Approach 1
  - Success: a test in `tests/app/test_erasure_commands.py` shows a refused refresh and a refused dev sign-in after a request; existing identity tests still pass
  - Validation: `uv run --directory services/api pytest tests/app -q`

### [ ] Phase 4: Completion phase, legal-hold seam and the `ct_erasure` store

<!-- parallelizable: false -->

- [ ] Step 4.1: Add `services/api/cotraining/adapters/legal_hold.py` `NoLegalHoldYet` (holds nothing; docstring names the seam: "replace with the adapter over `legal_holds` from wp9-report-block-admin migration 0009") and `services/api/tests/test_legal_hold_seam.py`: fails when any `alembic/versions/*.py` contains `legal_hold` while `composition.legal_hold()` returns a `NoLegalHoldYet`; passes on this base
  - Why: user requirement "a clearly named seam"; research §Open Decisions 5
  - Success: the test passes; adding a file under a tmp copy that mentions `legal_hold` makes it fail (record as a negative control by parametrising the versions directory)
  - Validation: `uv run --directory services/api pytest tests/test_legal_hold_seam.py -q`
- [ ] Step 4.2: Add `services/api/cotraining/app/erasure/tick.py` `ErasureTick.complete_due() -> ErasureCounts(done, held)`: take up to `erasure_batch` open or held requests oldest first; for each, ask `LegalHold.user_held`; held → set status `held`, count; else, in one `ct_erasure` transaction via `ErasureStore`: generate a fresh tombstone id (`IdSource`, never stored), tombstone and clear on events, clear and delete per `PERSONAL_DATA_MAP`, delete the user's exports through `ExportSink.delete`, stamp `erased_at`, append `user_erased` (actor = tombstone, payload without the user id), status `done`
  - Why: research §Selected Approach 2; Open Decisions 1, 4, 6
  - Success: `tests/app/test_erasure_tick.py` with `StubLegalHold`: a held user stays `held` and untouched; an unheld user is completed; counts logged; a second run is a no-op
  - Validation: `uv run --directory services/api pytest tests/app/test_erasure_tick.py -q`
- [ ] Step 4.3: Add `services/api/cotraining/adapters/db/erasure.py` `SqlErasureStore` (SQL per the step above: events `UPDATE domain_events SET actor_id = CASE WHEN actor_id = :uid THEN :tomb ELSE actor_id END, payload = payload - ARRAY(SELECT key FROM jsonb_each_text(payload) WHERE value = :uid_text) WHERE actor_id = :uid OR pact_id IN (SELECT pact_id FROM pact_members WHERE user_id = :uid)`; then the table steps; `FOR UPDATE SKIP LOCKED` on `erasure_requests`) and `SqlErasureRequestStore` (as `ct_api`); wire `erasure` in `adapters/db/uow.py`
  - Why: research §Evidence (`0001:68-93`: only key removal or null is allowed)
  - Success: `tests/db/test_erasure_store.py` runs the completion as the `ct_erasure` login (`engine_for(db, ERASURE)`) on synthetic `user-synthetic-a` and `user-synthetic-b` in `pact-demo-1` and asserts: (a) no row in any table holds A's email or display name, (b) no `domain_events.actor_id` equals A's id, (c) no payload value equals A's id, (d) B's events and rows are byte-identical except values equal to A's id, (e) `game_facts.verifier_id` for A is null, (f) replay of the pact gives the stored `game_facts` (AC-6.6), (g) B's pact history rows remain
  - Validation: `uv run --directory services/api pytest tests/db/test_erasure_store.py -q`
- [ ] Step 4.4: Add `services/api/tests/db/test_erasure_coverage.py`: from `information_schema`/`pg_constraint`, list every column with a foreign key to `users (id)` and every `text`, `text[]` and `jsonb` column of every public table; fail when one is missing from `PERSONAL_DATA_MAP` (with an explicit `KEEP_NOT_PERSONAL` for non-personal text such as status enums)
  - Why: Recurrence verdict mechanism
  - Success: passes at 0010; record the negative control: removing one entry from `PERSONAL_DATA_MAP` fails it
  - Validation: `uv run --directory services/api pytest tests/db/test_erasure_coverage.py -q`

### [ ] Phase 5: Export and retention

<!-- parallelizable: false -->

- [ ] Step 5.1: Add `services/api/cotraining/app/export/builder.py` `build_export(data: ExportData) -> bytes`: a zip with `README.txt` and one JSON file per group (`profile.json`, `sign_in.json` providers only, `devices.json`, `pacts.json`, `planning.json`, `checkins.json`, `game.json`, `events.json`), fixed member order and a fixed `ZipInfo.date_time` derived from the export's `created_at` (no wall clock), sorted keys
  - Why: research §Selected Approach 3; A4 (no new category of data)
  - Success: `tests/app/test_export_builder.py`: same input → same bytes; every group present; no other user's id in the output for a two-user fixture
  - Validation: `uv run --directory services/api pytest tests/app/test_export_builder.py -q`
- [ ] Step 5.2: Add `services/api/cotraining/app/export/service.py` `ExportService` (`request_export(user_id) -> ExportRecord` via `run_command`, one event `data_export_requested`, builds, `ExportSink.put(key)`, inserts the `data_exports` row with `expires_at = now + export_ttl_hours`; `get_export(user_id, export_id)`; `read_export_file(user_id, export_id) -> bytes`, `NotFound` for another user's id or an expired export); `SqlExportReader` and `SqlExportStore` in `services/api/cotraining/adapters/db/export.py` (events through `ct_export_events`); `InMemoryExportSink` in `tests/fakes.py`; `LocalFileExportSink` in `services/api/cotraining/adapters/export_files.py` (root from `COTRAINING_EXPORT_DIR`, key is the export id only, path traversal refused)
  - Why: research §Selected Approach 3; user requirement "in-process or local-file adapter"
  - Success: `tests/app/test_export_service.py`, `tests/test_export_files.py` (tmp_path; a key with `..` is refused), `tests/db/test_export_store.py` (as `ct_api`) pass
  - Validation: `uv run --directory services/api pytest tests/app/test_export_service.py tests/test_export_files.py tests/db/test_export_store.py -q`
- [ ] Step 5.3: Add `services/api/cotraining/app/retention/tick.py` `RetentionTick.run_once() -> RetentionCounts` with five steps, each bounded by `retention_batch`: refresh tokens past `family_expires_at`; magic links past `expires_at + retention_magic_link_grace_hours`; unaccepted invites past `expires_at + retention_invite_grace_days`; outbox rows sent or given up older than `retention_outbox_days`; exports past `expires_at` (`ExportSink.delete`, row `expired`). Each step skips rows whose owning user `LegalHold.user_held` (and exports via `held_subjects("data_export", ids)`); then `AssetRetention.expire_due(now, legal_hold)` (only `FakeAssetRetention` in tests; production wiring `None`, logged off). `SqlRetentionStore` in `services/api/cotraining/adapters/db/retention.py` as `ct_jobs`
  - Why: research §Selected Approach 4; AC-9.3; user requirement "retention deleting held data fails"
  - Success: `tests/app/test_retention_tick.py` (held user's rows survive; day 90 asset stays, day 91 goes, held asset stays) and `tests/db/test_retention_store.py` (as `ct_jobs`: due rows gone, not-due and unsent rows stay) pass
  - Validation: `uv run --directory services/api pytest tests/app/test_retention_tick.py tests/db/test_retention_store.py -q`

### [ ] Phase 6: HTTP, composition and the tick wiring

<!-- parallelizable: false -->

- [ ] Step 6.1: In `services/api/cotraining/http/me.py` add `DELETE /v1/me` (202, body `{"erasure_request_id": ...}`), `POST /v1/me/export` (202, `{"export_id", "status", "expires_at"}`), `GET /v1/me/exports/{export_id}` (200 status, 404 for another user's id), `GET /v1/me/exports/{export_id}/file` (200 `application/zip` with `Content-Disposition: attachment`, 404 when expired or foreign); 503 when no sink is configured; touch `services/api/cotraining/http/deps.py` only if an accessor is needed
  - Why: research §Selected Approach 1, 3; `http/me.py:20-31`
  - Success: `tests/http/test_erasure_routes.py` and `tests/http/test_export_routes.py` pass, including 401 without a token, a refused refresh after `DELETE /v1/me`, and 404 for user B reading A's export
  - Validation: `uv run --directory services/api pytest tests/http -q`
- [ ] Step 6.2: In `services/api/cotraining/adapters/db/config.py` add `ERASURE_DATABASE_URL_ENV = "COTRAINING_DATABASE_URL_ERASURE"`, `EXPORT_DIR_ENV = "COTRAINING_EXPORT_DIR"` and their readers; in `services/api/cotraining/composition.py` add `Container.erasure` and `Container.exports` (export service `None`-sink → routes answer 503), `legal_hold()` returning `NoLegalHoldYet()`, `build_erasure_tick(settings)` (`None` without the erasure URL; engine from that URL; `RecordingBlobEraser` never in production: production `BlobEraser` is `NoBlobsYet` that erases nothing and says so), `build_retention_tick(settings)` (`None` without `COTRAINING_DATABASE_URL`; sink from `COTRAINING_EXPORT_DIR` or `None`)
  - Why: research §Evidence (`composition.py:140-172`, `config.py:11-20`); D6
  - Success: `tests/test_composition.py` shows both builders return `None` without their variables and read nothing else
  - Validation: `uv run --directory services/api pytest tests/test_composition.py -q`
- [ ] Step 6.3: In `services/api/cotraining/jobs/tick.py` add `ERASURE_OFF = "tick: erasure step off: no erasure database login configured"`, `RETENTION_OFF = "tick: retention steps off: no database configured"`, `_erase` and `_retain` helpers logging counts and exception class only, `beat_loop`/`run_tick` keyword arguments `erasure` and `retention` (order: plan, check-in, retention, erasure, drain), `main()` passing the builders; update the docstring with a W10 paragraph; extend `tests/test_tick.py`
  - Why: research §Evidence (`jobs/tick.py:29-167`)
  - Success: `tests/test_tick.py` passes, including a failing step logged by class name while the beat goes on, and the idle heartbeat when all steps are `None`
  - Validation: `uv run --directory services/api pytest tests/test_tick.py -q`

### [ ] Phase 7: Contract and docs

<!-- parallelizable: false -->

- [ ] Step 7.1: Regenerate `packages/contracts/openapi.json` and `packages/contracts/src/schema.d.ts` with `npm run generate -w @cotraining/contracts`
  - Why: research §Evidence (`tests/test_openapi.py`; AC-X6)
  - Success: `npm run check -w @cotraining/contracts` and `tests/test_openapi.py` pass
  - Validation: `npm run check -w @cotraining/contracts && uv run --directory services/api pytest tests/test_openapi.py tests/test_openapi_auth.py -q`
- [ ] Step 7.2: Update `services/api/AGENTS.md` (erasure two-phase flow, `ct_erasure` rights, `PERSONAL_DATA_MAP` and its coverage test as the rule for every new table, export port and adapters, retention steps, the legal-hold seam and its fail-loud test) and add `docs/DECISIONS.md` "## W10 decisions (slice wp9-erasure-export-retention, 2026-12-28)" before `## David's decisions`, one numbered item per Open Decision below as built, the settings proposals, the downgrade recovery path, and the named follow-ups (blob adapters, media-job zip, real `LegalHold`/`AssetRetention`, hosted erasure login, inactive accounts, analytics delete)
  - Why: platform CLAUDE.md non-negotiable 7 (docs ship with the code); research §Potential Next Research
  - Success: both files carry the sections; the settings comments cite "W10 decision N" items that exist
  - Validation: `(manual verification)` read both sections; `grep -n "W10 decisions" docs/DECISIONS.md`

### [ ] Phase 8: Validation

<!-- parallelizable: false -->

- [ ] Step 8.1: Run project-wide validation with the slice staged (`git -C <worktree> add -A` is allowed for staging only; never commit)
  - Commands: `uv run --directory services/api ruff check`, `uv run --directory services/api ruff format --check`, `uv run --directory services/api mypy`, `COTRAINING_REQUIRE_DB=1 uv run --directory services/api pytest`, `uv run --directory services/api python -m tools.scan`, `node scripts/secret-scan.mjs`, `npm run check -w @cotraining/contracts`, then `node scripts/check.mjs`
  - Success: `node scripts/check.mjs` exits 0
- [ ] Step 8.2: Run the negative controls and record each in the changes log with the failing output, then restore with `git checkout -- <file>` (never a /tmp copy): (1) skip the `devices` delete in `SqlErasureStore` → `test_erasure_store.py` fails on a row of the erased user; (2) skip the payload value clear → the payload value scan fails; (3) make `StubLegalHold` ignored in `RetentionTick` → the held-user retention test fails; (4) make `ErasureTick` ignore the hold → the held-erasure test fails; (5) remove one `PERSONAL_DATA_MAP` entry → `test_erasure_coverage.py` fails; (6) remove one 0010 grant from `grants.py` → `test_grants.py` fails; (7) point the seam test at a versions directory containing `legal_hold` → it fails
  - Success: each control fails as stated, and passes again after restore; `git -C <worktree> diff --stat` after restore equals the pre-control state
- [ ] Step 8.3: Fix minor issues inline (lint, formatting, obvious type errors)
- [ ] Step 8.4: For anything beyond minor: stop, document in the changes log, hand back to Review. If `tests/db` fails with `setting the password of role ct_owner failed (SQLSTATE XX000)`, wait a few minutes, rerun, and record it as a concurrent run

## Success Criteria

### Automated (scriptable — Implement runs the command)

- The repository check passes with the slice staged — Command: `node scripts/check.mjs` — Traces to: user requirement Verification
- Erasure leaves no personal data of the erased user and keeps the partner's — Command: `COTRAINING_REQUIRE_DB=1 uv run --directory services/api pytest tests/db/test_erasure_store.py -q` — Traces to: AC-9.2; research §Selected Approach 2
- Every user-referencing or free-text column is classified — Command: `COTRAINING_REQUIRE_DB=1 uv run --directory services/api pytest tests/db/test_erasure_coverage.py -q` — Traces to: Recurrence verdict
- Held data survives erasure and retention — Command: `uv run --directory services/api pytest tests/app/test_erasure_tick.py tests/app/test_retention_tick.py -q` — Traces to: user requirement legal_hold
- The seam fails loud once legal hold lands — Command: `uv run --directory services/api pytest tests/test_legal_hold_seam.py -q` — Traces to: user requirement "clearly named seam"
- Migration 0010 upgrades, downgrades and matches the grant matrix — Command: `COTRAINING_REQUIRE_DB=1 uv run --directory services/api pytest tests/db/test_erasure_migration.py tests/db/test_grants.py -q` — Traces to: user requirement migration 0010
- Export request and read routes behave, including another user's 404 — Command: `uv run --directory services/api pytest tests/http/test_export_routes.py tests/http/test_erasure_routes.py -q` — Traces to: AC-9.2
- The contract is regenerated — Command: `npm run check -w @cotraining/contracts` — Traces to: AC-X6

### Manual (requires human verification — Review surfaces, Implement does not fake-pass)

- The negative controls of Step 8.2 are recorded in the changes log with their failing output — How to verify: read the changes log section and spot-run one control — Traces to: user requirement Verification
- No file under `apps/`, `scripts/spikes/` or `infra/` changed — How to verify: `git -C C:/dev/af-wt/wp9-erasure-export-retention diff --stat main -- apps scripts/spikes infra` is empty — Traces to: user requirement bounds
- The DECISIONS section names every assumption and follow-up — How to verify: read `docs/DECISIONS.md` W10 section — Traces to: research §Open Decisions

## Testing

Characterisation first: Step 1.1 records the full check at 313dd99 before any change, and Step 1.2 moves the head asserts to one constant while the suite still passes at 0008, so a later red is the slice's. Unit and service tests use fakes in `tests/fakes.py` (`StubLegalHold`, `InMemoryExportSink`, `RecordingBlobEraser`, `FakeAssetRetention`) with synthetic users `user-synthetic-a`/`user-synthetic-b` and `pact-demo-1`. DB tests under `tests/db` connect as the real `ct_erasure`, `ct_api` and `ct_jobs` logins on a throwaway `ct_test_<hex>` database, so grants and the events trigger are exercised for real; run them with `COTRAINING_REQUIRE_DB=1` so a skipped DB suite cannot read as green. The negative controls are listed in Step 8.2 and are recorded with output in the changes log.

Why it was not caught: N/A - new work, not a defect.

## Falsifiable Verification

- After completion no table holds the erased user's email, display name or free text, and no event's `actor_id` or payload value equals their id. Fails when: `test_erasure_store.py` reports a row (for example a `devices` row or a payload `user_id`) of `user-synthetic-a` after `complete_due`
- The partner's shared history stays and replay still equals the stored projections. Fails when: `test_erasure_store.py` finds a missing `pact_members` row of `user-synthetic-b` or `replay(pact) != stored game_facts`
- A legal hold stops both erasure and retention. Fails when: `test_erasure_tick.py` sees a held user's request `done`, or `test_retention_tick.py` sees a held user's row or a held asset deleted
- Every table that references a user is covered by the erasure map. Fails when: `test_erasure_coverage.py` passes with an entry removed from `PERSONAL_DATA_MAP`
- The no-hold adapter cannot silently outlive the legal-hold migration. Fails when: `test_legal_hold_seam.py` passes against a versions directory containing `legal_hold` while `NoLegalHoldYet` is wired
- `ct_api` reads only the requesting user's events. Fails when: `test_erasure_migration.py` gets a row of another actor from `ct_export_events`, or a `SELECT payload FROM domain_events` as `ct_api` succeeds
- Retention deletes only due rows. Fails when: `test_retention_store.py` finds an unsent outbox row, an unexpired magic link, or a day-90 asset deleted
- Migration 0010 is reversible. Fails when: `downgrade 0008` raises on a database with no erased user, or leaves `erasure_requests`, `data_exports`, the function or the two `users` columns behind

## Bug Class and Guard

N/A - new work, not a bug fix; the mechanical guard this plan adds (the erasure coverage test) is recorded under the Recurrence verdict.

## Risks

- Two migration heads at integration: 0009 (sibling) and 0010 both revise 0008 — Mitigation: Open Decision 8; DECISIONS names the one-line re-point and the `HEAD_REVISION` constant, so the integrator edits two lines; the union review re-checks.
- The sibling's `reports`, `blocks`, `legal_holds` reference users and are not in `PERSONAL_DATA_MAP` — Mitigation: the coverage test fails at integration by design; the changes log tells the integrator to classify them (that is the guard working, not a regression).
- Concurrent slices share compose Postgres (`SQLSTATE XX000` on `ct_owner` password) — Mitigation: Step 8.4 wait-and-rerun, recorded in the changes log.
- `ct_export_events` lets a compromised API read any actor's events by passing another id — Mitigation: same reach as Alternative C but only through the function, which the route calls with the token's user id only; recorded in DECISIONS; Open Decision 3.
- A payload value nested in an array or object that equals the user id escapes the top-level clear — Mitigation: today no payload nests a user id (research §Evidence); the value-scan test checks nested values (`jsonb_path_exists(payload, '$.** ? (@ == $uid)')`) so a future nesting fails the test.
- Outbox rows of the partner carry the erased user's first name in `payload` — Mitigation: the completion step deletes unsent and sent outbox rows of the user's pact partners whose payload contains the erased display name as a value (`jsonb_path_exists` on the string), tested in `test_erasure_store.py`; retention removes the rest at 30 days.
- The erasure step is off hosted (no erasure login) — Mitigation: no real user exists before the gate (D6); the hosted wiring is a named infra follow-up for David (Open Decision 7).
- The literal scan refuses a number that collides with another key's default — Mitigation: every number in a new key is checked by `python -m tools.scan` in Step 3.1.

## Open Decisions (resolve before implementing)

Unattended run: each is built as recommended, logged as an assumption, and recorded in `docs/DECISIONS.md` for David.

- 1. Erasure model and the partner's copy (Q-P7) — Recommended: anonymise in place; the partner keeps shared history with the member shown nameless. Impact if deferred: none for the build; changing to (b) later is a new step on top.
- 2. PROPOSED retention periods (outbox 30 d, invites expiry + 30 d, magic links expiry + 24 h, refresh at family expiry, export file 24 h, completion within 30 d) — Recommended: accept as settings proposals. Impact if deferred: none; each is one settings key.
- 3. How the export reads events — Recommended: one-actor `SECURITY DEFINER` function `ct_export_events` granted to `ct_api`. Impact if deferred: none; Alternative C is a grant swap.
- 4. Hold semantics on erasure — Recommended: any hold on the user defers the whole completion phase (request phase still revokes access and leaves pacts), GDPR Art. 17(3)(e); counsel confirms. Impact if deferred: held users stay `held` and are retried each beat.
- 5. Fail-loud seam test — Recommended: build it. Impact if deferred: a hold could be ignored silently after the sibling lands.
- 6. `game_facts.verifier_id` after erasure — Recommended: the completion step nulls it (UPDATE grant in 0010) so stored equals replayed. Impact if deferred: the replay test would need a tolerance.
- 7. Hosted erasure login — Recommended: a separate infra slice for David (Key Vault secret, `main.bicep`, `verify.mjs`). Impact if deferred: the step stays off hosted; no real user exists (D6).
- 8. Migration chain with the parallel 0009 — Recommended: 0010 revises `0008` on this base (0009 does not exist here); whichever slice lands second re-points `down_revision` to `0009` and the integrator sets `HEAD_REVISION`; recorded in DECISIONS and the changes log. Impact if deferred: Alembic reports two heads at integration until the re-point.
- 9. Legal-hold adapter shape — Recommended: the `LegalHold` port is keyed by user and by `(subject_kind, subject_id)`, matching the sibling's planned `legal_holds` table by subject (sibling research line 52), so the real adapter is a query, not a port change. Impact if deferred: none before the sibling lands.

## Out of Scope

- Blob adapters for `ExportSink` and `BlobEraser`, and moving the zip build into the media job — Reason: WP4 I/O locked by D6; named follow-up.
- The `legal_holds` table/column and its real adapter — Reason: built by wp9-report-block-admin; this slice leaves the seam.
- A `media_assets` table and the day-91 SQL — Reason: WP4; only the port and the pure rule are exercised.
- Mobile settings screens for export and delete (`apps/`) — Reason: a later slice by the task.
- `infra/` Bicep, `verify.mjs`, `hosting-secrets.ps1` wiring of the erasure login — Reason: infra and secrets are David's; A10-like boundary for hosted settings.
- Inactive-account warning and deletion (12/13 months) — Reason: needs a last-sign-in column and mail.
- Chat, reports and timeline retention — Reason: those tables do not exist on this base.
- Analytics provider delete call — Reason: no provider chosen.
- Any Azure, gh, eas, deploy call or git remote operation, and any commit — Reason: D6 bounds and the main session owns commits.
