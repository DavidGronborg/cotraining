<!-- markdownlint-disable-file -->
<!-- skill: rpi-plan 1.1.0 | 9902e1db174e | workflow: wf-wave run wf-wave-dom-week-close-streak-verdict | agent: plan:wp1-identity-api -->
# Implementation Plan: wp1-identity-api (CoTraining W3, the identity API)

**Research:** `.rpi-tracking/research/2026-12-21/wp1-identity-api-research.md`
**Date:** 2026-12-21
**Task kind:** change - extends the existing FastAPI app, settings, event helper, grant matrix and contract pipeline (STAGE-INPUT `taskKind`, research Start Gates)
Recurrence verdict: DOWN - the class "an API route ships unauthenticated, or a command writes zero or several events" goes down because the OpenAPI route-enumeration test fails every unauthenticated non-allow-listed route and a per-command domain_events row-count test pins each command at exactly one event

Repo: the external repository `C:/dev/cotraining`, worktree `C:/dev/af-wt/wp1-identity-api`, branch `run/wp1-identity-api` at `4440ada` (research provenance). Every path below is relative to that worktree. Build, test and lint commands come from the worktree's `CLAUDE.md` and `services/api/AGENTS.md`, never from the platform.

Unattended run: nobody could be asked. Every open decision below is planned on its recommendation; the af-gate after this stage is where David overrides any of them. The research start gates are all non-blocking (already shipped NO, premise CONFIRMED).

## Overview

Add the identity API to `services/api`: Apple, Google and magic-link sign-in behind ports, JWT access tokens with rotating refresh-token families, `GET`/`PATCH /v1/me`, device registration, the 16+ confirmation as a sign-up event, a guarded off-by-default dev sign-in for D8, the AC-X8 route-enumeration test, revision `0002`, and the regenerated contract.

## Objectives

### User Requirements

- "Sign in with Apple and with Google: verify the provider ID token against the provider's keys behind a port, so tests use synthetic keys and tokens and no network; the same provider subject maps to the same user; an invalid token returns 401." — Source: STAGE-INPUT task; SPEC AC-1.1, AC-1.2
- "Magic link: single use, expires after a configured lifetime, reused or expired refused; sending goes through an EmailSender port whose only adapter in this slice logs that a link was issued without logging the link or token" — Source: STAGE-INPUT task; SPEC AC-1.3
- "access tokens live 15 minutes (from settings), refresh tokens rotate, a reused refresh token revokes the whole family, logout invalidates the refresh token; signing keys come from configuration (Key Vault in the hosted env), never a literal." — Source: STAGE-INPUT task; SPEC AC-1.4; TECH-SPEC:20
- "GET and PATCH /me: PATCH accepts only a valid IANA timezone and locale da or en; device token store and remove; a device records whether it supports simultaneous dual capture." — Source: STAGE-INPUT task; SPEC :306
- "Sign-up cannot finish without the 16+ confirmation, stored as an event." — Source: STAGE-INPUT task; SPEC AC-1.5
- "Every state change writes exactly one domain event via the landed helper (AC-X2), with a row-count test per command." — Source: STAGE-INPUT task
- "The bearer-token dependency for non-public routes, and a route-enumeration test from the OpenAPI schema that fails on any unauthenticated route other than the auth routes and GET /invites/{code} (AC-X8)." — Source: STAGE-INPUT task
- "A new alembic revision for the identity tables, expand-only and reversible." — Source: STAGE-INPUT task
- "Regenerate the contracts client in the same change (AC-X6)." — Source: STAGE-INPUT task
- "make it possible to sign in on a TestFlight build without a real mail provider only if that can be done safely ... if you add one, record the decision and its guard" — Source: STAGE-INPUT task, D8 (platform `decisions/2026-12-21-1.md`)
- "Bounds (D6): synthetic only, no secrets in any file, no cloud call, no git remote, no real email or provider network call in tests." — Source: STAGE-INPUT task
- "Verification: `node scripts/check.mjs --full` exits 0 with this slice's files staged (database tests run); the AC-X8 enumeration test fails when a new unauthenticated route is added (negative control, then restore); the refresh-reuse test revokes the family." — Source: STAGE-INPUT task
- "build it in parallel so we finish faster" — Source: the user request relayed by the workflow harness; honoured by marking the two disjoint adapter phases parallelizable (Phases 3 and 4)

### Derived Objectives

- Projection writes share the command's transaction through an `IdentityStore` port on the unit of work, so the handler view still refuses `append/commit/rollback` — Derived from: research §Design point 1, `docs/DECISIONS.md` W2 decision 11
- A refused refresh reuse commits its revocation before answering 401 — Derived from: research §Design point 2 (`run_command` rolls back on any exception, `app/events.py:104-106`)
- No new number outside `settings.py`; new defaults must not collide with literals already in `cotraining/` (the literal scan) — Derived from: research §Evidence `tools/scan.py:169-199`
- No secret-shaped literal anywhere, tests included (no PEM, no `eyJ` triplet, no secret-named assignment of 8+ chars) — Derived from: research §Design point 6, `scripts/secret-scan.mjs:26-50`
- The module-level `cotraining.http:app` imports and serves `/health` with no configuration, so the compose smoke in `--full` stays green — Derived from: research §Design point 10, `infra/compose.yaml:29-36`
- `tests/db/test_migration.py`'s head assertion (`"0001"`, line 109) and `tests/test_settings.py`'s key count (line 69) move with this slice — Derived from: planner reading of those tests

## Root Cause and Fix

N/A - change: a new feature on existing seams, no defect.

## Context

### Files this plan touches

Under `services/api/` unless the path says otherwise.

- `pyproject.toml` — modify: add `pyjwt[crypto]==2.15.1` and the `cryptography` pin uv resolves
- `uv.lock` — modify (regenerated by `uv lock`)
- `cotraining/settings.py` — modify: one contiguous `# --- Identity (W3, wp1-identity-api) ---` block
- `tests/test_settings.py` — modify: the new keys in `EXPECTED`, the count
- `cotraining/app/ports.py` — modify: `IdentityStore`, `ProviderTokenVerifier`, `EmailSender`, `IdSource`, `UnitOfWork.identity`, plain dataclasses
- `cotraining/app/events.py` — modify: `_HandlerView` forwards `identity` only; module docstring
- `tests/fakes.py` — modify: `InMemoryIdentityStore`, `FakeUnitOfWork.identity`, `SequentialIds`, `FakeProviderVerifier`, `RecordingEmailSender`
- `tests/app/test_events.py` — modify: the view forwards `identity` and still refuses `append/commit/rollback`
- `cotraining/app/identity/__init__.py` — add
- `cotraining/app/identity/model.py` — add: request/result dataclasses, `Provider`, `DualCapture`, `Platform`, `Locale`, refusal exceptions
- `cotraining/app/identity/secrets_util.py` — add: opaque token generation and SHA-256 hashing (`secrets`)
- `cotraining/app/identity/commands.py` — add: one handler per command (sign-in, magic link request and verify, refresh, logout, profile update, device register and remove, dev sign-in)
- `cotraining/app/identity/rate_limit.py` — add: in-process sliding-window limiter on the injected `Clock`
- `cotraining/adapters/db/identity.py` — add: `SqlIdentityStore(connection)`
- `cotraining/adapters/db/uow.py` — modify: `identity` property
- `cotraining/adapters/db/grants.py` — modify: entries for the five new tables
- `alembic/versions/0002_identity.py` — add: five tables, indexes, literal grants, reversible downgrade
- `tests/db/test_migration.py` — modify: head is `0002`; round trip covers the identity tables
- `tests/db/test_identity_migration.py` — add: tables, constraints, downgrade to `0001` leaves `domain_events`
- `tests/db/test_identity_store.py` — add: `SqlIdentityStore` as `ct_api`
- `tests/db/test_identity_events.py` — add: row-count test per command (+1 each, +0 for refusals) as `ct_api`
- `cotraining/adapters/auth/__init__.py` — add
- `cotraining/adapters/auth/config.py` — add: environment reads (signing keys, audiences, issuer, magic-link base URL, environment, dev sign-in flags)
- `cotraining/adapters/auth/jwt_tokens.py` — add: `AccessTokenService` (HS256, `kid`, current + previous key)
- `cotraining/adapters/auth/providers.py` — add: `JwksProviderVerifier` (Apple, Google; injected JWKS fetch)
- `cotraining/adapters/auth/email_logging.py` — add: `LoggingEmailSender`
- `cotraining/adapters/auth/ids.py` — add: `Uuid7Ids` (UUIDv7 from the clock and `secrets`)
- `cotraining/adapters/auth/dev_signin.py` — add: `DevSignInPolicy` (the four guards)
- `tests/auth/__init__.py` — add
- `tests/auth/keys.py` — add: synthetic RSA keys and JWKS built in memory at test time
- `tests/auth/test_jwt_tokens.py`, `tests/auth/test_providers.py`, `tests/auth/test_email_logging.py`, `tests/auth/test_ids.py`, `tests/auth/test_dev_signin.py`, `tests/auth/test_config.py` — add
- `tests/app/test_identity_commands.py` — add: handlers on the fakes (one event each, reuse, expiry, 16+)
- `tests/app/test_rate_limit.py` — add
- `cotraining/composition.py` — add: `Container` and the lazily built production graph
- `tests/test_composition.py` — add: no network or key read at import; 503 path; never a seeded source
- `cotraining/http/__init__.py` — modify: `create_app(container_provider)`, module-level `app`, routers mounted, `/health` unchanged
- `cotraining/http/deps.py` — add: container dependency (503), `current_user` bearer dependency (401)
- `cotraining/http/auth.py` — add: `/v1/auth/*` routes
- `cotraining/http/me.py` — add: `/v1/me` and `/v1/me/devices` routes
- `tests/http/__init__.py`, `tests/http/conftest.py` — add: test container on fakes, `TestClient`
- `tests/http/test_auth_routes.py`, `tests/http/test_me_routes.py` — add
- `tests/test_openapi_auth.py` — add: AC-X8 enumeration plus an in-suite negative control
- `tests/test_health.py`, `tests/test_openapi.py`, `tests/test_entrypoints.py` — read-only: must stay green unchanged
- `packages/contracts/openapi.json`, `packages/contracts/src/schema.d.ts` — modify (generated by `npm run generate -w @cotraining/contracts`)
- `services/api/AGENTS.md` — modify: overview, boundaries (`cotraining.adapters.auth`, `cotraining.composition`), identity conventions, the new environment variables
- `docs/DECISIONS.md` — modify: new section `## W3 decisions (slice wp1-identity-api, 2026-12-21)` appended after the W2 section's last item, before `## David's decisions`
- Read-only references: `cotraining/adapters/db/config.py`, `cotraining/adapters/db/roles.py`, `tests/db/conftest.py`, `tests/db/support.py`, `tests/db/test_grants.py`, `tools/scan.py`, `tools/scan_allowlist.py`, `scripts/secret-scan.mjs`, `scripts/check.mjs`, `infra/compose.yaml`, `alembic/versions/0001_domain_events.py`, platform `delivery/cotraining/{SPEC.md,design/ARCHITECTURE.md,design/TECH-SPEC.md,THREAT-MODEL.md}`

Not touched (ownership): `cotraining/domain/`, `tests/domain/`, `apps/`, `infra/`, `.github/`, `tools/`, `scripts/`, anything in the platform repository.

### Standards to follow

- `CLAUDE.md` (worktree) — no secrets, synthetic data, D6 bounds, AC-X12 stop list, ports
- `AGENTS.md` (worktree root) — AI-RISK section 3 prohibitions
- `services/api/AGENTS.md` — boundaries (SQLAlchemy only under `cotraining.adapters`), numbers only in `settings.py`, frozen literal revisions, grants in `grants.py` in the same slice, regenerate the contract after a route change, synthetic fixture names
- `packages/contracts/AGENTS.md` — generated files never edited by hand
- `docs/DECISIONS.md` W2 decisions 2 (exact pins), 8 (frozen revisions, grant matrix), 9 (`occurred_at` from the clock), 10 (`--full` serial), 11 (projection port)

### External dependencies

- PyJWT 2.15.1 with extra `crypto` (`requires_python >=3.9`) — research §External, PyPI JSON API checked 2026-12-21
- cryptography — the version `uv lock` resolves for the `crypto` extra (latest 51.0.1 on 2026-12-21), pinned exactly in `pyproject.toml` per W2 decision 2
- Apple and Google JWKS endpoints — production adapter only; never called in tests (the fetch is injected)
- PostgreSQL 16 (compose `postgres` on 127.0.0.1:4711) for the database tests

## Adjacent Code

- `services/api/cotraining/app/events.py:84-107` (`run_command`) — reads the unit of work; unchanged in behaviour. Only `_HandlerView` gains a forwarded `identity` attribute, because the handler must reach projections in the same transaction while append/commit/rollback stay refused.
- `services/api/cotraining/adapters/db/uow.py:46-50` (`SqlUnitOfWork.connection`) — the connection the new `SqlIdentityStore` writes through; unchanged.
- `services/api/cotraining/adapters/db/grants.py:41-52` (`GRANTS`) — the head's declared grants; gains five tables, `domain_events` entry unchanged.
- `services/api/tests/db/test_grants.py` — compares the matrix with the catalogs; unchanged, it is the guard that proves revision 0002 and `grants.py` agree.
- `services/api/cotraining/http/openapi.py:25-26` — dumps `app.openapi()` from the module-level app; unchanged, so the module-level `app` must carry every route without configuration.
- `services/api/cotraining/entrypoints.py:23` — serves `cotraining.http:app`; unchanged.
- `services/api/tests/db/test_migration.py:109` — asserts head `0001`; changes to `0002` because the head moves.
- `services/api/tests/test_settings.py:17-69` — pins every settings key and the count 40; changes because the settings block grows.
- `services/api/cotraining/settings.py:79` (`magic_link_minutes = 15`) — existing key, reused as the magic-link lifetime, not duplicated.
- `infra/compose.yaml:29-36` — the api service runs with no environment; not this slice's, and the plan keeps it working rather than changing it.

## Simplest Version Considered

The smallest change that meets the requirements: the five tables, a JWT helper, the six auth routes, `/me` and devices, each route a thin `run_command` call, an allow-list test. This plan adds four things to it, each because a requirement or a cited constraint needs it: (1) the `IdentityStore` port on the unit of work, because AC-X2 needs projections and the event in one transaction and the handler view exposes no connection (W2 decision 11); (2) the lazy container and `create_app`, because the compose smoke and the OpenAPI dump import the app with no configuration (research §Design point 10); (3) an in-process rate limiter on `POST /v1/auth/magic-link`, because without it the endpoint is a mail-bomb primitive the moment the real sender lands (research §Open Decisions); (4) the guarded dev sign-in, because D8 asks for TestFlight sign-in of synthetic accounts and research found a safe design. Rejected additions: an auth framework (research §Alternative A), EdDSA (§Alternative B), cross-provider account linking by email (account-takeover surface, no requirement).

## Implementation Checklist

Phases 3 and 4 touch disjoint files and rewrite no shared verification artefact (neither regenerates the contract or the lock), so they may run in parallel after Phase 2. Every other phase runs in order. Run `--full` only in Phase 9, and only when no sibling worktree's `--full` holds compose project `cotraining` (W2 decision 10).

### [ ] Phase 1: Dependencies and settings

<!-- parallelizable: false -->

- [ ] Step 1.0: Install per `CLAUDE.md`: `uv sync --project services/api` and `npm ci` at the worktree root
  - Why: the worktree is fresh (STAGE-INPUT task)
  - Success: both exit 0
  - Validation: `uv run --directory services/api pytest -q` passes as on main before any change (characterisation baseline; record the pass count in the changes log)
- [ ] Step 1.1: Add `"pyjwt[crypto]==2.15.1"` to `[project].dependencies` in `services/api/pyproject.toml`, run `uv lock --project services/api`, then add the resolved `cryptography==<version>` as an exact pin beside it and lock again
  - Why: research §Selected Approach and §External; W2 decision 2 (exact pins); `generate.mjs` runs `uv run --frozen`, so the lock must hold the packages first
  - Success: `uv.lock` contains `pyjwt` and `cryptography`; `uv sync --project services/api --frozen` exits 0
  - Validation: `uv sync --project services/api --frozen && uv run --directory services/api python -c "import jwt, cryptography"`
- [ ] Step 1.2: Append one contiguous block `# --- Identity (W3, wp1-identity-api): see docs/DECISIONS.md W3 ---` to `Settings` in `services/api/cotraining/settings.py`, after `job_heartbeat_seconds`, with exactly these keys: `access_token_minutes: int = 15` (TECH-SPEC:20), `refresh_token_days: int = 30`, `refresh_family_max_days: int = 90`, `opaque_token_bytes: int = 32`, `signing_key_min_bytes: int = 32`, `dev_signin_passphrase_min_chars: int = 24`, `magic_link_requests_per_address: int = 3`, `magic_link_requests_per_client: int = 10`, `magic_link_request_window_minutes: int = 60`, `display_name_max_chars: int = 50`, `device_field_max_chars: int = 200`. Each carries a trailing comment with its source or "W3 decision n". The magic-link lifetime reuses the existing `magic_link_minutes`
  - Why: user requirement "access tokens live 15 minutes (from settings)"; research §Design points 5 and 7, §Open Decisions (refresh 30 days, family cap 90); AC-X1 (numbers only in settings)
  - Success: the block is one contiguous run of lines; `settings_default_values()` includes 30, 32 and 200 (new) and still 15, 90, 3, 10, 60, 50, 24 (existing)
  - Validation: `uv run --directory services/api python -m tools.scan` exits 0 right after this step (a new default that collides with a literal already under `cotraining/`, including `domain/`, fails here; then pick another unit or value for that key, never edit `domain/` or `tools/`, and record the choice in DECISIONS)
- [ ] Step 1.3: Update `services/api/tests/test_settings.py`: add the eleven keys to `EXPECTED` under a `# Identity (W3)` comment and change the count assertion to `51` with its comment `# 39 spec keys + job_heartbeat_seconds + 11 identity keys`
  - Why: the test pins every key (`tests/test_settings.py:17-69`)
  - Success: test passes
  - Validation: `uv run --directory services/api pytest tests/test_settings.py -q`

### [ ] Phase 2: Ports, handler view and fakes

<!-- parallelizable: false -->

- [ ] Step 2.1: In `services/api/cotraining/app/ports.py` add frozen dataclasses `UserRecord(id, email, display_name, timezone, locale, created_at)`, `RefreshTokenRecord(id, family_id, user_id, token_hash, expires_at, family_expires_at, used_at, revoked_at)`, `MagicLinkRecord(id, email, token_hash, expires_at, consumed_at)`, `DeviceRecord(id, user_id, expo_push_token, platform, dual_capture, os_version, app_version, last_seen_at)`, `VerifiedIdentity(subject, email, email_verified)`; and Protocols `IdentityStore` (async: `find_user_by_identity(provider, subject)`, `get_user(user_id)`, `insert_user(UserRecord)`, `insert_identity(user_id, provider, subject, created_at)`, `update_profile(user_id, fields)`, `insert_refresh_token(record)`, `find_refresh_token(token_hash)`, `mark_refresh_used(id, at)`, `revoke_family(family_id, at) -> int`, `insert_magic_link(record)`, `find_magic_link(token_hash)`, `consume_magic_link(id, at) -> bool` (true only when it was unconsumed), `upsert_device(record) -> DeviceRecord`, `delete_device(user_id, device_id) -> bool`, `list_devices(user_id)`), `ProviderTokenVerifier.verify(provider, id_token, nonce) -> VerifiedIdentity` (raises `InvalidProviderToken`), `EmailSender.send_magic_link(*, to, link, link_id) -> None`, `IdSource.new_id() -> UUID`. Add `identity: IdentityStore` as a read-only property to `UnitOfWork` and rewrite its docstring (the port now exists)
  - Why: research §Design points 1, 6, 7, 8; W2 decision 11
  - Success: `mypy` strict passes; `cotraining.app` still imports no SQLAlchemy
  - Validation: `uv run --directory services/api mypy`
- [ ] Step 2.2: In `services/api/cotraining/app/events.py` give `_HandlerView.__init__` the real unit of work and expose `identity` as a property returning `uow.identity`; `append/commit/rollback` keep raising `EventCountError`; update the module docstring (projection writes now go through `identity`, in the same transaction)
  - Why: research §Design point 1
  - Success: a handler can call `view.identity.*` and the counted refusals are unchanged
  - Validation: `uv run --directory services/api pytest tests/app/test_events.py -q`
- [ ] Step 2.3: In `services/api/tests/fakes.py` add `InMemoryIdentityStore` (dict-backed, implements every `IdentityStore` method, enforces the same uniqueness rules as the tables: `(provider, subject)`, lower-cased email, `token_hash`, `expo_push_token`), give `FakeUnitOfWork` an `identity` attribute (a shared store passed in, default a fresh one) whose writes are discarded when the unit of work rolls back (snapshot on enter, restore on rollback), and add `SequentialIds` (UUIDs from a counter), `FakeProviderVerifier` (maps synthetic id-token strings to `VerifiedIdentity` or raises), `RecordingEmailSender` (records `link` for the tests)
  - Why: research §Implementation impact (`tests/fakes.py` gains an in-memory store)
  - Success: fakes type-check under mypy strict
  - Validation: `uv run --directory services/api mypy`
- [ ] Step 2.4: Add to `services/api/tests/app/test_events.py`: `test_handler_view_forwards_identity_only` (the view's `identity` is the unit of work's store; `append`, `commit`, `rollback` still raise) and `test_projection_writes_roll_back_with_the_command` (a handler that writes a user then raises leaves the fake store empty)
  - Why: research §Design point 1 (the view must keep refusing)
  - Success: both pass
  - Validation: `uv run --directory services/api pytest tests/app/test_events.py -q`

### [ ] Phase 3: Persistence (revision 0002, grants, SQL store)

<!-- parallelizable: true -->

- [ ] Step 3.1: Add `services/api/alembic/versions/0002_identity.py` (`revision = "0002"`, `down_revision = "0001"`), importing nothing from `cotraining`, with literal DDL for: `users` (`id uuid PK`, `email text NULL`, `display_name text NULL`, `timezone text NOT NULL`, `locale text NOT NULL CHECK (locale IN ('da','en'))`, `created_at timestamptz NOT NULL`, unique index on `lower(email)` where `email IS NOT NULL`); `auth_identities` (`id uuid PK`, `user_id uuid NOT NULL REFERENCES users`, `provider text NOT NULL CHECK (provider IN ('apple','google','email'))`, `subject text NOT NULL`, `created_at`, `UNIQUE (provider, subject)`); `refresh_tokens` (`id uuid PK`, `family_id uuid NOT NULL`, `user_id uuid NOT NULL REFERENCES users`, `token_hash bytea NOT NULL UNIQUE`, `issued_at`, `expires_at`, `family_expires_at`, `used_at NULL`, `revoked_at NULL`, index on `family_id`); `magic_links` (`id uuid PK`, `email text NOT NULL`, `token_hash bytea NOT NULL UNIQUE`, `issued_at`, `expires_at`, `consumed_at NULL`); `devices` (`id uuid PK`, `user_id uuid NOT NULL REFERENCES users`, `expo_push_token text NOT NULL UNIQUE`, `platform text NOT NULL CHECK (platform IN ('ios','android'))`, `dual_capture text NOT NULL CHECK (dual_capture IN ('simultaneous','sequential','none'))`, `os_version text NULL`, `app_version text NULL`, `last_seen_at timestamptz NOT NULL`, index on `user_id`); every table owned as 0001 does (`ALTER TABLE ... OWNER TO ct_owner`); literal grants exactly as Step 3.2 declares. `downgrade()` revokes nothing separately and drops `devices`, `magic_links`, `refresh_tokens`, `auth_identities`, `users` in that order; it never touches 0001's objects or the roles
  - Why: user requirement "a new alembic revision for the identity tables, expand-only and reversible"; research §Design point 8; BRIEF:234-236; SPEC:306; W2 decision 8
  - Success: `upgrade head` then `downgrade 0001` then `upgrade head` round-trips; `tests/test_alembic_revisions.py` passes (no `cotraining` import)
  - Validation: `uv run --directory services/api pytest tests/test_alembic_revisions.py -q`, then the db tests of Step 3.5
- [ ] Step 3.2: Add entries to `GRANTS` in `services/api/cotraining/adapters/db/grants.py` for the five tables: `ct_api` table-level `SELECT, INSERT` on all five, `UPDATE` on `users` (column-level: `email`, `display_name`, `timezone`, `locale`), `refresh_tokens` (`used_at`, `revoked_at`), `magic_links` (`consumed_at`), `devices` (`user_id`, `platform`, `dual_capture`, `os_version`, `app_version`, `last_seen_at`), and `DELETE` on `devices` only; `ct_jobs` and `ct_erasure` nothing; `ct_readonly` column-level `SELECT` on every column except `token_hash` (refresh_tokens, magic_links), `email` (users, magic_links) and `expo_push_token` (devices). Update the module docstring with one line on identity
  - Why: research §Design point 8; ARCHITECTURE 5 (readonly reads everything but secret columns); `services/api/AGENTS.md` Conventions
  - Success: `tests/db/test_grants.py::test_grant_matrix_matches_database` passes against head
  - Validation: `uv run --directory services/api pytest tests/db/test_grants.py -rs` with the compose postgres up (`docker compose -f infra/compose.yaml up -d --wait postgres`)
- [ ] Step 3.3: Add `services/api/cotraining/adapters/db/identity.py` with `SqlIdentityStore(connection: AsyncConnection)` implementing `IdentityStore` with `text()` statements and bound parameters (no ORM), `INSERT ... ON CONFLICT (expo_push_token) DO UPDATE` for devices (a token moves to the registering user, THREAT-MODEL T10), `UPDATE ... WHERE consumed_at IS NULL RETURNING id` for `consume_magic_link`, `UPDATE refresh_tokens SET revoked_at = :at WHERE family_id = :f AND revoked_at IS NULL` for `revoke_family` returning the row count; add property `identity` to `SqlUnitOfWork` in `services/api/cotraining/adapters/db/uow.py` returning `SqlIdentityStore(self.connection)`
  - Why: research §Design point 1 (`uow.py:46-50` ready)
  - Success: every store method round-trips as `ct_api`
  - Validation: Step 3.5
- [ ] Step 3.4: Update `services/api/tests/db/test_migration.py`: the round-trip asserts head `"0002"` (line 109) and that the five identity tables exist after the second upgrade; add `services/api/tests/db/test_identity_migration.py` covering: the five tables, their unique and check constraints (insert violating each is refused), `downgrade 0001` removes them and keeps `domain_events`, its trigger and the roles, `upgrade head` again restores them
  - Why: user requirement "expand-only and reversible"; `services/api/AGENTS.md` (every revision's downgrade tested)
  - Success: tests pass with Postgres up
  - Validation: `uv run --directory services/api pytest tests/db/test_migration.py tests/db/test_identity_migration.py -rs`
- [ ] Step 3.5: Add `services/api/tests/db/test_identity_store.py` (module-scoped `migrated_db`, engine as `ct_api`): each `SqlIdentityStore` method against the real tables, `consume_magic_link` true once then false, `revoke_family` revokes every row of the family and none of another, device upsert moves a token between two synthetic users, `ct_readonly` cannot read `token_hash` (SQLSTATE 42501)
  - Why: research §Design points 5 and 8
  - Success: tests pass; skipped only when Postgres is down and `COTRAINING_REQUIRE_DB` is unset
  - Validation: `uv run --directory services/api pytest tests/db/test_identity_store.py -rs`

### [ ] Phase 4: Auth adapters (tokens, providers, email, ids, dev sign-in policy, config)

<!-- parallelizable: true -->

- [ ] Step 4.1: Add `services/api/cotraining/adapters/auth/config.py` reading the environment, like `adapters/db/config.py:14-19`, each function raising `AuthNotConfigured` when a required value is missing: `jwt_signing_keys()` from `COTRAINING_JWT_SIGNING_KEY` (required, at least `signing_key_min_bytes` UTF-8 bytes) and optional `COTRAINING_JWT_SIGNING_KEY_PREVIOUS` (verify-only); `jwt_issuer()` (`COTRAINING_JWT_ISSUER`, default `cotraining-api`); `apple_audiences()` (`COTRAINING_APPLE_AUDIENCES`, comma-separated, default the bundle id `dk.dsgit.cotraining`, DECISIONS O1); `google_audiences()` (`COTRAINING_GOOGLE_AUDIENCES`, no default: unset means Google sign-in answers 503); `magic_link_base_url()` (`COTRAINING_MAGIC_LINK_BASE_URL`, default `cotraining://auth/magic-link`); `environment()` (`COTRAINING_ENVIRONMENT`, `local` or anything else; unset reads as `hosted`); `dev_signin()` returning a `DevSignInConfig(enabled_flag, passphrase, allowed_emails, allow_hosted)` from `COTRAINING_DEV_SIGNIN`, `COTRAINING_DEV_SIGNIN_PASSPHRASE`, `COTRAINING_DEV_SIGNIN_EMAILS`, `COTRAINING_DEV_SIGNIN_ALLOW_HOSTED`. Name module constants with the suffix `_ENV` and never a secret-named literal value
  - Why: user requirement "signing keys come from configuration ... never a literal"; research §Design points 5 and 10, §D8; `scripts/secret-scan.mjs` generic-assignment rule
  - Success: `tests/auth/test_config.py` covers each default, each required-missing error, the short-key refusal, and `environment()` = `hosted` when unset, all with `monkeypatch.setenv` and values built from `secrets.token_urlsafe`
  - Validation: `uv run --directory services/api pytest tests/auth/test_config.py -q`
- [ ] Step 4.2: Add `services/api/cotraining/adapters/auth/jwt_tokens.py`: `AccessTokenService(keys, issuer, settings, clock)` with `issue(user_id) -> str` (HS256, header `kid` = first 8 hex chars of SHA-256 of the key, claims `sub`, `iat`, `exp` = now + `access_token_minutes`, `jti` from `secrets`, `iss`, `aud` = `cotraining-app`) and `verify(token) -> UUID` (selects the key by `kid` among current and previous, `algorithms=["HS256"]`, requires `exp`, `iat`, `iss`, `aud`, `sub`; raises `InvalidAccessToken` on any failure; `leeway` 0; time from the injected clock via PyJWT's `options` with explicit `exp` check against `clock.now()`)
  - Why: user requirement (15 minutes from settings, keys from config); research §Design point 5; TECH-SPEC:20
  - Success: `tests/auth/test_jwt_tokens.py`: a token verifies; expired at issue + `access_token_minutes` refuses; wrong key, wrong `aud`, wrong `iss`, `alg=none`, an `HS512` token and a garbage string refuse; a token signed with the previous key verifies while the previous key is configured and refuses once it is dropped. Keys are built at test time from `secrets.token_bytes`
  - Validation: `uv run --directory services/api pytest tests/auth/test_jwt_tokens.py -q`
- [ ] Step 4.3: Add `services/api/cotraining/adapters/auth/providers.py`: `JwksProviderVerifier(jwks_for: Callable[[Provider], PyJWKSet-like], audiences, clock)` for `apple` (issuer `https://appleid.apple.com`, nonce claim compared with SHA-256 hex of the client's raw nonce) and `google` (issuers `https://accounts.google.com` and `accounts.google.com`, nonce compared raw), `algorithms=["RS256"]`, audience in the configured list, `exp` against the clock, `sub` required, `email` and `email_verified` read when present; any failure raises `InvalidProviderToken` with no token text in the message. The production `jwks_for` wraps `jwt.PyJWKClient` for `https://appleid.apple.com/auth/keys` and `https://www.googleapis.com/oauth2/v3/certs`, constructed lazily (no fetch at construction)
  - Why: user requirement "verify the provider ID token against the provider's keys behind a port ... no network"; research §Design point 6; THREAT-MODEL T10
  - Success: `tests/auth/test_providers.py` with `tests/auth/keys.py` (RSA keys generated by `cryptography` at test time, JWKS dict built in memory, id tokens signed in the test): valid Apple and Google tokens verify; wrong issuer, wrong audience, expired, wrong nonce, a token signed by an unknown key, an HS256 token and a garbage string each raise; constructing the production verifier opens no socket (assert with a `socket.socket` monkeypatch that raises)
  - Validation: `uv run --directory services/api pytest tests/auth/test_providers.py -q`
- [ ] Step 4.4: Add `services/api/cotraining/adapters/auth/email_logging.py`: `LoggingEmailSender` logging one INFO line on logger `cotraining.auth.email`: `magic link issued link_id=<uuid>`; never the address, the link or the token
  - Why: user requirement "logs that a link was issued without logging the link or token"; research §Design point 7
  - Success: `tests/auth/test_email_logging.py` captures logs with `caplog` and asserts the link id appears and neither the link, its token part nor the address (`user-synthetic-a@example.test`) does; the module imports no network library (`smtplib`, `httpx`, `urllib.request`)
  - Validation: `uv run --directory services/api pytest tests/auth/test_email_logging.py -q`
- [ ] Step 4.5: Add `services/api/cotraining/adapters/auth/ids.py`: `Uuid7Ids(clock)` building RFC 9562 UUIDv7 (48-bit Unix ms from `clock.now()`, version and variant bits, the rest from `secrets.randbits`), and `services/api/tests/auth/test_ids.py` (version 7, variant, time-ordered for increasing clock values, unique over many draws)
  - Why: research §Design point 8 (UUIDv7 ids, ARCHITECTURE:183; PostgreSQL 16 has none)
  - Success: tests pass; the scan accepts the bit widths (if a width equals a settings default, express it through `int.bit_length` or a named computation rather than an allowlist entry, since `tools/` is not owned)
  - Validation: `uv run --directory services/api pytest tests/auth/test_ids.py -q && uv run --directory services/api python -m tools.scan`
- [ ] Step 4.6: Add `services/api/cotraining/adapters/auth/dev_signin.py`: `DevSignInPolicy(config, environment, settings)` with `available() -> bool` true only when `COTRAINING_DEV_SIGNIN == "on"` AND the passphrase is set with at least `dev_signin_passphrase_min_chars` characters AND the allowed list is non-empty AND every listed address ends in `@example.test` AND (environment is `local` OR `COTRAINING_DEV_SIGNIN_ALLOW_HOSTED == "yes"`); and `check(email, passphrase) -> bool` using `hmac.compare_digest` on the passphrase and exact lower-cased membership of the email. Log one WARNING line `dev sign-in used` (no address) on the first successful use in a non-local environment
  - Why: D8; research §D8 dev sign-in design (all guards required)
  - Success: `tests/auth/test_dev_signin.py`, one test per guard: unset -> unavailable; `on` without passphrase -> unavailable; short passphrase -> unavailable; empty list -> unavailable; a listed address outside `example.test` -> unavailable; hosted (environment unset) without allow flag -> unavailable; hosted with allow flag -> available; local -> available; wrong passphrase -> check false; unlisted address -> check false. Passphrases come from `secrets.token_urlsafe`
  - Validation: `uv run --directory services/api pytest tests/auth/test_dev_signin.py -q`

### [ ] Phase 5: Identity commands (app layer)

<!-- parallelizable: false -->

- [ ] Step 5.1: Add `services/api/cotraining/app/identity/model.py` (enums `Provider` = apple|google|email, `Platform` = ios|android, `DualCapture` = simultaneous|sequential|none, `Locale` = da|en; dataclasses `TokenPair(access, refresh, expires_in_seconds)`, `RefreshOutcome` = ROTATED|REUSED; exceptions `AgeConfirmationRequired`, `InvalidCredentials`, `NotFound`) and `services/api/cotraining/app/identity/secrets_util.py` (`new_opaque_token(settings) -> str` via `secrets.token_urlsafe(settings.opaque_token_bytes)`, `hash_token(str) -> bytes` SHA-256)
  - Why: research §Design points 3 and 5
  - Success: mypy strict passes
  - Validation: `uv run --directory services/api mypy`
- [ ] Step 5.2: Add `services/api/cotraining/app/identity/commands.py` with an `IdentityService(uow_factory, clock, ids, settings, access_tokens, verifier, email_sender, link_base_url)` whose public methods each make exactly one `run_command` call (or none when the request is refused before any state change), payloads carrying ids and field names only, `actor_id` = the user id where one exists:
  - `sign_in_with_provider(provider, id_token, nonce, age_confirmed_16_plus, timezone, locale)`: verify first (outside the transaction; `InvalidProviderToken` -> `InvalidCredentials`, nothing written); inside one command find the identity; known -> new family + first refresh row, event `user_signed_in {user_id, provider}`; unknown and `age_confirmed_16_plus` not true -> raise `AgeConfirmationRequired` (rolls back, nothing written); unknown and confirmed -> user + identity + family + token, event `user_signed_up {user_id, provider, age_confirmed_16_plus: true}`. Returns `TokenPair`. Same `(provider, subject)` always maps to the same user; no linking across providers by email
  - `request_magic_link(email, client_key)`: normalise (strip, lower-case, a minimal `local@domain` shape check -> 422 at the route); rate-limit check (Step 5.3) before the command, a limited request returns silently (route still answers 202); one command inserts the link row (`expires_at` = now + `magic_link_minutes`), event `magic_link_issued {link_id}`; after commit, call `email_sender.send_magic_link(to=email, link=f"{link_base_url}?token=...", link_id=...)`
  - `verify_magic_link(token, age_confirmed_16_plus, timezone, locale)`: hash, find; missing, consumed or expired (`clock.now() >= expires_at`) -> `InvalidCredentials`, nothing written; identity (`email`, lower-cased address) unknown and not confirmed -> `AgeConfirmationRequired`, link not consumed; otherwise one command consumes the link (`consume_magic_link` false -> raise `InvalidCredentials`, rolling back: the race-safe single use) and signs in or up as above with provider `email`, setting `users.email`
  - `refresh(refresh_token)`: hash, find; missing, expired (`expires_at` or `family_expires_at`) or family already fully revoked -> `InvalidCredentials`, nothing written; row unused and unrevoked -> one command marks it used and inserts the successor in the same family (successor `expires_at` = min(now + `refresh_token_days`, `family_expires_at`)), event `token_refreshed {user_id, family_id}`, returns `(ROTATED, TokenPair)`; row used or revoked while the family still has a live row -> one command `revoke_family`, event `refresh_family_revoked {user_id, family_id}`, returns `(REUSED, None)` and commits (research §Design point 2: the route raises 401 after the commit)
  - `logout(refresh_token, device_id | None)`: hash, find; missing or family already revoked -> no write, success (idempotent 204); otherwise one command revokes the family and, when `device_id` names a device of that user, deletes it (THREAT-MODEL T10), event `user_signed_out {user_id, family_id, device_removed: bool}`
  - `update_profile(user_id, timezone | None, locale | None, display_name | None)`: validation is the route's; fields equal to the stored values are dropped; nothing left -> no write; otherwise one command, event `profile_updated {user_id, fields: [names]}`
  - `register_device(user_id, expo_push_token, platform, dual_capture, os_version, app_version)`: one command upsert (a token registered by another user moves), event `device_registered {user_id, device_id, dual_capture}`
  - `remove_device(user_id, device_id)`: not the user's -> `NotFound`, nothing written; otherwise one command, event `device_removed {user_id, device_id}`
  - `dev_sign_in(email, passphrase, age_confirmed_16_plus, timezone, locale, policy)`: `policy.available()` false -> `NotFound`; `policy.check` false -> `InvalidCredentials`; otherwise the same sign-in-or-up command as the magic link with identity provider `email` and event payload `provider: "dev"`
  - Why: user requirements (every bullet of the task); research §Design points 2, 3, 4, 5; AC-1.1 to AC-1.5, AC-X2; THREAT-MODEL T10
  - Success: Step 5.4 tests pass
  - Validation: `uv run --directory services/api pytest tests/app -q`
- [ ] Step 5.3: Add `services/api/cotraining/app/identity/rate_limit.py`: `SlidingWindowLimiter(clock, limit, window)` (in-process dict of deques, pruned on use; documented as single-replica) and two instances in `IdentityService` (per address: `magic_link_requests_per_address`, per client key: `magic_link_requests_per_client`, both over `magic_link_request_window_minutes`); `services/api/tests/app/test_rate_limit.py` (limit reached refuses, window passing with the fixed clock allows again, two keys independent)
  - Why: research §Open Decisions (rate limit), §Design point 7
  - Success: tests pass
  - Validation: `uv run --directory services/api pytest tests/app/test_rate_limit.py -q`
- [ ] Step 5.4: Add `services/api/tests/app/test_identity_commands.py` on the fakes (`FakeUnitOfWork` with one shared `InMemoryIdentityStore`, `FixedClock`, `SequentialIds`, `FakeProviderVerifier`, `RecordingEmailSender`): per command exactly one appended event of the expected type and payload keys (no email, name or token value in any payload); same provider subject twice -> one user, `user_signed_up` then `user_signed_in`; invalid provider token -> no event; unknown identity without 16+ -> `AgeConfirmationRequired`, no user, no event; magic link verified once, the second use and an expired link (clock past `magic_link_minutes`) refused with no event; refresh rotates; **refresh reuse revokes the whole family**: rotate A->B, present A, outcome REUSED, event `refresh_family_revoked`, B now refuses; logout revokes the family and removes the named device; a profile update with unchanged values writes nothing; device token moves between two synthetic users; remove a foreign device -> `NotFound`, no event
  - Why: user requirements (row count per command, refresh reuse, 16+); AC-X2
  - Success: all pass
  - Validation: `uv run --directory services/api pytest tests/app/test_identity_commands.py -q`

### [ ] Phase 6: HTTP surface, bearer dependency and composition

<!-- parallelizable: false -->

- [ ] Step 6.1: Add `services/api/cotraining/composition.py`: `Container` (dataclass holding `uow_factory`, `clock`, `identity_service`, `access_tokens`, `dev_policy`) and `build_container()` wiring `create_engine_from_env()`, a system clock (`datetime.now(UTC)`), `Uuid7Ids`, `AccessTokenService`, `JwksProviderVerifier` (lazy JWKS), `LoggingEmailSender`, `DevSignInPolicy`, `DEFAULTS`; `LazyContainer` builds once on first use and raises `ServiceUnavailable` (wrapping `RuntimeError`/`AuthNotConfigured` without their text) when `COTRAINING_DATABASE_URL` or `COTRAINING_JWT_SIGNING_KEY` is missing. It never wires `SeededRandom`
  - Why: research §Design point 10; `services/api/AGENTS.md` Boundaries (`cotraining.composition`, T7)
  - Success: `tests/test_composition.py`: importing `cotraining.http` and `cotraining.composition` reads no environment key and opens no socket; `LazyContainer` with neither variable raises `ServiceUnavailable`; with synthetic values (key from `secrets.token_urlsafe`, a URL to 127.0.0.1) it builds without connecting; no `SeededRandom` or `random` import in `cotraining/composition.py`
  - Validation: `uv run --directory services/api pytest tests/test_composition.py -q`
- [ ] Step 6.2: Add `services/api/cotraining/http/deps.py`: `get_container` (from `request.app.state.container_provider`; `ServiceUnavailable` -> 503 `{"detail": "service unavailable"}`), `bearer = HTTPBearer(auto_error=False, scheme_name="bearerAuth")`, and `current_user(credentials = Security(bearer), container = Depends(get_container)) -> UUID` returning 401 with `WWW-Authenticate: Bearer` on a missing, malformed, expired or wrongly signed token. Order: a missing `Authorization` header answers 401 before the container is built, so an unconfigured app still answers 401, never 503, to an unauthenticated request
  - Why: user requirement "the bearer-token dependency for non-public routes"; AC-X8
  - Success: Step 6.5 tests pass
  - Validation: `uv run --directory services/api pytest tests/http -q`
- [ ] Step 6.3: Add `services/api/cotraining/http/auth.py`: `APIRouter(prefix="/v1/auth", tags=["auth"])` with `POST /apple` and `POST /google` (body `id_token`, `nonce`, `age_confirmed_16_plus: bool = False`, `timezone | None`, `locale | None`; 200 `TokenPairResponse{access_token, refresh_token, token_type: "bearer", expires_in}`; 401 invalid; 422 `age_confirmation_required`; 503 Google unconfigured), `POST /magic-link` (body `email`; always 202, empty body; 422 only for a malformed address), `POST /magic-link/verify` (body `token`, `age_confirmed_16_plus`, `timezone`, `locale`; 200 pair; 401; 422), `POST /refresh` (body `refresh_token`; 200 pair; 401, including after REUSED has committed), `POST /logout` (body `refresh_token`, `device_id | None`; 204), `POST /dev` (body `email`, `passphrase`, `age_confirmed_16_plus`, `timezone`, `locale`; 404 when unavailable, 401 on a wrong passphrase or address, 200 pair). Each has an explicit `operation_id` (`signInApple`, `signInGoogle`, `requestMagicLink`, `verifyMagicLink`, `refreshTokens`, `signOut`, `signInDev`). Status codes come from `fastapi.status` names, never number literals. Timezone validation with `zoneinfo.ZoneInfo` (`ZoneInfoNotFoundError`/`ValueError` -> 422), defaults when absent: `Europe/Copenhagen` and `da` (module constants in `cotraining/http/auth.py`). `client_key` for the limiter is `request.client.host`
  - Why: research A1 (route list), §Design points 2, 4, 7, §D8; AC-1.1 to AC-1.5
  - Success: Step 6.5 tests pass
  - Validation: `uv run --directory services/api pytest tests/http/test_auth_routes.py -q`
- [ ] Step 6.4: Add `services/api/cotraining/http/me.py`: `APIRouter(prefix="/v1/me", tags=["me"], dependencies=[Depends(current_user)])` with `GET ""` (`MeResponse{id, email, display_name, timezone, locale, devices: [DeviceResponse]}`, `operation_id="getMe"`), `PATCH ""` (`MePatch{timezone: str | None, locale: Literal["da","en"] | None, display_name: str | None}` with `extra="forbid"`; timezone must resolve in `zoneinfo` and not be empty; display name stripped, 1 to `display_name_max_chars` characters; 422 otherwise; `operation_id="updateMe"`), `POST /devices` (`DeviceRegistration{expo_push_token, platform, dual_capture, os_version, app_version}`, strings capped at `device_field_max_chars`; 201 `DeviceResponse` with `supports_simultaneous_capture: bool` derived from `dual_capture == "simultaneous"`; `operation_id="registerDevice"`), `DELETE /devices/{device_id}` (204, 404 when not the caller's; `operation_id="removeDevice"`). Mount both routers in `create_app`
  - Why: user requirements (GET/PATCH /me, devices, dual capture); SPEC :306; research A1, A4
  - Success: Step 6.5 tests pass
  - Validation: `uv run --directory services/api pytest tests/http/test_me_routes.py -q`
- [ ] Step 6.5: Rewrite `services/api/cotraining/http/__init__.py` as `create_app(container_provider: Callable[[], Container]) -> FastAPI` (stores the provider on `app.state`, keeps `GET /health` byte-identical in path, operation id, tag and response model, adds the two routers) and a module-level `app = create_app(LazyContainer())`; keep `title` and `version`. Add `services/api/tests/http/conftest.py` (a `Container` on the fakes with a synthetic signing key from `secrets.token_bytes`, a `TestClient(create_app(lambda: container))`, a helper that signs a synthetic user up through `FakeProviderVerifier`) and `tests/http/test_auth_routes.py`, `tests/http/test_me_routes.py`: every status code named in Steps 6.3 and 6.4; reuse returns 401 and the store shows the family revoked; magic link answers 202 for a known and an unknown address alike; the recorded link verifies once; `PATCH /me` refuses `Mars/Olympus`, `""`, `locale: "de"`, an unknown field; `/v1/auth/dev` answers 404 under the default container and 200 only with a policy that meets every guard; the module-level `app` answers `/health` 200 and `/v1/auth/refresh` 503 with no environment
  - Why: research §Design point 10; `tests/test_health.py`, `tests/test_openapi.py`, `entrypoints.py:23` import the module-level app
  - Success: new and existing tests pass (`tests/test_health.py`, `tests/test_openapi.py`, `tests/test_entrypoints.py` unchanged and green)
  - Validation: `uv run --directory services/api pytest tests/http tests/test_health.py tests/test_openapi.py tests/test_entrypoints.py -q`
- [ ] Step 6.6: Add `services/api/tests/db/test_identity_events.py` (engine as `ct_api`, the real `IdentityService` over `SqlUnitOfWork` with `FixedClock`, `SequentialIds`, `FakeProviderVerifier`, `RecordingEmailSender`): one parametrised row-count test per command (sign-up, sign-in, magic-link request, magic-link verify, refresh, refresh reuse, logout, profile update, device register, device remove, dev sign-in), each asserting `count(domain_events)` grows by exactly 1 and the newest row's `type`; and one test per refused path (invalid provider token, missing 16+, reused or expired magic link, foreign device removal, unchanged profile) asserting growth 0 and no projection row written. The reuse case also asserts every `refresh_tokens` row of the family has `revoked_at` set
  - Why: user requirement "with a row-count test per command"; "the refresh-reuse test revokes the family"; AC-X2
  - Success: all pass with Postgres up; skipped without it unless `COTRAINING_REQUIRE_DB=1`
  - Validation: `uv run --directory services/api pytest tests/db/test_identity_events.py -rs`

### [ ] Phase 7: AC-X8 route enumeration

<!-- parallelizable: false -->

- [ ] Step 7.1: Add `services/api/tests/test_openapi_auth.py` with a module-level `PUBLIC` mapping, each entry with its reason: `("GET", "/health")` (liveness, unversioned), the seven `/v1/auth/*` operations of Step 6.3, and `("GET", "/v1/invites/{code}")` marked `future: WP2`. Tests: (a) `test_every_operation_is_public_or_secured`: for every path and method in `cotraining.http.app.openapi()["paths"]` not in `PUBLIC`, the operation declares `security` containing `bearerAuth`; (b) `test_every_secured_operation_refuses_without_a_token`: with the fake container, each such operation, called with path parameters filled by a synthetic UUID and an empty JSON body, answers 401 with no `Authorization` header and 401 with `Authorization: Bearer not-a-token`; (c) `test_public_list_does_not_rot`: every non-future `PUBLIC` entry exists in the schema and every future entry does not yet (so WP2 must move it); (d) `test_module_app_and_test_app_share_the_schema`: the module app's and the fake-container app's `openapi()["paths"]` are equal; (e) in-suite negative control `test_enumeration_flags_an_unauthenticated_route`: a `create_app` instance with an extra `GET /v1/probe` route and no dependency is reported by the same helper functions (a) and (b) use
  - Why: user requirement (AC-X8 test from the OpenAPI schema); research §Design point 9
  - Success: (a)-(e) pass
  - Validation: `uv run --directory services/api pytest tests/test_openapi_auth.py -q`
- [ ] Step 7.2: Manual negative control, recorded in the changes log with the command output: stage the file first with `git -C C:/dev/af-wt/wp1-identity-api add services/api/cotraining/http/__init__.py` (so the index holds the good version), append a temporary unauthenticated `@app.get("/v1/probe")` handler at the end of that file, run Step 7.1's command and see (a) and (b) fail naming `GET /v1/probe`, then restore with `git -C C:/dev/af-wt/wp1-identity-api checkout -- services/api/cotraining/http/__init__.py` (restores the staged version, not HEAD), confirm `git -C C:/dev/af-wt/wp1-identity-api diff --exit-code services/api/cotraining/http/__init__.py` exits 0, and rerun Step 7.1 green
  - Why: user requirement "the AC-X8 enumeration test fails when a new unauthenticated route is added (negative control, then restore)"; memory note "verify the verification step" (stage first so `checkout --` cannot drop unstaged slice work)
  - Success: red with the probe naming it, green after restore, file identical to its staged version
  - Validation: (manual verification, logged output)

### [ ] Phase 8: Contract, docs and decisions

<!-- parallelizable: false -->

- [ ] Step 8.1: Regenerate the contract: `npm run generate -w @cotraining/contracts`, then `npm run check -w @cotraining/contracts`; confirm the mobile workspace still type-checks against it
  - Why: user requirement "Regenerate the contracts client in the same change (AC-X6)"; `packages/contracts/AGENTS.md`
  - Success: `packages/contracts/openapi.json` holds the eleven new operations and the `bearerAuth` security scheme; `src/schema.d.ts` regenerated; check exits 0
  - Validation: `npm run check -w @cotraining/contracts && npm run typecheck -w @cotraining/mobile`
- [ ] Step 8.2: Update `services/api/AGENTS.md`: overview (the identity API exists), Boundaries (`cotraining.adapters.auth`: token service, provider verifier, logging email sender, dev sign-in policy; `cotraining.composition` now exists; handlers reach projections only through `uow.identity`), Commands unchanged, Conventions: tests build keys and tokens at test time and never write a key, PEM or JWT-shaped literal or a secret-named string literal; the environment variables of Step 4.1 with which are secrets (signing keys, dev passphrase: Key Vault hosted, a shell variable locally, never a file)
  - Why: `CLAUDE.md` rule 7 analogue in the repo ("docs ship with the code"); file ownership
  - Success: the file names every new variable and module
  - Validation: (manual verification)
- [ ] Step 8.3: Append `## W3 decisions (slice wp1-identity-api, 2026-12-21)` to `docs/DECISIONS.md`, after W2 decision 16 and before `## David's decisions`, numbered from 1: (1) `IdentityStore` port on the unit of work, handler view forwards it only; (2) PyJWT 2.15.1 + cryptography pins, HS256 access tokens with `kid` and a verify-only previous key, RS256 provider tokens; EdDSA deferred (research Alternative B); (3) ports named `ProviderTokenVerifier` and `EmailSender` where ARCHITECTURE:79 says `TokenVerifier` and `Mailer`; (4) opaque refresh and magic-link tokens stored as SHA-256 only; refresh 30 days sliding, family cap 90 days; reuse commits the family revocation then answers 401; a fully revoked family refuses without a new event; (5) 16+ confirmation is a field of the sign-up request (magic link: at verify), stored in `user_signed_up`; no user row without it; (6) the event list of Step 5.2 and their payloads (ids and field names only); (7) no account linking across providers by email; (8) magic-link request always 202; in-process rate limit per address and per client, single-replica only, a second replica needs a shared store; (9) the D8 dev sign-in: route always in the schema, 404 unless every guard holds (flag `on`, passphrase of at least `dev_signin_passphrase_min_chars`, an `example.test` allow-list, and in any non-`local` environment `COTRAINING_DEV_SIGNIN_ALLOW_HOSTED=yes`); `COTRAINING_ENVIRONMENT` unset reads as hosted; events carry `provider: "dev"`; no admin claim; enabling it hosted is David's configuration act; (10) the module-level app builds its container lazily: `/health` needs no configuration, other routes answer 503 until configured, an unauthenticated request answers 401 first; (11) grants for the identity tables and the `ct_readonly` exclusions; (12) defaults `Europe/Copenhagen` and `da` at sign-up when the client sends none; (13) handoff to David: Container Apps `secretRef` for `COTRAINING_JWT_SIGNING_KEY`, `COTRAINING_DATABASE_URL` (as `ct_api`) and `COTRAINING_ENVIRONMENT`, the Google client id, the real email sender and its sub-processor entry; (14) any value or unit chosen in Step 1.2 or 4.5 to clear the literal scan
  - Why: STAGE-INPUT task (new DECISIONS section, record the D8 decision and its guard)
  - Success: the section exists with every item; the heading is exactly as given
  - Validation: `grep -n "^## W3 decisions (slice wp1-identity-api, 2026-12-21)$" docs/DECISIONS.md`

### [ ] Phase 9: Validation

<!-- parallelizable: false -->

- [ ] Step 9.1: Run the fast chain: `node scripts/check.mjs --fast` (secret scan on tree and staged diff, ruff check, ruff format --check, mypy strict, pytest, the literal and clock scan, contracts check, mobile lint/typecheck/test). Fix minor issues inline (format, lint, a type)
  - Success: exits 0
- [ ] Step 9.2: Stage this slice's files (`git -C C:/dev/af-wt/wp1-identity-api add services/api packages/contracts docs/DECISIONS.md .rpi-tracking`), never commit; check that no sibling `--full` runs (`docker compose -f infra/compose.yaml ps` shows no project `cotraining`), then run `node scripts/check.mjs --full`. An "already running" refusal is a wait-and-retry, not a defect (W2 decision 10)
  - Success: exits 0 with the database tests run, not skipped (`COTRAINING_REQUIRE_DB=1`), compose smoke `GET /health` 200
- [ ] Step 9.3: Confirm the three named verifications in the changes log: the `--full` exit line; the Step 7.2 red/green output; the refresh-reuse tests (`tests/app/test_identity_commands.py`, `tests/db/test_identity_events.py`) passing with the family-revoked assertion
- [ ] Step 9.4: Anything beyond minor (a design point that does not hold, a scan collision that needs `tools/` or `domain/`, a failing `--full` step outside this slice's files): stop, document in the changes log, hand back to Review

## Success Criteria

### Automated (scriptable — Implement runs the command)

- The whole chain with the database tests run — Command: `node scripts/check.mjs --full` — Traces to: user requirement (Verification)
- Provider sign-in: same subject -> same user; invalid token -> 401 — Command: `uv run --directory services/api pytest tests/auth/test_providers.py tests/http/test_auth_routes.py -q` — Traces to: AC-1.1, AC-1.2
- Magic link single use and expiry; the logging sender logs neither link, token nor address — Command: `uv run --directory services/api pytest tests/app/test_identity_commands.py tests/auth/test_email_logging.py -q` — Traces to: AC-1.3
- Access 15 minutes from settings; rotation; reuse revokes the family; logout — Command: `uv run --directory services/api pytest tests/auth/test_jwt_tokens.py tests/app/test_identity_commands.py tests/db/test_identity_events.py -rs` — Traces to: AC-1.4; user requirement (refresh-reuse test)
- `/me` validation and devices with dual capture — Command: `uv run --directory services/api pytest tests/http/test_me_routes.py -q` — Traces to: user requirement (GET/PATCH /me, devices)
- No sign-up without 16+; the confirmation is in the `user_signed_up` event — Command: `uv run --directory services/api pytest tests/app/test_identity_commands.py tests/db/test_identity_events.py -rs` — Traces to: AC-1.5
- Exactly one event per command, zero for refusals — Command: `uv run --directory services/api pytest tests/db/test_identity_events.py tests/app/test_events.py -rs` — Traces to: AC-X2
- Every non-public route refuses without a token — Command: `uv run --directory services/api pytest tests/test_openapi_auth.py -q` — Traces to: AC-X8
- Revision 0002 is reversible and the grants match — Command: `uv run --directory services/api pytest tests/db/test_migration.py tests/db/test_identity_migration.py tests/db/test_grants.py -rs` — Traces to: user requirement (revision)
- The contract is current — Command: `npm run check -w @cotraining/contracts` — Traces to: AC-X6
- No secret-shaped literal, no settings number outside settings — Command: `node scripts/secret-scan.mjs && uv run --directory services/api python -m tools.scan` — Traces to: D6 bounds; AC-X1, AC-X9
- Dev sign-in guards — Command: `uv run --directory services/api pytest tests/auth/test_dev_signin.py tests/http/test_auth_routes.py -q` — Traces to: D8

### Manual (requires human verification — Review surfaces, Implement does not fake-pass)

- The AC-X8 negative control went red then green and the file was restored to its staged bytes — How to verify: read the Step 7.2 output in the changes log — Traces to: user requirement (negative control)
- No outbound I/O in tests and no real mail provider — How to verify: review `cotraining/adapters/auth/` imports and `tests/auth/test_providers.py` socket guard — Traces to: D6 bounds
- The D8 dev sign-in design is acceptable to David, including whether `COTRAINING_DEV_SIGNIN_ALLOW_HOSTED` is ever set — How to verify: David reads W3 decision 9 at the plan gate — Traces to: D8
- TestFlight sign-in with David's Apple ID works once the hosted wiring exists — How to verify: David, after his `secretRef` wiring (handoff, W3 decision 13) — Traces to: D8

## Testing

Characterisation first: Step 1.0 records the green baseline of the existing suites before any change; `tests/test_health.py`, `tests/test_openapi.py`, `tests/test_entrypoints.py`, `tests/app/test_events.py`, `tests/db/test_uow.py`, `tests/db/test_trigger.py` and `tests/db/test_grants.py` are the existing behaviour to preserve and stay unedited except where the plan names an edit (`test_events.py` gains tests; `test_migration.py` moves the head; `test_settings.py` gains keys). Unit tests run on the fakes (`tests/app`, `tests/auth`, `tests/http`); database tests run as `ct_api` on throwaway `ct_test_<hex>` databases (`tests/db`). Every key and token is generated at test time (`secrets`, `cryptography`); the provider verifier takes an injected JWKS, so no test opens a socket. Negative controls: the in-suite AC-X8 control (Step 7.1 e), the manual AC-X8 control (Step 7.2), the guard-per-test dev sign-in suite, refusals asserting zero events, and `test_grants.py` (the matrix and revision must agree).

Why it was not caught: N/A - change: new functionality, no escaped defect.

## Falsifiable Verification

- Every operation outside the public list requires a bearer token. Fails when: `pytest tests/test_openapi_auth.py` reports an operation without `bearerAuth`, or one answering other than 401 without a token, or Step 7.2's probe route does not turn the test red.
- Each identity command writes exactly one `domain_events` row in its own transaction, and a refused request writes none. Fails when: `tests/db/test_identity_events.py` shows a count delta other than 1 for a command or other than 0 for a refusal.
- A reused refresh token revokes its whole family and the revocation survives the 401. Fails when: after presenting a rotated token, any row of that family has `revoked_at IS NULL`, or the successor token still refreshes.
- A magic link works once and not after `magic_link_minutes`. Fails when: a second verify or a verify at `issued_at + magic_link_minutes` returns 200.
- The logging email sender never emits the link, token or address. Fails when: `caplog.text` in `tests/auth/test_email_logging.py` contains any of them.
- No user exists without the 16+ confirmation. Fails when: a sign-up request without `age_confirmed_16_plus: true` creates a `users` row or returns 200.
- The dev sign-in is unreachable unless every guard holds. Fails when: `/v1/auth/dev` answers anything but 404 under the default environment, or any single-guard-missing case in `tests/auth/test_dev_signin.py` reports available.
- Revision 0002 reverses cleanly and leaves 0001 intact. Fails when: after `downgrade 0001` an identity table remains or `domain_events`, its trigger or a role is gone.
- The compose image still serves `/health` with no configuration. Fails when: `node scripts/check.mjs --full` fails its compose smoke step.
- No secret-shaped or settings-equal literal was introduced. Fails when: `node scripts/secret-scan.mjs` or `python -m tools.scan` reports a finding.

## Bug Class and Guard

N/A - change: a new feature, not a defect fix; the AC-X8 enumeration test and the per-command row-count tests are the feature's own guards, required by the task.

## Risks

- A new settings default collides with a literal already in `cotraining/domain/` (not editable) and the scan fails — Mitigation: run the scan immediately after Step 1.2; pick another value or unit and record it; `tools/scan_allowlist.py` is outside this slice's ownership, so no allowlist entry.
- Test code trips `scripts/secret-scan.mjs` (`generic-assignment`, `jwt`, `private-key`) — Mitigation: every key and token built at runtime; variable names in tests avoid `token`/`secret`/`key`/`password` when assigned a string literal of 8+ characters; run `node scripts/secret-scan.mjs` before staging.
- `run_command` rollback undoes the reuse revocation — Mitigation: REUSED is a returned outcome, not an exception (Step 5.2), and a test asserts the revocation persists after the 401.
- FastAPI resolves body validation before the auth dependency and answers 422 to an unauthenticated request — Mitigation: the bearer dependency sits on the router (`dependencies=[...]`) and Step 7.1 (b) sends an empty body; if 422 still precedes 401, move the check into a router-level dependency that reads only headers and record it.
- The compose smoke breaks because the app needs configuration at import — Mitigation: `LazyContainer` (Step 6.1) and the module-level `/health` test with no environment (Step 6.5).
- A parallel slice's `--full` holds compose project `cotraining` and port 4711 — Mitigation: Step 9.2 checks first and retries; never `down -v` a stack this run did not start.
- The `cryptography` wheel does not install in the image — Mitigation: the `--full` compose build covers it; on failure, stop and hand back (Dockerfile is not this slice's).
- The in-process rate limiter does not hold across replicas — Mitigation: documented as single-replica (W3 decision 8); the hosted beta runs one replica.
- A leaked dev passphrase — Mitigation: off by default; hosted needs a second explicit flag; only `example.test` synthetic accounts are reachable; no admin claim.
- Phases 3 and 4 run in parallel and both touch `tests/fakes.py` or `ports.py` — Mitigation: both files are finished in Phase 2; Phases 3 and 4 only read them.

## Open Decisions (resolve before implementing)

- Dev sign-in (D8): ship it, off by default, with the guards of Step 4.6, or not at all — Recommended: ship it guarded; David alone decides whether `COTRAINING_DEV_SIGNIN_ALLOW_HOSTED=yes` is ever set on the hosted API. Impact if deferred: synthetic TestFlight accounts cannot sign in; David's own Apple ID still can.
- Refresh-token lifetime — Recommended: 30 days sliding with a 90-day family cap (settings `refresh_token_days`, `refresh_family_max_days`). Impact if deferred: none for the build; the values are settings and change in one line.
- 16+ confirmation point for magic-link sign-up — Recommended: at verify time. Impact if deferred: none; the alternative stores a confirmation for an address that may never complete.
- Rate limit on `POST /v1/auth/magic-link` — Recommended: in-process, 3 per address and 10 per client per 60 minutes. Impact if deferred: the endpoint becomes a mail-bomb primitive once a real sender lands.
- `PATCH /me` scope — Recommended: timezone, locale and display name (BRIEF:94 profile with name), display name capped at 50. Impact if deferred: the app has no way to set a name until a later slice.
- Default timezone and locale at sign-up when the client sends none — Recommended: `Europe/Copenhagen`, `da`. Impact if deferred: none; the client normally sends both.
- Google audience — Recommended: no default; Google sign-in answers 503 until David creates the Google Cloud client id and sets `COTRAINING_GOOGLE_AUDIENCES`. Impact if deferred: Google sign-in unavailable on the hosted API.

## Out of Scope

- A real email provider adapter and its sub-processor entry — Reason: the task names it a later step for David.
- Hosted wiring (`secretRef` mappings, `COTRAINING_ENVIRONMENT` in Container Apps, a hosted migration step) — Reason: `infra/` and `.github/` are not this slice's; handed off in W3 decision 13.
- `GET /v1/invites/{code}` itself — Reason: WP2; only its allow-list entry is planned, marked future.
- `DELETE /me`, `POST /me/export`, `users.deleted_at`, erasure grants — Reason: WP9.
- Admin claim and admin tokens — Reason: WP9 (ARCHITECTURE:290).
- Avatar (`users.avatar_asset_id`) — Reason: media assets have no table yet (WP4, D6-locked I/O).
- Account linking across providers by email — Reason: account-takeover surface with no requirement; recorded as W3 decision 7.
- Push sending, device reads by `ct_jobs` — Reason: WP7 and D6.
- Any change under `cotraining/domain/`, `apps/`, `tools/`, `scripts/` or the platform repository — Reason: file ownership.
- Per-worktree compose projects and ports — Reason: W2 decision 10's open item, not this slice's.
