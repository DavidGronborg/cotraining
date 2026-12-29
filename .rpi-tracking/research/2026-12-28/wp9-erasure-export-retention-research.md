<!-- markdownlint-disable-file -->
<!-- skill: rpi-research 1.1.0 | e8878b30dd5a | workflow: wf-wave run wf-wave-wp9-report-block-admin | agent: research:wp9-erasure-export-retention -->
# Research: wp9-erasure-export-retention (erasure path, data export, retention in the tick)

**Commit:** 313dd99c18b6b73f0094da1f49a206d6bdc1ec14
**Branch:** run/wp9-erasure-export-retention
**Repo:** wp9-erasure-export-retention (worktree of C:/dev/cotraining)
**Date:** 2026-12-28

CoTraining BUILD wave W10, pulled forward from W18 by cotraining-D9. The slice builds the account-deletion path (AC-9.2: `DELETE /me`, events anonymised through the `ct_erasure` role), the data export (AC-9.2: `POST /me/export`) and retention steps in the tick (AC-9.3) for the data that exists before the WP4 gate. Media, blobs, the media job, push and realtime are WP4 I/O locked by D6: they are reached only through ports with a test adapter. Platform record read: SPEC.md 3.11, design/ARCHITECTURE.md sections 5 and 7, TECH-SPEC.md ADR-05, RETENTION.md, THREAT-MODEL.md T9, DPIA.md M17/M18, build/WAVE-PLAN.md, decisions/2026-12-28-1.md (D9). Path citations `services/api/...` are in the worktree at the commit above; `platform:` paths are `C:/dev/AgentFabrikken/AgentFabrikken/delivery/cotraining/`.

## Scope and Success Criteria

- Scope in: migration 0010 (expand only, reversible); a `cotraining.app.erasure` module (`PERSONAL_KEYS`, request step, completion step); `DELETE /v1/me`; an export builder behind an `ExportSink` port with an in-process adapter and a local-file adapter, plus `POST /v1/me/export` and the read routes; retention steps in the tick for the tables that exist; a legal-hold port with a stub and a named seam; grants, settings keys, OpenAPI and contract regeneration, docs (services/api/AGENTS.md, docs/DECISIONS.md), tests with the negative controls the task names.
- Scope out: any blob, Azure, Pillow or media-job call (D6); a media_assets table (none exists, WP4); mobile UI (apps/ untouched); Bicep and `hosting-secrets.ps1` wiring of an erasure login (named follow-up); the `legal_hold` column itself (slice wp9-report-block-admin); inactive-account deletion (needs a last-sign-in column and mail); chat, reports and timeline tables (do not exist on this base).
- Assumptions (nobody can be asked; each is also an Open Decision where David could differ):
  - A1. Erasure is anonymise-in-place: the `users` row stays as a pseudonym with no personal column, because `auth_identities`, `pact_members`, `planned_sessions`, `pacts`, `forfeit_entries`, `game_facts` and others hold foreign keys to it. Only `domain_events.actor_id` is replaced by a per-erasure tombstone (design ARCHITECTURE.md section 7).
  - A2. The partner keeps shared history, with the erased member shown without a name (Q-P7 is open in `platform:DATA-MAP.md:75`; this is the least destructive default).
  - A3. The retention periods that RETENTION.md marks PROPOSED are built as `Settings` keys with the proposed default and a "(proposal)" comment, the repo convention (`settings.py:139`, `:147`), and listed for David.
  - A4. No new category of personal data is introduced (AC-X12 stop list): the export packages data the system already holds.
- Success criteria for this research:
  - The planner can write the migration, ports, adapters, routes and tests without re-investigating the grants, the trigger, the event payload shape or the tick wiring.
  - The selected approach is supported by cited evidence, and each conflict with the design is named.

### Start Gates

- Already shipped: NO - `node scripts/already-shipped.mjs --slug wp9-erasure-export-retention --term user_erased --term ct_erasure --term erasure_requests --term PERSONAL_KEYS --repo C:/dev/af-wt/wp9-erasure-export-retention` exited 0 with hits. Dispositions: every pickaxe and file hit is RELATED, not the same change: they are W0 to W7 commits and tracking files that mention `ct_erasure` or `user_erased` as the role (migration 0001, `grants.py`, `roles.py`) or as design text; a grep of `services/api/cotraining` for `user_erased` and `app.erasure` finds no implementation. `erasure_requests` has no hit. The sibling worktrees `wp9-report-block-admin`, `wp10-runbook-release-config` and `wp4-spike-s2-minors` hold no `erasure_requests`, `data_exports` or `app/erasure` under `services/`; `wp9-report-block-admin` has no migration 0009 and no `legal_hold` text yet (its `alembic/versions` stops at 0008).
- Task kind: new - STAGE-INPUT `taskKind` is `new`; nothing implements erasure, export or retention, only the role and the trigger exist.
- Premise: N/A - new work, no behaviour to confirm. The facts the design relies on were still checked and are cited under Evidence (trigger, grants, payload keys, tick wiring).

## Research Questions

1. What do the trigger and the grants already allow `ct_erasure`, and what must migration 0010 add?
2. Which event payload keys carry a user id, and does replay survive their clearing?
3. Which tables hold personal data on this base, and how is each handled on deletion (and what does the partner keep)?
4. How does the erasure step get a `ct_erasure` connection, and where does it run?
5. How is the export built, stored and read without the media job or blobs?
6. Which retention rules can be enforced before the gate, with which role and which grants?
7. How does legal hold reach erasure and retention when the column does not exist yet?
8. What else the slice must touch (settings, scan guard, grants matrix, OpenAPI, tests, docs)?

## Selected Approach

**Two-phase erasure with the `ct_erasure` role, a port-based export, and a tick retention job; legal hold read through a port that fails loud once the column lands.**

1. **Request phase (API, `ct_api`, `DELETE /v1/me`).** One command through `run_command` writes the event `user_erasure_requested`, inserts an `erasure_requests` row, sets `users.erasure_requested_at`, revokes every refresh family, deletes the devices, and leaves each non-terminal pact through the existing `PactService.leave` rule (`app/pact/commands.py:337-359`, the leaver loses access, the partner's pact ends). It calls a `BlobEraser` port ("blobs at once", AC-9.2); before the gate the adapter is a recording fake because no blob exists. Answer 202 with the request id. Sign-in and refresh refuse a user with `erasure_requested_at` set.
2. **Completion phase (tick, `ct_erasure` login).** An `ErasureTick` step takes each open request (oldest first, `FOR UPDATE SKIP LOCKED`), asks the `LegalHold` port, and if nothing is held, in one transaction: tombstones `actor_id` and clears `PERSONAL_KEYS` (and any payload value equal to the user id) on the user's events and on events of the user's pacts; clears free text (`planned_sessions.label`, `tags`, `dispute_reason`; the user's own pending-invite rows; `pacts.forfeit_text` where the user created the pact); deletes `auth_identities`, `refresh_tokens`, `devices`, the user's `notification_outbox` rows and `magic_links` for the user's address; nulls `users.email` and `display_name`; stamps `erased_at`; inserts the `user_erased` event (actor = tombstone) and sets `erasure_requests.completed_at`. A held user leaves the request `held`, logged by count only, and is retried each beat. The step is off without `COTRAINING_DATABASE_URL_ERASURE`, as the drain is off without a sender (`jobs/tick.py:34`).
3. **Export (API, `ct_api`).** `POST /v1/me/export` builds a zip (one JSON file per table group plus a README) from read-only store calls, writes it through an `ExportSink` port (in-process adapter for tests, local-file adapter selected by `COTRAINING_EXPORT_DIR`, the blob adapter is the named WP4 follow-up), records a `data_exports` row and answers 202 with the export id; `GET /v1/me/exports/{id}` gives the status and `GET /v1/me/exports/{id}/file` the bytes behind the bearer token while `expires_at` has not passed. Without a configured sink the route answers 503 like an unconfigured service. The user's events reach the builder through a `SECURITY DEFINER` function scoped to one actor (see Open Decision 3), so `ct_api` keeps its insert-only grant on `domain_events`.
4. **Retention (tick, `ct_jobs`).** A `RetentionTick` deletes: refresh tokens past `family_expires_at`, magic links past expiry plus a grace, invites past expiry plus 30 days, outbox rows older than 30 days (sent or given up), and, through an `AssetRetention` port with an in-memory adapter only, expires media assets at day 91 skipping held ones (day 90 stays, viewing never deletes, AC-9.3). The same function drives `data_exports` expiry (file removed through the sink, row kept as `expired`).
5. **Legal hold.** `LegalHold` is a Protocol read by both the erasure step and the retention steps. Production wiring is an explicit `NoLegalHoldYet` adapter, and a test fails as soon as any `alembic/versions/*.py` mentions `legal_hold` while that adapter is still the one wired, so the merge of `wp9-report-block-admin` forces the real adapter instead of silently ignoring holds. Tests use a stub that holds a user or an asset.

**Rationale:** The trigger already limits `ct_erasure` to `actor_id` changes and to removing or nulling payload keys (`alembic/versions/0001_domain_events.py:68-93`), and the grants already give it `UPDATE (actor_id, payload)` and `SELECT (actor_id, pact_id, payload, seq)` (`0001:51-55`, `grants.py:101-108`), so the event half needs no trigger change. Every other table has foreign keys to `users` (`0002:53,66,92`; `0003:42,50,64,80,83`), so a delete of the user row is impossible without rewriting history in the partner's pact; anonymise-in-place keeps the pact tables and the game projections valid. Splitting request from completion matches ADR-05 ("the deletion command uses that role in its own transaction", `platform:design/TECH-SPEC.md:91`), keeps the `ct_erasure` credential out of the API process, and gives the 30-day window a retry mechanism. A port for blobs and for the export follows D6 and the existing pattern of the `PushSender` (`app/ports.py:457`, `jobs/tick.py:12-14`).

**Pattern reference:** migration shape and frozen literals `services/api/alembic/versions/0008_game_projections.py:1-62`; grants matrix `services/api/cotraining/adapters/db/grants.py:55-100` and the test that compares it (`tests/db/test_grants.py:1-8`); tick step with off-switch `services/api/cotraining/jobs/tick.py:29-90`; `build_*_tick` composition `services/api/cotraining/composition.py:140-172`; one command one event `services/api/cotraining/app/events.py:1-17`.

**Implementation impact (preview, not a plan):**

- `services/api/alembic/versions/0010_erasure_export_retention.py` (new): `users.erasure_requested_at`, `users.erased_at`; tables `erasure_requests`, `data_exports`; the grants below; the `SECURITY DEFINER` events function; downgrade drops them.
- `services/api/cotraining/adapters/db/grants.py`: matrix entries for the new tables and new column and DELETE grants; `tests/db/test_grants.py` follows it.
- `services/api/cotraining/app/erasure/` (new): `PERSONAL_KEYS`, request service, `ErasureTick`, tombstone, ports (`BlobEraser`, `LegalHold`); `app/export/` (new): builder, `ExportSink`; `app/retention/` (new): `RetentionTick`, `AssetRetention`.
- `services/api/cotraining/adapters/db/`: erasure store (ct_erasure engine), export reader, retention store; `adapters/export_files.py` (local-file sink); `config.py`: `COTRAINING_DATABASE_URL_ERASURE`, `COTRAINING_EXPORT_DIR`.
- `services/api/cotraining/http/me.py`: `DELETE /v1/me`, `POST /v1/me/export`, `GET /v1/me/exports/{id}` and `/file`; `http/deps.py`; `composition.py`: `Container` fields and `build_erasure_tick`, `build_retention_tick`; `jobs/tick.py`: two more steps and log lines; `settings.py`: the new keys (every number the scan guard would otherwise refuse).
- `packages/contracts` regenerated (`openapi.json`, client); `services/api/AGENTS.md`, `docs/DECISIONS.md`, `docs/legal/` (RETENTION cross-reference only if the repo copy lists periods).
- Not touched: `apps/`, `scripts/spikes/`, `infra/` (named follow-up).

## Evidence

### Codebase

- `services/api/alembic/versions/0001_domain_events.py:68-93` - the trigger refuses UPDATE, DELETE and TRUNCATE for every role but `ct_erasure`, which may change only `actor_id` and payload, and a payload may only lose keys or set them to JSON null. So key-clearing is the only payload edit; a value cannot be replaced by a tombstone string.
- `0001:51-55` and `services/api/cotraining/adapters/db/grants.py:101-108` - `ct_erasure` holds `SELECT (seq, pact_id, actor_id, payload)` and `UPDATE (actor_id, payload)` on `domain_events` and nothing else; `ct_api` and `ct_jobs` hold `INSERT` on five columns and `SELECT (seq)` only (`grants.py:55-62`).
- `0001:51-57` - `ct_erasure` has no INSERT on `domain_events`, so it cannot write `user_erased` itself today; 0010 must grant INSERT on the five content columns (the same grant as `_EVENT_WRITER`, `grants.py:55-62`).
- `0002_identity.py:39-103,110-136` - `users`, `auth_identities`, `refresh_tokens`, `magic_links` (email, no user id), `devices`; `ct_erasure` and `ct_jobs` hold nothing here ("ct_jobs and ct_erasure get nothing here (WP7, WP9)", `0002:108-109`). Foreign keys to `users (id)`: `0002:53,66,92`, `0003:42,50,64,80,83`, `0004:46`, `0005` (`requested_by`, `responded_by` near `0005:100`).
- `services/api/cotraining/adapters/db/grants.py:109-111,139` - `ct_api` has UPDATE on `users (email, display_name, timezone, locale)`; DELETE only on `devices` and `planned_sessions`; `notification_outbox` has no DELETE for anyone (`grants.py:215-250`); `ct_jobs` has no access to `refresh_tokens`, `magic_links` or `invites`. Retention therefore needs new DELETE grants for `ct_jobs` on four tables.
- Event payload keys that carry a user id, from the constructors: `user_id` (`app/identity/commands.py:76-78`, `app/pact/commands.py:76-81`, `app/planning/commands.py:72-80`), `owner_id` (`app/checkin/commands.py:145-157`), `by` (read by the mapper, `app/stats/mapper.py:97`), `missed_owner_id` and `claimed_at` (rescue, `app/checkin/commands.py:530-531`). Other keys are ids of non-personal rows (`session_id`, `week_id`, `invite_id`, `device_id`, `link_id`, `family_id`, `new_pact_id`) or enums and instants (`reason` is an enum value, `app/checkin/commands.py:397`). No payload carries a name, email or free text, so the design's "ids not text" holds today (`platform:design/ARCHITECTURE.md:297`). Because a new command can add a key later, the planner should also clear any payload value equal to the user's id (a value scan in the step) and add a test that fails on a leftover.
- `services/api/cotraining/app/stats/mapper.py:97-105` - the game-fact mapper reads `by` from the payload but tolerates its absence (`verifier_id=... else None`); everything else comes from `planned_sessions` rows, which stay. So replay after clearing keys gives the same `owner_id` and a null verifier; `game_facts` holds `owner_id` and `verifier_id` of the pseudonymous user (`0008_game_projections.py:60-75`). AC-6.6 replay equality must be re-proved after erasure in a test (the verifier column is the one difference to decide: leave the stored fact, replay gives null, so the replay test compares after clearing the stored `verifier_id` too, or the step nulls it; see Open Decision 6).
- `services/api/cotraining/app/pact/commands.py:337-359,379-381` - `leave` updates the pact state and the member's `left_at` and writes one event; the leaver loses access and a left partner ends the pact (`PactHandlerCode.PARTNER_LEFT`, `commands.py:408`). The request phase can call it per pact instead of inventing a second ending path.
- `services/api/cotraining/jobs/tick.py:29-56,73-110,137-167` - the tick is a beat loop of optional steps (`planner`, `checkin`, `drainer`), each logged by counts and exception class, off when its dependency is not configured (`DRAIN_OFF`, `PLANNING_OFF`); `run_tick` falls back to the idle heartbeat when none is present. New steps follow that shape.
- `services/api/cotraining/composition.py:140-172` - `build_planning_tick` and `build_checkin_tick` return `None` without `database_configured()` and otherwise build an engine from `COTRAINING_DATABASE_URL`; `adapters/db/config.py:11-20` holds only that one variable, so an erasure URL variable is new.
- `infra/main.bicep:475,489,691` and `infra/verify.mjs:60-65,276-287,402` - the hosted tick carries `COTRAINING_DATABASE_URL` by secretRef `kvDbUrlJobs` and `verify.mjs` pins that wiring. An erasure login in the hosted tick is an infra and secret change (David runs `scripts/hosting-secrets.ps1`); not part of this slice (named follow-up). Compose passes no database URL to the tick, so locally the step is off unless a test or a developer sets the variable.
- `services/api/cotraining/domain/media_asset.py:1-30` and a grep of `cotraining` and `alembic` for `media_assets` and `legal_hold` - the media state machine exists as a pure module; no table, store or column exists. The only media-retention code that can be built now is the pure day-91 rule (every asset, ready or failed, expires `media_retention_days` after capture, `media_asset.py:7-9`) and a port. `settings.py:65` has `media_retention_days = 90`.
- `services/api/cotraining/jobs/media.py:1-18` - the media job is an idle heartbeat; the export zip of the design (`platform:design/ARCHITECTURE.md:299`) cannot run there before WP4.
- `services/api/cotraining/http/me.py:20-31,100-125` - `/v1/me` router: bearer `current_user` dependency, 401 and 503 declared on every route; new routes join it. OpenAPI is generated and checked by `tests/test_openapi.py` and `npm run check -w @cotraining/contracts`, so new routes need a regeneration.
- `services/api/tools/scan_allowlist.py:1-25` and `services/api/cotraining/settings.py:139-166` - the literal scan allows only 0, 1 and -1 outside `settings`; each retention number, TTL and grace is a `Settings` key with a decision-numbered comment, and `tests/test_settings.py:120-149` pins the exact key set, so that test changes with the keys.
- `services/api/tests/db/test_trigger.py:1-45` and `tests/db/support.py:45-66` - the DB tests connect as each `ct_*` login (`engine_for(database, user)`) against a throwaway `ct_test_<hex>` database, so a real `ct_erasure` negative control (a second user's event untouched, a column outside `PERSONAL_KEYS` refused) can run in `tests/db`. `tests/db/test_*_migration.py` assert the head revision; each is edited from 0008 to 0010 (grep: ten files hold `0008`).
- `services/api/alembic/versions/0005_planning.py:27` - "`ct_erasure` gets nothing yet": the previous slices deferred the role's table rights to this slice by design.

### External

- None. No external library or service is needed: zip is the standard library (`zipfile`), the local-file sink is `pathlib`. (verified 2026-12-28: no new dependency is required in `services/api/pyproject.toml`)

### Conventions Observed

- Frozen-literal migrations that never import `cotraining` and a matching grants declaration compared by a test - `0008_game_projections.py:55-62`, `grants.py:1-20`, `tests/db/test_grants.py:1-8`.
- One command, one event, in the command's own transaction; a handler returns its event - `app/events.py:1-17`.
- Optional job steps, off without their dependency, logged by counts only - `jobs/tick.py:29-56`.
- Numbers as `Settings` keys with decision-numbered "(proposal)" comments - `settings.py:139-166`.
- Fakes in `tests/fakes.py` and per-area `*_support.py` for service tests; DB tests under `tests/db` skip when compose Postgres is unreachable and fail under `COTRAINING_REQUIRE_DB=1` - `tests/db/conftest.py:1-12,38-50`.
- Synthetic names only (`user-synthetic-a`, `pact-demo-1`) - CLAUDE.md Rules, `tests/db/test_trigger.py:23`.

## Alternatives Evaluated

### Alternative A: Single synchronous `DELETE /me` that does everything as `ct_erasure` in the API

- Summary: the API holds a `ct_erasure` engine and does every step before answering.
- Pros: one request, no retry state; "at once".
- Cons: puts the one privileged credential into the internet-facing process; a failure leaves a half-deleted account with no record to retry; no place for a legal-hold deferral or the 30-day window.
- Rejected because: ADR-05 says the deletion command runs "in its own transaction" under the role (`platform:design/TECH-SPEC.md:91`) and the architecture lists `ct_erasure` as "the deletion step only" (`platform:design/ARCHITECTURE.md:283`); the tick already is the place for retried work (`jobs/tick.py:29-56`).

### Alternative B: Delete the `users` row and rewrite foreign keys to a tombstone user

- Summary: erase the row and repoint every referencing table to a per-erasure tombstone user.
- Pros: nothing refers to the original id afterwards.
- Cons: needs UPDATE on a dozen tables' key columns, rewrites `game_facts`, `xp_entries` and `badge_awards` keys, and changes the partner's pact history; every later table needs the same rewrite.
- Rejected because: the FK graph (`0002:53,66,92`, `0003:42,50,64,80,83`, `0004:46`, `0005`) makes it a large grant and test surface for no privacy gain once the row holds no personal column; the design anonymises events only ("`actor_id` becomes a per-user tombstone id", `platform:design/ARCHITECTURE.md:297`).

### Alternative C: Give `ct_api` `SELECT` on the event columns for the export

- Summary: the export builder reads `domain_events` as `ct_api`.
- Pros: no function; simplest SQL.
- Cons: widens the API role beyond "INSERT only on domain_events" (`platform:design/ARCHITECTURE.md:281`) to read every user's events.
- Rejected because: a one-actor `SECURITY DEFINER` function gives the export the user's events and nothing else, and keeps the declared role matrix. Kept as the fallback if David prefers the simpler grant (Open Decision 3).

### Alternative D: Export zip built in the tick or a new job

- Summary: a job builds the zip from a queue of export requests.
- Pros: the API stays light.
- Cons: a fifth entrypoint is not allowed (four entrypoints, `platform:design/ARCHITECTURE.md:94`); the tick has no storage and the design places the zip in the media job, which is WP4 I/O.
- Rejected because: synchronous building in the API is small before the gate (rows only, no snaps), and the sink port lets WP4 move the build into the media job without changing the routes.

### Alternative E: Skip the legal-hold seam and build it after `wp9-report-block-admin` lands

- Summary: wait for the column.
- Pros: no seam to maintain.
- Cons: the task requires erasure and retention to respect holds now; waiting sequences two parallel slices.
- Rejected because: the port plus the fail-loud test costs little and cannot be bypassed silently.

## Open Decisions for the User

1. **Erasure model and the partner's copy (Q-P7).** Options: (a) anonymise in place, partner keeps shared history without the name (recommended, default built); (b) delete the partner's view of shared sessions too. (b) changes the product and needs counsel; recommend (a) now and record it as an assumption in DECISIONS.
2. **Retention periods that are PROPOSED, not decided.** Built as settings keys with the proposed defaults: outbox 30 days, invites 30 days after expiry, magic links 1 day after expiry, refresh tokens at `family_expires_at`, export file 24 hours (new, not in RETENTION.md), erasure completion within 30 days (SPEC). Recommend accepting them; chat and report periods (Q-P6) are untouched because those tables do not exist.
3. **How the export reads the user's events.** Options: (a) one-actor `SECURITY DEFINER` function granted to `ct_api` (recommended, built); (b) `SELECT` columns on `domain_events` for `ct_api`; (c) leave events out of export v1. AC-9.2 says "the user's data", and a user's access right covers the log, so (c) is not recommended.
4. **Hold semantics on erasure.** Recommend: a hold on any of the user's data defers the whole completion phase (request phase still revokes access and leaves pacts), per GDPR Article 17(3)(e) legal claims; counsel confirms. The alternative (erase everything except held assets) leaves an identifiable account attached to held evidence.
5. **Fail-loud test on the hold seam.** Recommend a test that fails once any migration mentions `legal_hold` while `NoLegalHoldYet` is wired. Cost: the integrator of the later of the two slices must wire the real adapter at rebase. Alternative: a note in the changes log only (a hold could then be ignored silently).
6. **`game_facts.verifier_id` after erasure.** The stored fact keeps the pseudonymous id; replay yields null because `by` is cleared. Recommend the erasure step nulls `game_facts.verifier_id` for the user (needs UPDATE on that column for `ct_erasure`) so stored and replayed rows agree (AC-6.6); the alternative is a replay test that tolerates the difference.
7. **Erasure login wiring.** The hosted tick needs `COTRAINING_DATABASE_URL_ERASURE` (a Key Vault secret and a `main.bicep` and `verify.mjs` change): a separate infra slice for David. Until then the step is off hosted, and no real user exists (D6), so nothing is owed yet.

## Potential Next Research

- Blob adapters for `ExportSink` and `BlobEraser`, and moving the zip build into the media job (5-minute link) - Reason: WP4 I/O, locked by D6 until C1-C4 and S-1 to S-3. Reference: `platform:design/ARCHITECTURE.md:299`.
- Real `LegalHold` and `AssetRetention` adapters, the `media_assets` table and the day-91 SQL - Reason: depend on the `legal_hold` column (`wp9-report-block-admin`) and WP4. Reference: `platform:RETENTION.md` rows for snaps and reported snaps.
- Inactive-account warning and deletion (12 and 13 months) - Reason: needs a last-sign-in column and mail. Reference: `platform:RETENTION.md` row "Inactive accounts".
- Analytics provider delete-API call on deletion - Reason: no provider chosen. Reference: `platform:RETENTION.md` row "Product analytics".
- Mobile settings screens for export and delete - Reason: a later slice by the task. Reference: SPEC AC-9.2.
- Hosted wiring of the erasure login and the retention grants (Bicep, `verify.mjs`, `hosting-secrets.ps1`) - Reason: infra and secrets are David's. Reference: `infra/AGENTS.md` Boundaries.
