<!-- markdownlint-disable-file -->
<!-- skill: rpi-implement 1.0.4 | fc18a1a671ed | workflow: wf-wave run wf-wave-dom-week-close-streak-verdict | agent: implement:wp1-identity-api -->
<!-- skill: fabrik-data 1.0.1 | 960379dedae6 | workflow: wf-wave run wf-wave-dom-week-close-streak-verdict | agent: implement:wp1-identity-api -->
# Changes: wp1-identity-api (CoTraining W3, the identity API)

**Related plan:** `.rpi-tracking/plans/2026-12-21/wp1-identity-api-plan.md`
**Implementation date:** 2026-12-21 (run date from STAGE-INPUT; executed 2026-12-22)
**Cadence:** run-to-handoff (unattended; nobody asked for pause-per-phase)
**Repo:** external repository `C:/dev/cotraining`, worktree `C:/dev/af-wt/wp1-identity-api`, branch `run/wp1-identity-api` at `4440ada`. Commands come from the worktree's `CLAUDE.md` and `services/api/AGENTS.md`. Nothing in the platform repository was edited. Nothing committed; the slice's files are staged (Step 9.2).

## Summary

The identity API for CoTraining, on the seams W2 left for it. `UnitOfWork` gains an `identity` projection port (`SqlIdentityStore` on the same connection), so every identity command writes its rows and exactly one `domain_events` row in one transaction; the handler view forwards `identity` only and still refuses `append/commit/rollback`. Sign-in with Apple and Google verifies RS256 ID tokens against an injected key-set fetch (no network in tests; synthetic RSA keys built at test time); the same `(provider, subject)` maps to the same user and an invalid token answers 401. Magic links are opaque, hashed, single use, expire after `magic_link_minutes`, are rate limited in process, and go through an `EmailSender` whose only adapter logs the link id and nothing else. Access tokens are HS256 JWTs living `access_token_minutes` (15) from settings, with a `kid` and a verify-only previous key; refresh tokens rotate within a family, a reused one revokes the whole family (the revocation commits, then 401), and logout revokes the family. `GET`/`PATCH /v1/me` (IANA timezone, `da`/`en`, display name) and device store/remove with `dual_capture` and `supports_simultaneous_capture`. Sign-up cannot finish without `age_confirmed_16_plus`, stored in the `user_signed_up` event. A bearer dependency guards `/v1/me*`; the AC-X8 test enumerates the OpenAPI schema and fails on any unauthenticated route outside the public list. Revision 0002 adds five tables (expand only, reversible) with grants declared in `grants.py`; the contract is regenerated. The D8 dev sign-in was added, off by default, with four guards and a 404 when any fails (W3 decision 9). `node scripts/check.mjs --full` exits 0 with the database tests run (1010 passed, 0 skipped) and the compose smoke green.

Rework 2 (2026-12-22, review log `.rpi-tracking/reviews/2026-12-21/wp1-identity-api-review.md`) closes the four major findings. `ct_readonly` no longer reads `auth_identities.subject`. uvicorn believes `X-Forwarded-For` only from the hops in `COTRAINING_FORWARDED_ALLOW_IPS`. Provider verification runs off the event loop. Magic-link expiry is tested on both sides of the boundary. The round also fixes the cheap minors: a concurrent first sign-in retries as a sign-in, a key-set outage answers 503 and an unknown `kid` refreshes once, token responses are `no-store`, the dev sign-in locks after 5 failures, the schema documents 401 and 503, and there are test fixes. The contract is regenerated. `--full` exits 0 with 1037 passed.

## Changes

### Added

- `services/api/alembic/versions/0002_identity.py` — revision 0002: `users`, `auth_identities`, `refresh_tokens`, `magic_links`, `devices`, indexes, checks, literal grants; downgrade drops the five
- `services/api/cotraining/adapters/db/identity.py` — `SqlIdentityStore` (plain `text()` statements, bound parameters, race-safe single-use updates, device upsert that moves a push token)
- `services/api/cotraining/adapters/auth/__init__.py` — package docstring
- `services/api/cotraining/adapters/auth/config.py` — environment reads: signing keys (min length), issuer, audiences, magic-link base URL, environment (unset = hosted), dev sign-in variables
- `services/api/cotraining/adapters/auth/jwt_tokens.py` — `AccessTokenService` (HS256, `kid`, previous key, clock-checked `exp`)
- `services/api/cotraining/adapters/auth/providers.py` — `JwksProviderVerifier` (Apple, Google; issuer, audience, expiry, nonce) and the lazy `https_jwks` fetch
- `services/api/cotraining/adapters/auth/email_logging.py` — `LoggingEmailSender` (logs `link_id` only)
- `services/api/cotraining/adapters/auth/ids.py` — `Uuid7Ids` (RFC 9562 UUIDv7 from the clock and `secrets`)
- `services/api/cotraining/adapters/auth/dev_signin.py` — `DevSignInPolicy` (the four D8 guards)
- `services/api/cotraining/app/identity/__init__.py`, `model.py`, `secrets_util.py`, `rate_limit.py`, `commands.py` — the identity commands (`IdentityService`), values, refusals, opaque tokens, the sliding-window limiter
- `services/api/cotraining/composition.py` — `Container`, `build_container`, `LazyContainer`, `SystemClock`, `ServiceUnavailable`
- `services/api/cotraining/http/deps.py` — `get_container` (503) and `current_user` (bearer, 401)
- `services/api/cotraining/http/fields.py` — timezone, locale, address and capped-string field rules
- `services/api/cotraining/http/auth.py` — `/v1/auth/apple|google|magic-link|magic-link/verify|refresh|logout|dev`
- `services/api/cotraining/http/me.py` — `GET`/`PATCH /v1/me`, `POST /v1/me/devices`, `DELETE /v1/me/devices/{device_id}`
- `services/api/tests/app/identity_support.py` — a wired `IdentityService` on the fakes (`World`)
- `services/api/tests/app/test_identity_commands.py`, `tests/app/test_rate_limit.py`
- `services/api/tests/auth/__init__.py`, `keys.py`, `test_config.py`, `test_jwt_tokens.py`, `test_providers.py`, `test_email_logging.py`, `test_ids.py`, `test_dev_signin.py`
- `services/api/tests/db/test_identity_migration.py`, `test_identity_store.py`, `test_identity_events.py`
- `services/api/tests/http/__init__.py`, `conftest.py`, `test_auth_routes.py`, `test_me_routes.py`
- `services/api/tests/test_composition.py`, `services/api/tests/test_openapi_auth.py`

### Modified

- `services/api/pyproject.toml` — `pyjwt[crypto]==2.15.1`, `cryptography==51.0.1`
- `services/api/uv.lock` — adds pyjwt 2.15.1, cryptography 51.0.1, cffi 2.1.1, pycparser 3.12
- `services/api/cotraining/settings.py` — one contiguous `# --- Identity (W3, wp1-identity-api)` block of eleven keys
- `services/api/tests/test_settings.py` — the eleven keys and the count 51
- `services/api/cotraining/app/ports.py` — identity records, `IdentityStore`, `ProviderTokenVerifier`, `EmailSender`, `IdSource`, `AccessTokenIssuer`, `DevSignInGate`, `InvalidProviderToken`, `ProviderNotConfigured`; `UnitOfWork.identity`; docstring
- `services/api/cotraining/app/events.py` — `_HandlerView(uow)` forwards `identity`; docstring
- `services/api/cotraining/adapters/db/uow.py` — `SqlUnitOfWork.identity`
- `services/api/cotraining/adapters/db/grants.py` — entries for the five tables; docstring
- `services/api/cotraining/http/__init__.py` — `create_app(container_provider)`, module-level `app = create_app(LazyContainer())`, `/health` unchanged in path, operation id, tag and model
- `services/api/tests/fakes.py` — `SettableClock`, `InMemoryIdentityStore`, `FakeUnitOfWork(identity, log)` with rollback of projection writes, `SequentialIds`, `FakeProviderVerifier`, `RecordingEmailSender`
- `services/api/tests/app/test_events.py` — three tests: the view forwards `identity` only; projection writes roll back with the command; and commit with the event
- `services/api/tests/db/test_migration.py` — head is `0002`; the round trip checks the identity tables
- `packages/contracts/openapi.json`, `packages/contracts/src/schema.d.ts` — regenerated (`npm run generate -w @cotraining/contracts`): eleven new operations and the `bearerAuth` scheme
- `services/api/AGENTS.md` — overview, boundaries (`cotraining.adapters.auth`, `cotraining.composition`, `uow.identity`, AC-X8 rule), the environment-variable table with the secrets marked, two identity test conventions
- `docs/DECISIONS.md` — new section `## W3 decisions (slice wp1-identity-api, 2026-12-21)`, items 1 to 15, before `## David's decisions`; rework 2 edits decisions 8, 9, 11 and 13 and adds 16 to 19
- `services/api/cotraining/entrypoints.py`, `services/api/tests/test_entrypoints.py` — rework 2: uvicorn `proxy_headers` and `forwarded_allow_ips` from `COTRAINING_FORWARDED_ALLOW_IPS` (F-M2)
- rework 2 also changed files listed under Added above; see `## Rework 2` for the per-finding file list

### Removed

- none

## Validation

### Phase 1: Dependencies and settings

- Step 1.0 `uv sync --project services/api`, `npm ci` — pass. Characterisation baseline before any change: `uv run --directory services/api pytest -rs` 786 passed, 59 skipped (Postgres down); with the compose postgres up, `pytest tests/db -rs` 59 passed. Baseline total 845.
- `uv lock --project services/api` then `uv sync --project services/api --frozen` and `python -c "import jwt, cryptography"` — pass (2.15.1, 51.0.1)
- `uv run --directory services/api python -m tools.scan` right after Step 1.2 — pass (clean: 30, 32 and 200 collide with nothing)
- `pytest tests/test_settings.py` — pass (56)

### Phase 2: Ports, handler view and fakes

- `uv run --directory services/api mypy` — pass after Phase 3 added `SqlUnitOfWork.identity` (in between, the only errors were the expected missing `identity` on `SqlUnitOfWork` in `tests/db/test_uow.py`)
- `pytest tests/app/test_events.py` — pass (10)

### Phase 3: Persistence

- `pytest tests/db/test_migration.py tests/db/test_identity_migration.py tests/db/test_grants.py tests/test_alembic_revisions.py` with the compose postgres up — pass (46, then 13 for the new migration file after its rewrite to bound parameters)
- `pytest tests/db -rs` — pass (81 at that point, no skip)

### Phase 4: Auth adapters

- `pytest tests/auth` — pass (56); `python -m tools.scan` — clean (UUIDv7 widths as named computations)

### Phase 5: Identity commands

- `pytest tests/app` — pass (31 then with the support module 34); mypy strict and ruff clean

### Phase 6: HTTP, bearer, composition

- `pytest tests/http tests/test_health.py tests/test_openapi.py tests/test_entrypoints.py tests/test_composition.py` — pass; the three existing files unchanged and green
- `pytest tests/db/test_identity_events.py` — pass (13: eleven commands each +1 event, refusals +0 on every table, reuse revokes the family)

### Phase 7: AC-X8

- `pytest tests/test_openapi_auth.py` — pass (6), including the in-suite negative control `test_enumeration_flags_an_unauthenticated_route`
- Step 7.2 manual negative control, output:
  - `git -C C:/dev/af-wt/wp1-identity-api add services/api/cotraining/http/__init__.py`, then appended `@app.get("/v1/probe")` returning `{"status": "ok"}` with no dependency
  - red: `AssertionError: assert [('GET', '/v1/probe')] == []` (`test_every_operation_is_public_or_secured`), `AssertionError: assert [('GET', '/v1.../probe', 200)] == []` (`test_module_app_refuses_without_a_token_even_unconfigured`), and the schema-equality test; `3 failed, 3 passed`
  - restore: `git -C C:/dev/af-wt/wp1-identity-api checkout -- services/api/cotraining/http/__init__.py`, `git diff --exit-code` on the file exit 0 (`RESTORED-IDENTICAL`)
  - green again: `6 passed`

### Phase 8: Contract, docs

- `npm run generate -w @cotraining/contracts` — wrote both files; `npm run check -w @cotraining/contracts` — "committed client is current and type-checks"; `npm run typecheck -w @cotraining/mobile` — pass
- `grep -n "^## W3 decisions (slice wp1-identity-api, 2026-12-21)$" docs/DECISIONS.md` — line 178
- Secret-scan rules (`rawFindings` of `scripts/secret-scan.mjs`) over every changed file, the contract and the docs — 0 findings (three `generic-assignment` hits in `tests/db/test_identity_events.py`, a push-token keyword argument given a quoted prefix plus a random suffix, were fixed by building the value in a helper `_push()`)

### Phase 9: Project-wide validation

- `node scripts/check.mjs --fast` (Postgres up, database tests ran) — `check: all 14 steps ok (--fast)`, pytest 1010 passed
- Step 9.2: stopped the compose postgres this run had started (`docker compose -f infra/compose.yaml down -v`; `pg_stat_activity` showed no other session), staged the slice (`git add services/api packages/contracts docs/DECISIONS.md` and this slice's research and plan), confirmed `docker compose ps` empty, then `node scripts/check.mjs --full` — exit 0: `check: all 16 steps ok (--full)`; pytest `1010 passed` with `COTRAINING_REQUIRE_DB=1` (0 skipped); infra verify ok; image built with the new wheels; `GET http://127.0.0.1:4710/health -> 200 {"status":"ok"}`; the run took the stack down itself
- Step 9.3, the three named verifications: the `--full` exit line above; the Step 7.2 red/green above; the refresh-reuse tests `tests/app/test_identity_commands.py::test_refresh_reuse_revokes_the_whole_family`, `tests/http/test_auth_routes.py::test_refresh_rotates_and_reuse_is_401_with_the_family_revoked` and `tests/db/test_identity_events.py::test_refresh_reuse_revokes_the_whole_family_and_it_persists` (every row of the family has `revoked_at`, the successor refuses) all pass
- After the `--full` run: this changes log was written and staged; `node scripts/secret-scan.mjs` re-run on the tracked tree and staged diff — `368 files, 0 findings` (a first pass flagged a quoted test line in this log, reworded to describe it instead)
- Final count: 1010 passed against the 845 baseline (165 new tests, none removed)

### Rework 2: validation (2026-12-22)

- `uv run pytest -q tests/app tests/test_settings.py tests/test_entrypoints.py tests/test_composition.py tests/test_openapi_auth.py tests/http tests/auth tests/test_openapi.py`: pass.
- `npm run generate -w @cotraining/contracts`, then `npm run check -w @cotraining/contracts`: "committed client is current and type-checks".
- `uv run ruff check .`, `ruff format --check .`, `mypy` (strict) and `python -m tools.scan`: all clean. The new default 5 collides with no new literal.
- `node scripts/secret-scan.mjs`: the first pass flagged a quoted `id_token` value in the new outage test. It now uses a credential built at test time. Result: 370 files, 0 findings.
- `node scripts/check.mjs --full`, with the slice staged and no `cotraining` compose project running:
  - First run: exit 1. Pytest failed on `test_concurrent_first_sign_ins_make_one_user`, because it asserted absolute row counts on the shared migrated database (16 users). I fixed the test, not the code, to assert deltas.
  - Second run: exit 0, `check: all 16 steps ok (--full)`. pytest `1037 passed` with `COTRAINING_REQUIRE_DB=1` and none skipped. Contracts ok, mobile lint, typecheck and tests ok (206). `GET http://127.0.0.1:4710/health -> 200 {"status":"ok"}`. The run took the stack down itself.
- AC-X8 negative control, repeated in this round:
  - Red: appended an unauthenticated `@app.get("/v1/probe")` to the staged `services/api/cotraining/http/__init__.py`. Three tests failed: `assert [('GET', '/v1/probe')] == []`, the module-app probe `(... 'garbage token', 200)`, and the schema equality.
  - Restore: `git checkout -- services/api/cotraining/http/__init__.py`, then `git diff --exit-code` on the file: RESTORED-IDENTICAL.
  - Green again: 6 passed.
- Refresh reuse: `-k reuse` in `tests/app/test_identity_commands.py` and `tests/http/test_auth_routes.py` passes. The database reuse test passed inside the `--full` run. The new lost-race test also revokes the family.
- Count: 1037 passed against round 1's 1010 (27 new tests, none removed).

### Manual verification (pending human)

- The AC-X8 negative control went red then green and the file was restored to its staged bytes — How to verify: read Phase 7 above — Status: **pending human verification**
- No outbound I/O in tests and no real mail provider — How to verify: `cotraining/adapters/auth/` imports (only `providers.https_jwks` builds a `PyJWKClient`, lazily, and only `composition` wires it), `tests/auth/test_providers.py::test_production_fetch_opens_no_socket_when_built`, `tests/test_composition.py::test_import_reads_no_environment_and_opens_no_socket` — Status: **pending human verification**
- The D8 dev sign-in design is acceptable to David, including whether `COTRAINING_DEV_SIGNIN_ALLOW_HOSTED` is ever set — How to verify: W3 decision 9 — Status: **pending human verification**
- TestFlight sign-in with David's Apple ID once the hosted wiring exists — How to verify: after the `secretRef` wiring and a hosted `alembic upgrade` to 0002 (W3 decision 13) — Status: **pending human verification**

## Rework 2

Round 2 of `wf-wave-dom-week-close-streak-verdict`. The work list is the review log `.rpi-tracking/reviews/2026-12-21/wp1-identity-api-review.md` (Needs Rework: 4 major, 17 minor). All four majors and the cheap minors are fixed. The rest are recorded with their reasons in W3 decision 19. Unattended: nobody could be asked, so the assumptions are logged here. The review log and the findings log in the worktree are untracked. I left them as they are: they are the reviewer's, not stray.

| Finding or defect | Files changed | Note |
|---|---|---|
| F-M1 (RT1) | `services/api/alembic/versions/0002_identity.py`, `services/api/cotraining/adapters/db/grants.py`, `services/api/tests/db/test_identity_store.py`, `docs/DECISIONS.md` | `subject` removed from the `ct_readonly` grant on `auth_identities`, in both the revision (edited in place: 0002 has not landed) and the matrix. The comments name the column and say why. A new parametrised case proves SQLSTATE 42501 on `auth_identities.subject`. W3 decision 11 is updated. |
| F-M2 (RT3, RT22, RT29) | `services/api/cotraining/entrypoints.py`, `services/api/tests/test_entrypoints.py`, `services/api/cotraining/http/auth.py` (comment), `services/api/tests/http/test_auth_routes.py`, `services/api/AGENTS.md`, `docs/DECISIONS.md` | uvicorn now runs with `proxy_headers=True` and `forwarded_allow_ips` from the new `COTRAINING_FORWARDED_ALLOW_IPS`. When it is unset or blank, only loopback is trusted, and uvicorn's own `FORWARDED_ALLOW_IPS` is ignored. Tests: the entrypoint passes loopback by default and the configured hops when set. Behind a trusted hop, eleven forwarded callers get eleven links. One forwarded caller is still limited to ten. An untrusted hop's header is ignored, so it also gets ten. W3 decision 8 says the limit stays service-wide until David sets the variable hosted (handoff in decision 13). |
| F-M3 (RT2, RT24) | `services/api/cotraining/app/identity/commands.py`, `services/api/cotraining/app/ports.py` (docstring), `services/api/tests/app/test_identity_commands.py`, `services/api/AGENTS.md` | `sign_in_with_provider` calls the verifier through `asyncio.to_thread`. Tests: the verifier runs on a thread other than the loop's. With a verifier held on a `threading.Event`, another command completes while the sign-in is still pending. W3 decision 17. |
| F-M4 (RT14) | `services/api/tests/app/test_identity_commands.py`, `services/api/tests/db/test_identity_events.py` | Positive cases: a link verifies at `magic_link_minutes` minus one second, on the fakes and on the database. The database test also refuses a second link one second later, at the boundary. The existing boundary refusals stay. |
| F-m1 (RT30) | `services/api/cotraining/http/auth.py`, contract | 503 is declared at router level for every `/v1/auth/*` route, Apple included. The Google-only 503 entry is folded into it. |
| F-m2 (RT31) | `services/api/cotraining/http/me.py`, contract, `services/api/tests/http/test_auth_routes.py` | 401 and 503 are declared at router level for every `/v1/me*` route. A schema test checks Apple, Google and the four `me` operations. |
| F-m3 (RT4, RT26, RT32) | `services/api/cotraining/app/ports.py` (`IdentityTaken`), `services/api/cotraining/adapters/db/identity.py`, `services/api/cotraining/app/identity/commands.py`, `services/api/tests/fakes.py`, `services/api/tests/app/test_identity_commands.py`, `services/api/tests/db/test_identity_store.py`, `services/api/tests/db/test_identity_events.py` | A unique violation (23505) in `insert_user` or `insert_identity` becomes `IdentityTaken`. The fake store raises it for the same two rules. The sign-in commands run once more on `IdentityTaken`. Tests: stale-read stores for the provider and the magic-link paths (one user, then `user_signed_in`). A store-level test on the database. Two concurrent first sign-ins on the database give +1 user, +1 identity and +2 events. W3 decision 16. |
| F-m4 (RT6, RT25) | `services/api/cotraining/adapters/auth/providers.py`, `services/api/cotraining/app/ports.py` (`ProviderUnavailable`), `services/api/cotraining/composition.py`, `services/api/cotraining/http/auth.py`, `services/api/tests/auth/test_providers.py`, `services/api/tests/http/test_auth_routes.py` | `HttpsJwks` (callable, plus `refresh`). An unknown `kid` is retried once against a refreshed set. A failed fetch raises `ProviderUnavailable`, and the route answers 503 `provider unavailable`. Tests cover rotation, a kid that stays missing, the two failure types, a failed refresh, and the route's 503. W3 decision 17. |
| F-m5 (RT23) | `services/api/cotraining/app/identity/rate_limit.py` (docstring), `docs/DECISIONS.md` | Recorded, not built. Infra allows two replicas, so the effective limits are up to twice their settings. A shared store (or one replica) is a handoff item: decisions 8 and 13. |
| F-m6 (RT8) | `services/api/cotraining/http/auth.py`, `services/api/tests/http/test_auth_routes.py` | Every token response sets `Cache-Control: no-store` and `Pragma: no-cache`. Tested on sign-in and on refresh. W3 decision 18. |
| F-m7 (RT34) | `services/api/cotraining/settings.py` (new key `dev_signin_failures_per_window` = 5, in the identity block), `services/api/tests/test_settings.py` (52 keys), `services/api/cotraining/app/identity/rate_limit.py` (`exhausted`), `services/api/cotraining/app/identity/commands.py`, `services/api/tests/app/test_identity_commands.py`, `services/api/tests/app/test_rate_limit.py`, `docs/DECISIONS.md` | Failed dev sign-ins are counted across all callers. After 5 in the window, every attempt answers 401, the right passphrase included, until the window frees. W3 decision 9. |
| F-m8 (RT17) | `services/api/tests/test_openapi_auth.py` | `unguarded` labels each finding with its probe (`no token`, `garbage token`). The unconfigured module-app check tolerates 503 only for the garbage-token probe. |
| F-m9 (RT9) | `services/api/cotraining/composition.py`, `services/api/tests/test_composition.py` | The signing key is read before the engine is created. A test shows that no engine is created on repeated requests while the key is unset. |
| F-m10 (RT33) | `docs/DECISIONS.md` | Recorded, not changed (decision 19). The logging sender cannot fail in this way. The real sender's slice chooses between sending in the transaction and an outbox. |
| F-m11 (RT16) | `services/api/tests/app/test_identity_commands.py` | Service-level lost race: a store whose `mark_refresh_used` returns false makes the outcome `REUSED`, revokes the family and writes `refresh_family_revoked`. |
| F-m12 (RT15) | `services/api/tests/db/test_identity_migration.py` | Each constraint case first runs its base statements alone in a rolled-back transaction. `test_valid_rows_are_accepted` inserts valid rows into all five tables with the same builders. |
| F-m13 (RT5) | `docs/DECISIONS.md` | Deferred with its reason (decision 19): it needs `upsert_device` to return the previous owner. |
| F-m14 (RT7) | `docs/DECISIONS.md` | Option only. The task requires reuse to revoke the family, so no grace window without David (decision 19). |
| F-m15 (RT36) | `docs/DECISIONS.md` | David's option, recorded (decision 19). `display_name` stays. |
| F-m16 (RT37) | `docs/DECISIONS.md` | David's option, recorded (decision 19). The previous key stays. |
| F-m17 (RT38) | this log, `## Data (fabrik-data)` | Corrected: `ct_readonly` reads `users.display_name`, as the plan intended. It does not read `email`, `magic_links.email`, `expo_push_token`, the token hashes or `auth_identities.subject`. |
| contract (AC-X6) | `packages/contracts/openapi.json`, `packages/contracts/src/schema.d.ts` | Regenerated for F-m1 and F-m2. `npm run check -w @cotraining/contracts` reports the committed client is current. |
| notes RT10-RT13, RT18-RT21, RT27, RT28, RT35 | `docs/DECISIONS.md` (RT35 in decision 19) | NOTE rows, not on the work list. Only RT35 got its one doc line. |

## Plan step status

The plan is read-only after its gate: every step's mark lives here, never in the plan file.

| Step | Status | Note |
|---|---|---|
| Step 1.0 | `[x]` | installs ok; baseline 786 + 59 db = 845 |
| Step 1.1 | `[x]` | `pyproject.toml`, `uv.lock` |
| Step 1.2 | `[x]` | `settings.py` identity block; scan clean |
| Step 1.3 | `[x]` | `tests/test_settings.py` |
| Step 2.1 | `[x]` | `app/ports.py` (extra members: see Additional or Deviating Changes) |
| Step 2.2 | `[x]` | `app/events.py` |
| Step 2.3 | `[x]` | `tests/fakes.py` (+ `SettableClock`) |
| Step 2.4 | `[x]` | `tests/app/test_events.py` (+ a commit-side test) |
| Step 3.1 | `[x]` | `alembic/versions/0002_identity.py` |
| Step 3.2 | `[x]` | `adapters/db/grants.py`; `test_grant_matrix_matches_database` green |
| Step 3.3 | `[x]` | `adapters/db/identity.py`, `adapters/db/uow.py` |
| Step 3.4 | `[x]` | `tests/db/test_migration.py`, `tests/db/test_identity_migration.py` |
| Step 3.5 | `[x]` | `tests/db/test_identity_store.py` |
| Step 4.1 | `[x]` | `adapters/auth/config.py`, `tests/auth/test_config.py` |
| Step 4.2 | `[x]` | `adapters/auth/jwt_tokens.py`, `tests/auth/test_jwt_tokens.py` |
| Step 4.3 | `[x]` | `adapters/auth/providers.py`, `tests/auth/keys.py`, `tests/auth/test_providers.py` |
| Step 4.4 | `[x]` | `adapters/auth/email_logging.py`, `tests/auth/test_email_logging.py` |
| Step 4.5 | `[x]` | `adapters/auth/ids.py`, `tests/auth/test_ids.py` |
| Step 4.6 | `[x]` | `adapters/auth/dev_signin.py`, `tests/auth/test_dev_signin.py` |
| Step 5.1 | `[x]` | `app/identity/model.py`, `secrets_util.py` |
| Step 5.2 | `[x]` | `app/identity/commands.py` |
| Step 5.3 | `[x]` | `app/identity/rate_limit.py`, `tests/app/test_rate_limit.py` |
| Step 5.4 | `[x]` | `tests/app/test_identity_commands.py`, `tests/app/identity_support.py` |
| Step 6.1 | `[x]` | `composition.py`, `tests/test_composition.py` |
| Step 6.2 | `[x]` | `http/deps.py` |
| Step 6.3 | `[x]` | `http/auth.py`, `http/fields.py` |
| Step 6.4 | `[x]` | `http/me.py` |
| Step 6.5 | `[x]` | `http/__init__.py`, `tests/http/*` |
| Step 6.6 | `[x]` | `tests/db/test_identity_events.py` |
| Step 7.1 | `[x]` | `tests/test_openapi_auth.py` |
| Step 7.2 | `[x]` | red/green logged in Phase 7; manual criterion handed to Review |
| Step 8.1 | `[x]` | contract regenerated and checked |
| Step 8.2 | `[x]` | `services/api/AGENTS.md` |
| Step 8.3 | `[x]` | `docs/DECISIONS.md` W3 section |
| Step 9.1 | `[x]` | `--fast` all 14 steps ok |
| Step 9.2 | `[x]` | `--full` all 16 steps ok, exit 0 |
| Step 9.3 | `[x]` | Phase 9 above |
| Step 9.4 | `[x]` | nothing beyond minor arose; no stop |
| Rework 2 (added) | `[x]` | review F-M1 to F-M4 and F-m1 to F-m17: see `## Rework 2` |

## Additional or Deviating Changes

- Phases 3 and 4 ran sequentially in this one context, not in parallel.
  - Reason: this role agent holds no Agent tool (the workflow is the fan-out); the plan allowed, not required, parallel execution. The relayed request "build it in parallel" is served by the wave running slices in parallel.
  - Trace: plan Implementation Checklist preamble
- `IdentityStore` gained `family_has_live_token(family_id)`; `mark_refresh_used` returns `bool` (true only when it changed an unused, unrevoked row); `insert_identity` takes the row id first; `RefreshTokenRecord` carries `issued_at`.
  - Reason: reuse detection must tell "family still live" (revoke, event) from "already revoked" (refuse, no event), and rotation must be race-safe like `consume_magic_link`; `auth_identities.id` comes from `IdSource`; the table has `issued_at`.
  - Trace: Step 2.1, Step 5.2 refresh
- Ports `ProviderNotConfigured`, `AccessTokenIssuer` and `DevSignInGate` added to `cotraining/app/ports.py`; `IdentityService` takes `dev_gate` in its constructor instead of a `policy` argument on `dev_sign_in`.
  - Reason: `cotraining.app` must not import `cotraining.adapters` (AGENTS.md Boundaries); the plan's service signature named adapter types.
  - Trace: Step 5.2, Step 6.1
- `tests/fakes.py` gained `SettableClock`; `tests/app/identity_support.py` (a wired service on the fakes) was added and is shared by the app, HTTP and database tests.
  - Reason: expiry tests move time; one wiring avoids three copies.
  - Trace: Steps 5.4, 6.5, 6.6
- `cotraining/http/fields.py` added (shared timezone, locale, address, capped-string rules).
  - Reason: `auth.py` and `me.py` validate the same fields.
  - Trace: Steps 6.3, 6.4
- Refusals inside a command raise inside the handler (rolled back by `run_command`, no event) instead of a separate read before the command; a no-change request (`logout` of a revoked family, an unchanged profile) raises a private `_NoChange` caught outside `run_command`.
  - Reason: one transaction per request, so the check and the write cannot race; the observable result is the plan's (no write, no event).
  - Trace: Step 5.2
- Provider ID tokens require a nonce for both Apple and Google (`nonce` is a required, non-empty request field); Apple compares SHA-256 hex of the raw nonce, Google the raw value.
  - Reason: THREAT-MODEL T10 lists the nonce check; the plan typed it `str | None`.
  - Trace: Step 4.3, Step 6.3
- The provider's email claim is not stored on `users` for Apple and Google sign-ups (W3 decision 7).
  - Reason: `users.email` is unique on its lower-cased value; storing provider emails would make an Apple and a magic-link sign-up with one address fail with a 500. No requirement asks for it.
  - Trace: Step 5.2
- Request bodies forbid unknown fields (`extra="forbid"`) on every auth and me model, not only `MePatch`; the device response omits the push token.
  - Reason: a stray field is a client error; the token needs no echo.
  - Trace: Steps 6.3, 6.4
- AC-X8 test (b) runs on both the fake-container app and the unconfigured module app (`test_module_app_refuses_without_a_token_even_unconfigured`, which tolerates 503 only where the garbage-token check needs the unconfigured graph).
  - Reason: the module app is what ships; the manual negative control proved it is the check that catches a probe on the module app.
  - Trace: Step 7.1
- `test_identity_migration.py` constraint cases use bound parameters, not f-string SQL.
  - Reason: ruff S608 (`tests/**` ignores only S101), and `pyproject.toml`'s lint config was not widened for it.
  - Trace: Step 3.4
- Two `# noqa: S105` (the `COTRAINING_DEV_SIGNIN_PASSPHRASE` variable-name constant, the OAuth `token_type` default and its test assertion).
  - Reason: ruff's hard-coded-password heuristic on names, not values; the secret scan reports nothing there.
  - Trace: Steps 4.1, 6.3
- STATUS.json: not written. STAGE-INPUT `writes` is `**` but the worktree has no `delivery/` and the task forbids editing the platform; the stage events went to the hub instead.
  - Trace: out-of-band

- Rework 2 added the settings key `dev_signin_failures_per_window` (5) at the end of the identity block, and the ports `IdentityTaken` and `ProviderUnavailable`.
  - Reason: F-m7 needs a configured limit, not a literal (the literal scan). F-m3 and F-m4 need the app layer to tell a lost race and an outage apart from a bad token without importing SQLAlchemy or PyJWT.
  - Trace: Rework 2
- `sign_in_with_provider`, `verify_magic_link` and `dev_sign_in` may call `run_command` twice (once more on `IdentityTaken`). The module docstring and W3 decision 16 say so.
  - Reason: F-m3. The retry is a new transaction, and the first one rolled back with no event, so AC-X2 still holds per transaction.
  - Trace: Rework 2

## Blockers

None. No plan step is `[?]`; nothing stopped progress. (Added on the conformance rerun of 2026-12-22: the section was omitted as empty, and the stage contract requires the heading.)

## Data (fabrik-data)

- **Model.** `users (id, email?, display_name?, timezone, locale in da|en, created_at)`, unique `lower(email)` where not null; `auth_identities (id, user_id -> users, provider in apple|google|email, subject, created_at)`, unique `(provider, subject)`; `refresh_tokens (id, family_id, user_id -> users, token_hash unique, issued_at, expires_at, family_expires_at, used_at?, revoked_at?)`; `magic_links (id, email, token_hash unique, issued_at, expires_at, consumed_at?)`; `devices (id, user_id -> users, expo_push_token unique, platform in ios|android, dual_capture in simultaneous|sequential|none, os_version?, app_version?, last_seen_at)`. Personal data (already mapped in the platform DATA-MAP, no new category, AC-X12 not triggered): `users.email`, `users.display_name`, `magic_links.email`, `devices.expo_push_token`; for `fabrik-privacy`: the address columns, `auth_identities.subject` (the address, for the email provider) and the push token are excluded from `ct_readonly`; `users.display_name` is readable by `ct_readonly`, as the plan intended (corrected in rework 2, review F-m17); none is in an event payload or logged.
- **Migration.** Expand only: five new, empty tables; nothing existing is altered, so no backfill, no switch and no contract step. Reversal: `alembic downgrade 0001` drops the five tables and leaves `domain_events`, its trigger and the roles (tested: `tests/db/test_identity_migration.py::test_downgrade_to_0001_keeps_the_event_store`, and the full round trip in `tests/db/test_migration.py`). Run only against localhost here (127.0.0.1:4711, throwaway `ct_test_<hex>` databases). Never auto-applied: the hosted `upgrade` is David's (W3 decision 13). No maintenance window is needed: creating empty tables takes no lock on existing data.
- **Reconciliation.** Before and after: `domain_events` row count is unchanged by the migration (it adds no rows); after: the five tables exist with zero rows, their constraints refuse bad rows (eleven constraint cases), and `tests/db/test_grants.py::test_grant_matrix_matches_database` shows the catalogs equal the declared matrix.

## Release Summary

58 files staged in the worktree: 39 added and 13 modified under `services/api` (with `AGENTS.md`, `pyproject.toml` and `uv.lock`), the 2 generated contract files, `docs/DECISIONS.md`, and this slice's research, plan and this log. No commit, no push (no remote exists).

Operator notes:

- New runtime dependencies `pyjwt[crypto]==2.15.1` and `cryptography==51.0.1`; the image builds (compose smoke green).
- New migration `0002`: expand only, reversible; apply hosted with `alembic upgrade head` as the admin login (David's action).
- Until `COTRAINING_DATABASE_URL` and `COTRAINING_JWT_SIGNING_KEY` reach the hosted API through `secretRef`, every identity route there answers 503 and `/health` stays 200. Google sign-in additionally needs `COTRAINING_GOOGLE_AUDIENCES`.
- Magic links are only logged (link id), never sent: a real `EmailSender` is a later step for David.
- The dev sign-in is off unless every guard holds; on the hosted API it also needs `COTRAINING_DEV_SIGNIN_ALLOW_HOSTED=yes`, which only David sets.
- The magic-link rate limit is per process: keep the API at one replica until a shared store exists. The infrastructure allows two today (W3 decision 8).
- New variable `COTRAINING_FORWARDED_ALLOW_IPS` (rework 2). Hosted, set it to the ingress hop's addresses, or the per-client magic-link limit keys on the ingress and acts as one service-wide budget. Unset trusts loopback only.
- Token responses are `no-store`. A provider key-set outage answers 503. The dev sign-in locks for the window after 5 failures.

Recommendation for the review gate: re-review rework 2 against the review's work list. Read W3 decisions 8 (the forwarded-hop trust David must set hosted), 16 (the sign-in retry) and 19 (what was left and why). The automated bar is met: `--full` exits 0 with 1037 passed.
